#Requires -Version 5.1
<#
.SYNOPSIS
    P3dPyPad 一键构建与发布打包脚本（兼容 Windows PowerShell 5.1 与 PowerShell 7+）。

.DESCRIPTION
    统一构建 AutoCAD Plant 3D 插件安装包与 Manifold 独立桌面工作台（绿色版 ZIP + 安装版 EXE），
    并自动输出构建日志、产物清单 JSON 与 SHA256SUMS.txt。
    核心特性：
    1. 自动探测 dotnet SDK、Inno Setup 6 (ISCC.exe)、Python + Manifold/PySide6/PyInstaller、Node.js，
       缺失必需工具时输出中文获取指引并以非 0 退出码中止，缺失可选工具时仅提示不阻断；
    2. 支持按需构建 plugin / pad / all（默认 all = plugin + pad）；
    3. 支持 -SkipBuild 跳过 C# 编译、-OutDir 自定义输出目录、-SignTool 接入代码签名；
    4. 严禁硬编码任何个人磁盘路径，全程落盘构建日志并计算所有产物大小与 SHA256。

.PARAMETER PackageType
    构建目标类型：
    - plugin   : 仅构建 AutoCAD Plant 3D 插件安装包 (P3dPyPad-Plugin-Setup-v<ver>.exe)
    - pad      : 仅构建 Manifold 独立桌面工作台 (P3dPyPad-v<ver>-Portable-x64.zip + P3dPyPad-Setup-v<ver>.exe)
    - all      : 同时构建 plugin 与 pad 两类安装包及绿色便携 ZIP（默认）

.PARAMETER SkipBuild
    跳过 dotnet build C# 插件编译步骤（复用 build\bin\Release 下已有双框架 DLL）。

.PARAMETER OutDir
    发布产物输出目录。默认使用仓库内的 installer\output。

.PARAMETER IsccPath
    显式指定 Inno Setup 6 的 ISCC.exe 路径。未指定时自动探测环境变量 INNO_SETUP_ISCC 与标准安装路径。

.PARAMETER PythonExe
    显式指定用于 PyInstaller 打包的 python.exe 路径。未指定时按顺序探测：
    installer\.venv-slim\Scripts\python.exe -> $env:P3D_PYTHON_EXE -> PATH（不再使用 conda 环境）。

.PARAMETER SignTool
    可选，传给 Inno Setup 的签名命令（例如：signtool.exe sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a $f）。
    留空时默认不启用代码签名。

.PARAMETER Version
    发布版本号，默认从 P3dPyPad.iss 的 MyAppVersion 自动读取（当前 1.8.0），无需手工维护。

.PARAMETER OpenOutput
    构建完成后在资源管理器中打开输出目录。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Build-P3dPyPad.ps1
    构建全部发布包（plugin + pad + 绿色便携 ZIP）并生成 SHA256 清单。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Build-P3dPyPad.ps1 -PackageType plugin -SkipBuild
    跳过 C# 编译，直接打包 AutoCAD 插件独立安装包。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Build-P3dPyPad.ps1 -PackageType all -OutDir C:\Release\P3dPyPad
    将全部产物与构建日志输出到指定目录。
#>
[CmdletBinding()]
param(
    [ValidateSet('plugin', 'pad', 'all')]
    [string]$PackageType = 'all',
    [switch]$SkipBuild,
    [string]$OutDir = '',
    [string]$IsccPath = '',
    [string]$PythonExe = '',
    [string]$SignTool = '',
    [string]$Version = '',
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot  = Split-Path -Parent $scriptDir
$issPath   = [System.IO.Path]::Combine($scriptDir, 'P3dPyPad.iss')
if ([string]::IsNullOrWhiteSpace($Version)) {
    $issText = Get-Content -LiteralPath $issPath -Raw -Encoding UTF8
    if ($issText -match '#define\s+MyAppVersion\s+"([^"]+)"') {
        $Version = $Matches[1]
    } else {
        throw ("无法从 {0} 读取 MyAppVersion，请用 -Version 显式指定版本号。" -f $issPath)
    }
}
$builderPy = [System.IO.Path]::Combine($scriptDir, 'build_pad_exe.py')
$releaseDir = [System.IO.Path]::Combine($repoRoot, 'build\bin\Release')
$defaultOutDir = [System.IO.Path]::Combine($scriptDir, 'output')

if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = $defaultOutDir
}
if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path

$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$logFile   = [System.IO.Path]::Combine($OutDir, ("build_{0}.log" -f $timestamp))

function Write-BuildLog {
    param(
        [string]$Message,
        [ValidateSet('INFO', 'OK', 'WARN', 'ERROR')]
        [string]$Level = 'INFO'
    )
    $line = "[{0}] [{1}] {2}" -f (Get-Date -Format 'HH:mm:ss'), $Level, $Message
    $color = 'Gray'
    switch ($Level) {
        'OK'    { $color = 'Green' }
        'WARN'  { $color = 'Yellow' }
        'ERROR' { $color = 'Red' }
        default { $color = 'White' }
    }
    Write-Host $line -ForegroundColor $color
    try {
        Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
    } catch {
        # 写日志失败不阻断构建
    }
}

function Resolve-CandidateTool {
    param(
        [string]$ExplicitPath,
        [string[]]$CandidatePaths,
        [string]$CommandName
    )
    $all = New-Object System.Collections.ArrayList
    if (-not [string]::IsNullOrWhiteSpace($ExplicitPath)) { [void]$all.Add($ExplicitPath) }
    foreach ($c in $CandidatePaths) {
        if (-not [string]::IsNullOrWhiteSpace($c)) { [void]$all.Add($c) }
    }
    foreach ($p in $all) {
        try {
            if (Test-Path -LiteralPath $p -PathType Leaf -ErrorAction SilentlyContinue) {
                return (Resolve-Path -LiteralPath $p).Path
            }
        } catch {
            # 忽略无效路径
        }
    }
    if (-not [string]::IsNullOrWhiteSpace($CommandName)) {
        $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return ''
}

function Invoke-InnoSetup {
    param(
        [string]$IsccExe,
        [string]$TypeArg,
        [string]$TargetOutDir,
        [string]$SignCmd
    )
    $argsList = New-Object System.Collections.ArrayList
    [void]$argsList.Add(("/DPACKAGE_TYPE={0}" -f $TypeArg))
    [void]$argsList.Add(("/DMyAppVersion={0}" -f $Version))
    [void]$argsList.Add(("/O{0}" -f $TargetOutDir))
    if (-not [string]::IsNullOrWhiteSpace($SignCmd)) {
        [void]$argsList.Add('/DENABLE_SIGNING=1')
        [void]$argsList.Add(("/Ssigntool={0}" -f $SignCmd))
    }
    [void]$argsList.Add($issPath)

    Write-BuildLog ("执行 Inno Setup ({0}): {1}" -f $TypeArg, $IsccExe) 'INFO'
    & $IsccExe @argsList
    if ($LASTEXITCODE -ne 0) {
        throw ("Inno Setup ({0}) 打包失败，退出码: {1}" -f $TypeArg, $LASTEXITCODE)
    }
}

function Ensure-PortableZip {
    param(
        [string]$SourceAppDir,
        [string]$TargetZipPath
    )
    if (-not (Test-Path -LiteralPath $SourceAppDir -PathType Container)) {
        throw ("未找到 Manifold 独立工作台目录: {0}" -f $SourceAppDir)
    }
    if (Test-Path -LiteralPath $TargetZipPath) {
        Remove-Item -LiteralPath $TargetZipPath -Force
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $SourceAppDir,
        $TargetZipPath,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $true
    )
}

try {
    Write-BuildLog ("================ P3dPyPad v{0} 一键构建启动 ================" -f $Version) 'INFO'
    Write-BuildLog ("构建目标: {0} | 跳过 C# 编译: {1} | 输出目录: {2}" -f $PackageType, [bool]$SkipBuild, $OutDir) 'INFO'

    # 1. 探测依赖工具
    $needPlugin   = ($PackageType -eq 'plugin' -or $PackageType -eq 'all')
    $needPad      = ($PackageType -eq 'pad' -or $PackageType -eq 'all')
    $needIscc     = $true

    $dotnetExe = Resolve-CandidateTool -ExplicitPath '' -CandidatePaths @() -CommandName 'dotnet.exe'
    $isccExe   = Resolve-CandidateTool -ExplicitPath $IsccPath -CandidatePaths @(
        $env:INNO_SETUP_ISCC,
        'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
        'C:\Program Files\Inno Setup 6\ISCC.exe'
    ) -CommandName 'ISCC.exe'

    $slimPy = [System.IO.Path]::Combine($scriptDir, '.venv-slim\Scripts\python.exe')
    $pyExe = Resolve-CandidateTool -ExplicitPath $PythonExe -CandidatePaths @(
        $slimPy,
        $env:P3D_PYTHON_EXE
    ) -CommandName 'python.exe'

    $nodeExe = Resolve-CandidateTool -ExplicitPath '' -CandidatePaths @() -CommandName 'node.exe'

    # 输出探测结果与中文指引
    if ($dotnetExe) {
        $dotnetVer = ''
        try { $dotnetVer = (& $dotnetExe --version 2>$null) -join '' } catch { }
        Write-BuildLog ("探测到 .NET SDK: {0} ({1})" -f $dotnetVer, $dotnetExe) 'OK'
    } else {
        Write-BuildLog "未探测到 dotnet.exe（.NET SDK）。获取方式：https://dotnet.microsoft.com/download" 'WARN'
    }

    if ($isccExe) {
        Write-BuildLog ("探测到 Inno Setup 6: {0}" -f $isccExe) 'OK'
    } else {
        Write-BuildLog "未探测到 Inno Setup 6 (ISCC.exe)。获取方式：https://jrsoftware.org/isdl.php，安装后可通过 -IsccPath 或环境变量 INNO_SETUP_ISCC 指定。" 'WARN'
    }

    if ($pyExe) {
        $pyMods = ''
        try {
            $pyMods = (& $pyExe -c "import sys, importlib.util as u; ms=[m for m in ('manifold3d','PySide6','PyInstaller','numpy','PIL') if u.find_spec(m)]; print(sys.version.split()[0] + '|' + ','.join(ms))" 2>$null) -join ''
        } catch { }
        Write-BuildLog ("探测到 Python: {0} ({1})" -f $pyExe, $pyMods) 'OK'
    } else {
        Write-BuildLog "未探测到可用 Python。请先激活含 manifold3d/PySide6/PyInstaller 的环境，或运行 installer\Setup-BuildEnv.ps1，或用 -PythonExe 指定。" 'WARN'
    }

    if ($nodeExe) {
        $nodeVer = ''
        try { $nodeVer = (& $nodeExe -v 2>$null) -join '' } catch { }
        Write-BuildLog ("探测到 Node.js: {0}（如需同步 Web 端脚本镜像可执行 npm run sync --prefix web）" -f $nodeVer) 'OK'
    } else {
        Write-BuildLog "未探测到 Node.js（仅影响 Web 工作台同步，不影响本次安装包构建）。" 'INFO'
    }

    # 校验必需依赖
    if ($needIscc -and [string]::IsNullOrWhiteSpace($isccExe)) {
        throw "缺少必需工具 Inno Setup 6 (ISCC.exe)，无法生成 Windows 安装包。请安装 Inno Setup 6 后重试。"
    }
    if ($needPlugin -and (-not $SkipBuild) -and [string]::IsNullOrWhiteSpace($dotnetExe)) {
        throw "缺少必需工具 .NET SDK (dotnet.exe)，无法编译 C# 插件。请安装 .NET 8 SDK，或先编译后再使用 -SkipBuild。"
    }
    if ($needPad -and [string]::IsNullOrWhiteSpace($pyExe)) {
        throw "缺少必需工具 Python（需含 manifold3d、PySide6、PyInstaller），无法打包 Manifold 独立桌面工作台。请先运行 installer\Setup-BuildEnv.ps1 创建 .venv-slim（pip 安装，不再使用 conda），或用 -PythonExe 指定。"
    }
    if (-not (Test-Path -LiteralPath $issPath)) {
        throw ("未找到 Inno Setup 脚本: {0}" -f $issPath)
    }

    $builtArtifacts = New-Object System.Collections.ArrayList

    Push-Location $repoRoot
    try {
        # 2. 编译 C# 插件
        if ($needPlugin) {
            if (-not $SkipBuild) {
                Write-BuildLog "[步骤] 编译 C# 双框架插件 (Release, SkipBundleDeploy=true)..." 'INFO'
                & $dotnetExe build 'P3dPyPad.sln' -c Release -p:SkipBundleDeploy=true
                if ($LASTEXITCODE -ne 0) {
                    throw ("C# 插件编译失败，退出码: {0}" -f $LASTEXITCODE)
                }
            } else {
                Write-BuildLog "[步骤] 已跳过 C# 编译 (-SkipBuild)，直接校验已有 Release DLL..." 'WARN'
            }

            foreach ($dll in @(
                ([System.IO.Path]::Combine($releaseDir, '2019-2024\P3dPyPad.dll')),
                ([System.IO.Path]::Combine($releaseDir, '2025-2027\P3dPyPad.dll'))
            )) {
                if (-not (Test-Path -LiteralPath $dll)) {
                    throw ("缺少双框架 Release 产物: {0}。请去掉 -SkipBuild 重新编译。" -f $dll)
                }
            }
            Write-BuildLog "双框架插件 DLL 校验通过。" 'OK'
        }

        # 2.5 从唯一源头 pyscripts\_libs 审计并通过门禁后暂存到 installer\output\catalog|specs
        $libsSrc = [System.IO.Path]::Combine($repoRoot, 'pyscripts\_libs')
        $stageCat = [System.IO.Path]::Combine($defaultOutDir, 'catalog')
        $stageSpec = [System.IO.Path]::Combine($defaultOutDir, 'specs')
        if (Test-Path -LiteralPath $libsSrc) {
            $auditPy = Resolve-CandidateTool -ExplicitPath '' -CandidatePaths @(
                $pyExe,
                $slimPy
            ) -CommandName 'python.exe'
            $auditScript = [System.IO.Path]::Combine($repoRoot, 'tools\audit_libraries.py')
            if ($auditPy -and (Test-Path -LiteralPath $auditScript)) {
                Write-BuildLog ("[门禁] 执行元件库/等级库完整性审计: {0}" -f $auditScript) 'INFO'
                & $auditPy $auditScript --repo $repoRoot --libs-dir $libsSrc
                if ($LASTEXITCODE -ne 0) {
                    throw ("元件库/等级库审计门禁未通过（退出码 {0}），已中止打包。" -f $LASTEXITCODE)
                }
            } else {
                throw "缺少 Python 或 tools\audit_libraries.py，无法执行库完整性打包门禁。"
            }

            New-Item -ItemType Directory -Path $stageCat -Force | Out-Null
            New-Item -ItemType Directory -Path $stageSpec -Force | Out-Null
            Get-ChildItem -LiteralPath $stageCat -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
            Get-ChildItem -LiteralPath $stageSpec -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
            Get-ChildItem -LiteralPath $libsSrc -File | Where-Object { $_.Extension -in '.pcat', '.acat' } | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageCat $_.Name) -Force
            }
            Get-ChildItem -LiteralPath $libsSrc -Directory | Where-Object { $_.Name -ne 'backup_split' } | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageCat $_.Name) -Recurse -Force
            }
            Get-ChildItem -LiteralPath $libsSrc -File | Where-Object { $_.Extension -in '.pspc', '.pspx' } | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageSpec $_.Name) -Force
            }

            # 暂存后逐项校验哈希与桥架 Sleeve 直段，确保打入安装包的文件与审计源头完全一致
            foreach ($pair in @(
                @((Join-Path $libsSrc 'P3dPyPadCableTray.pcat'), (Join-Path $stageCat 'P3dPyPadCableTray.pcat')),
                @((Join-Path $libsSrc 'P3dPyPadCableTray.pspc'), (Join-Path $stageSpec 'P3dPyPadCableTray.pspc')),
                @((Join-Path $libsSrc 'P3dPyPadCableTray.pspx'), (Join-Path $stageSpec 'P3dPyPadCableTray.pspx'))
            )) {
                if (-not (Test-Path -LiteralPath $pair[1])) {
                    throw ("暂存缺失桥架关键库文件: {0}" -f $pair[1])
                }
                $hSrc = (Get-FileHash -LiteralPath $pair[0] -Algorithm SHA256).Hash
                $hDst = (Get-FileHash -LiteralPath $pair[1] -Algorithm SHA256).Hash
                if ($hSrc -ne $hDst) {
                    throw ("暂存库文件 SHA-256 不一致: {0}" -f $pair[1])
                }
            }
            Write-BuildLog ("已从 pyscripts\_libs 审计并暂存库文件到 installer\output\catalog|specs") 'INFO'
        }

        # 3. 构建 plugin 安装包
        if ($PackageType -eq 'plugin' -or $PackageType -eq 'all') {
            Invoke-InnoSetup -IsccExe $isccExe -TypeArg 'plugin' -TargetOutDir $OutDir -SignCmd $SignTool
            $pluginExe = [System.IO.Path]::Combine($OutDir, ("P3dPyPad-Plugin-Setup-v{0}.exe" -f $Version))
            if (Test-Path -LiteralPath $pluginExe) {
                [void]$builtArtifacts.Add($pluginExe)
                Write-BuildLog ("产出插件安装包: {0}" -f $pluginExe) 'OK'
            }
        }

        # 4. 构建 pad 绿色版 ZIP + 安装包 EXE
        $padAppDir = [System.IO.Path]::Combine($defaultOutDir, 'P3dPyPad')
        if ($PackageType -eq 'pad' -or $PackageType -eq 'all') {
            if (-not (Test-Path -LiteralPath $builderPy)) {
                throw ("未找到工作台打包脚本: {0}" -f $builderPy)
            }
            Write-BuildLog ("[步骤] 使用 PyInstaller 构建 Manifold 独立桌面工作台: {0}" -f $pyExe) 'INFO'
            $prevIo = $env:PYTHONIOENCODING
            $prevUtf8 = $env:PYTHONUTF8
            $env:PYTHONIOENCODING = 'utf-8'
            $env:PYTHONUTF8 = '1'
            try {
                & $pyExe $builderPy
                if ($LASTEXITCODE -ne 0) {
                    throw ("build_pad_exe.py 构建失败，退出码: {0}" -f $LASTEXITCODE)
                }
            } finally {
                $env:PYTHONIOENCODING = $prevIo
                $env:PYTHONUTF8 = $prevUtf8
            }

            $portableZip = [System.IO.Path]::Combine($OutDir, ("P3dPyPad-v{0}-Portable-x64.zip" -f $Version))
            # 只认当前版本的 Portable zip：旧版本残留的 zip 可能 LastWriteTime 更新（例如上次构建遗留），
            # 若按任意版本挑“最新”会把它复制成当前版本，导致发布包内容是旧版。
            $defaultZip = Get-ChildItem -LiteralPath $defaultOutDir -Filter ("P3dPyPad-v{0}-Portable-*.zip" -f $Version) -File -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if ($defaultZip -and ($defaultZip.FullName -ne $portableZip)) {
                Copy-Item -LiteralPath $defaultZip.FullName -Destination $portableZip -Force
            } elseif (-not (Test-Path -LiteralPath $portableZip)) {
                Ensure-PortableZip -SourceAppDir $padAppDir -TargetZipPath $portableZip
            }
            [void]$builtArtifacts.Add($portableZip)
            Write-BuildLog ("产出绿色便携 ZIP: {0}" -f $portableZip) 'OK'

            if ($PackageType -eq 'pad' -or $PackageType -eq 'all') {
                Invoke-InnoSetup -IsccExe $isccExe -TypeArg 'pad' -TargetOutDir $OutDir -SignCmd $SignTool
                $padExe = [System.IO.Path]::Combine($OutDir, ("P3dPyPad-Setup-v{0}.exe" -f $Version))
                if (Test-Path -LiteralPath $padExe) {
                    [void]$builtArtifacts.Add($padExe)
                    Write-BuildLog ("产出 Manifold 工作台安装包: {0}" -f $padExe) 'OK'
                }
            }
        }

    } finally {
        Pop-Location
    }

    # 6. 生成产物清单 JSON 与 SHA256SUMS.txt
    $manifestItems = New-Object System.Collections.ArrayList
    $shaLines      = New-Object System.Collections.ArrayList
    foreach ($artPath in ($builtArtifacts | Select-Object -Unique)) {
        if (Test-Path -LiteralPath $artPath -PathType Leaf) {
            $fi   = Get-Item -LiteralPath $artPath
            $hash = (Get-FileHash -LiteralPath $artPath -Algorithm SHA256).Hash.ToLowerInvariant()
            [void]$manifestItems.Add((New-Object PSObject -Property @{
                name   = $fi.Name
                path   = $fi.FullName
                size   = $fi.Length
                sizeMB = [math]::Round($fi.Length / 1MB, 2)
                sha256 = $hash
            }))
            [void]$shaLines.Add(("{0}  {1}" -f $hash, $fi.Name))
        }
    }

    $manifestObj = New-Object PSObject -Property @{
        version      = $Version
        package_type = $PackageType
        built_at     = (Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK')
        log_file     = $logFile
        artifacts    = $manifestItems.ToArray()
    }
    $manifestJsonPath = [System.IO.Path]::Combine($OutDir, ("build_artifacts_v{0}.json" -f $Version))
    $shaSumsPath      = [System.IO.Path]::Combine($OutDir, ("SHA256SUMS_v{0}.txt" -f $Version))

    [System.IO.File]::WriteAllText($manifestJsonPath, ($manifestObj | ConvertTo-Json -Depth 4), (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllText($shaSumsPath, (($shaLines.ToArray() -join "`r`n") + "`r`n"), (New-Object System.Text.UTF8Encoding($false)))

    Write-BuildLog "================ 构建完成，产物清单 ================" 'OK'
    foreach ($it in $manifestItems) {
        Write-BuildLog ("  - {0} | {1} MB | SHA256: {2}" -f $it.name, $it.sizeMB, $it.sha256) 'OK'
    }
    Write-BuildLog ("产物清单: {0}" -f $manifestJsonPath) 'INFO'
    Write-BuildLog ("校验和文件: {0}" -f $shaSumsPath) 'INFO'
    Write-BuildLog ("构建日志: {0}" -f $logFile) 'INFO'

    if ($OpenOutput) {
        Start-Process explorer.exe -ArgumentList ("`"{0}`"" -f $OutDir)
    }
    exit 0
} catch {
    Write-BuildLog ("构建失败: {0}" -f $_.Exception.Message) 'ERROR'
    Write-BuildLog ("详细日志: {0}" -f $logFile) 'ERROR'
    exit 1
}
