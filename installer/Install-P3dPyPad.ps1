#Requires -Version 5.1
<#
.SYNOPSIS
    P3dPyPad 一键安装与部署脚本（兼容 Windows PowerShell 5.1 与 PowerShell 7+）。

.DESCRIPTION
    面向一线工程师与运维人员的幂等安装脚本，完成以下工作：
    1. 逐项探测本机依赖（AutoCAD Plant 3D 2019-2027、.NET SDK、Node.js、Python/Manifold/PySide6）并给出中文提示；
    2. 检查 acad.exe 进程占用，防止热覆盖 P3dPyPad.dll 失败；
    3. 自动部署 P3dPyPad.bundle（支持 AllUsers 系统级与 CurrentUser 用户级免管理员部署），并清理多副本冲突；
    4. 自动向已安装的 AutoCAD Plant 3D Content\CPak Common\CustomScripts 部署 DEV_PROXY.py，并以无 BOM ASCII 写入 variants.map；
    5. 可选同步 pyscripts 开源脚本库到本地可写目录（%LOCALAPPDATA%\P3dPyPad\pyscripts）；
    6. 全程落盘安装日志，任何部署步骤失败时自动回滚到安装前状态。

.PARAMETER RepoRoot
    P3dPyPad 仓库根目录路径。默认自动推导为本脚本所在目录的上一级。

.PARAMETER Scope
    AutoCAD 插件 Bundle 的安装作用域：
    - AllUsers：部署到 C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle（需管理员权限，受 SECURELOAD 信任，覆盖 2019-2027）
    - CurrentUser：部署到 %APPDATA%\Autodesk\ApplicationPlugins\P3dPyPad.bundle（免管理员权限）

.PARAMETER ContentDir
    手动指定一个或多个 Plant 3D 内容目录（CPak Common 路径）。未指定时自动读取 PLANT3D_CONTENT_DIR 并扫描常见盘符。

.PARAMETER BuildPlugin
    若本地尚未生成 build\bin\Release 下的双框架 DLL，尝试调用 dotnet build 自动编译。

.PARAMETER InstallScripts
    将仓库内的 pyscripts\ 同步到 %LOCALAPPDATA%\P3dPyPad\pyscripts，方便设计师在 PYPAD 中直接打开。默认开启。

.PARAMETER SkipRegistryClean
    跳过清理 HKCU 下 AutoCAD 旧版 Loaded / Applications 缓存。

.PARAMETER Force
    跳过交互式确认提示（适合静默部署）。

.PARAMETER DryRun
    预演模式：仅检测与打印将要执行的动作，不修改任何文件或注册表（与 -WhatIf 等效）。

.PARAMETER LogPath
    自定义安装日志文件路径。默认写入 %LOCALAPPDATA%\P3dPyPad\Logs\install_YYYYMMDD_HHMMSS.log。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-P3dPyPad.ps1 -DryRun
    以预演模式检查依赖与目标路径，不改动系统。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-P3dPyPad.ps1 -Scope CurrentUser
    免管理员权限安装到当前用户目录。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-P3dPyPad.ps1 -Scope AllUsers -ContentDir "D:\AutoCAD Plant 3D 2026 Content\CPak Common" -Force
    管理员模式静默部署，并指定自定义 Plant 3D 内容目录。
#>
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'Medium')]
param(
    [string]$RepoRoot = '',
    [ValidateSet('AllUsers', 'CurrentUser')]
    [string]$Scope = 'AllUsers',
    [string[]]$ContentDir = @(),
    [switch]$BuildPlugin,
    [bool]$InstallScripts = $true,
    [switch]$SkipRegistryClean,
    [switch]$Force,
    [switch]$DryRun,
    [string]$LogPath = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# 统一 DryRun 与 WhatIf 行为
$script:IsDryRun = [bool]($DryRun -or $WhatIfPreference)
$script:Timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
}
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path

$localAppData = [Environment]::GetFolderPath('LocalApplicationData')
$appData = [Environment]::GetFolderPath('ApplicationData')
$programData = [Environment]::GetFolderPath('CommonApplicationData')
$programFiles64 = $env:ProgramW6432
if ([string]::IsNullOrWhiteSpace($programFiles64)) {
    $programFiles64 = [Environment]::GetFolderPath('ProgramFiles')
}
if ([string]::IsNullOrWhiteSpace($programFiles64)) {
    $programFiles64 = 'C:\Program Files'
}

$logDir = Join-Path $localAppData 'P3dPyPad\Logs'
if ([string]::IsNullOrWhiteSpace($LogPath)) {
    $LogPath = Join-Path $logDir ("install_{0}.log" -f $script:Timestamp)
}
$backupRoot = Join-Path $localAppData ("P3dPyPad\Backups\install_{0}" -f $script:Timestamp)

# 回滚记录列表
$script:RollbackActions = New-Object System.Collections.ArrayList
$script:LogEnabled = $false

function Write-Log {
    param(
        [string]$Message,
        [ValidateSet('INFO', 'OK', 'WARN', 'ERROR', 'DRYRUN')]
        [string]$Level = 'INFO'
    )
    $timeStr = Get-Date -Format 'HH:mm:ss'
    $line = "[{0}] [{1}] {2}" -f $timeStr, $Level, $Message

    $color = 'White'
    switch ($Level) {
        'OK'     { $color = 'Green' }
        'WARN'   { $color = 'Yellow' }
        'ERROR'  { $color = 'Red' }
        'DRYRUN' { $color = 'Cyan' }
        default  { $color = 'Gray' }
    }
    Write-Host $line -ForegroundColor $color

    if ($script:LogEnabled) {
        try {
            Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
        } catch {
            # 写日志失败不阻断主流程
        }
    }
}

function Initialize-Logging {
    if ($script:IsDryRun) {
        Write-Log "当前处于 DryRun/WhatIf 预演模式，不会对磁盘或注册表做任何修改。" 'DRYRUN'
        return
    }
    $parent = Split-Path -Parent $LogPath
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $script:LogEnabled = $true
    Write-Log ("安装日志文件: {0}" -f $LogPath) 'INFO'
}

function Test-IsAdministrator {
    try {
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        $principal = New-Object Security.Principal.WindowsPrincipal($identity)
        return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $false
    }
}

function Add-RollbackAction {
    param(
        [string]$Type,
        [string]$Source,
        [string]$Destination
    )
    $item = New-Object PSObject -Property @{
        Type        = $Type
        Source      = $Source
        Destination = $Destination
    }
    [void]$script:RollbackActions.Add($item)
}

function Invoke-Rollback {
    if ($script:IsDryRun -or $script:RollbackActions.Count -eq 0) {
        return
    }
    Write-Log "检测到安装异常，开始自动回滚已做的变更..." 'WARN'
    for ($i = $script:RollbackActions.Count - 1; $i -ge 0; $i--) {
        $act = $script:RollbackActions[$i]
        try {
            switch ($act.Type) {
                'RemovePath' {
                    if (Test-Path -LiteralPath $act.Destination) {
                        Remove-Item -LiteralPath $act.Destination -Recurse -Force -ErrorAction SilentlyContinue
                        Write-Log ("回滚：已删除临时/半成品路径 {0}" -f $act.Destination) 'WARN'
                    }
                }
                'RestoreDir' {
                    if (Test-Path -LiteralPath $act.Destination) {
                        Remove-Item -LiteralPath $act.Destination -Recurse -Force -ErrorAction SilentlyContinue
                    }
                    if (Test-Path -LiteralPath $act.Source) {
                        $destParent = Split-Path -Parent $act.Destination
                        if (-not (Test-Path -LiteralPath $destParent)) {
                            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
                        }
                        Move-Item -LiteralPath $act.Source -Destination $act.Destination -Force
                        Write-Log ("回滚：已恢复目录 {0}" -f $act.Destination) 'OK'
                    }
                }
                'RestoreFile' {
                    if (Test-Path -LiteralPath $act.Source) {
                        Copy-Item -LiteralPath $act.Source -Destination $act.Destination -Force
                        Write-Log ("回滚：已恢复文件 {0}" -f $act.Destination) 'OK'
                    }
                }
            }
        } catch {
            Write-Log ("回滚单项失败 ({0}): {1}" -f $act.Destination, $_.Exception.Message) 'ERROR'
        }
    }
    Write-Log "回滚流程执行完毕。" 'WARN'
}

function Get-DetectedPlant3DInstallations {
    $found = New-Object System.Collections.ArrayList
    $years = @('2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019')
    foreach ($yr in $years) {
        $cadDir = Join-Path $programFiles64 ("Autodesk\AutoCAD {0}" -f $yr)
        $arx = Join-Path $cadDir 'PLNT3D\PnP3dACPAdapter.arx'
        if (Test-Path -LiteralPath $arx) {
            [void]$found.Add((New-Object PSObject -Property @{
                Year       = $yr
                InstallDir = $cadDir
                AdapterArx = $arx
            }))
        }
    }
    return ,$found
}

function Get-DetectedContentDirs {
    param([string[]]$ExplicitDirs)
    $dirs = New-Object System.Collections.ArrayList
    $seen = @{}

    $candidates = New-Object System.Collections.ArrayList
    foreach ($d in $ExplicitDirs) {
        if (-not [string]::IsNullOrWhiteSpace($d)) {
            [void]$candidates.Add($d)
        }
    }
    if (-not [string]::IsNullOrWhiteSpace($env:PLANT3D_CONTENT_DIR)) {
        [void]$candidates.Add($env:PLANT3D_CONTENT_DIR)
    }

    $years = @('2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019')
    $drives = @([System.IO.DriveInfo]::GetDrives() | Where-Object {
        $_.IsReady -and ($_.DriveType -eq [System.IO.DriveType]::Fixed -or $_.DriveType -eq [System.IO.DriveType]::Network)
    } | ForEach-Object { $_.Name })
    foreach ($drv in $drives) {
        foreach ($yr in $years) {
            [void]$candidates.Add(([System.IO.Path]::Combine($drv, ("AutoCAD Plant 3D {0} Content\CPak Common" -f $yr))))
        }
    }

    foreach ($cand in $candidates) {
        if (Test-Path -LiteralPath $cand -PathType Container) {
            $full = (Resolve-Path -LiteralPath $cand).Path
            $key = $full.ToLowerInvariant()
            if (-not $seen.ContainsKey($key)) {
                $seen[$key] = $true
                [void]$dirs.Add($full)
            }
        }
    }
    return ,$dirs
}

function Test-Dependencies {
    Write-Log "========== [1/5] 依赖环境逐项探测 ==========" 'INFO'

    # 1. AutoCAD Plant 3D
    $plantInstalls = Get-DetectedPlant3DInstallations
    if ($plantInstalls.Count -gt 0) {
        $yrList = ($plantInstalls | ForEach-Object { $_.Year }) -join ', '
        Write-Log ("检测到 AutoCAD Plant 3D 版本: {0}" -f $yrList) 'OK'
    } else {
        Write-Log "未在默认目录检测到 AutoCAD Plant 3D (2019-2027)。如安装于自定义路径，仍可继续部署 Bundle。" 'WARN'
    }

    # 2. 运行中的 acad.exe 进程
    $acadProcs = @(Get-Process -Name 'acad' -ErrorAction SilentlyContinue)
    if ($acadProcs.Count -gt 0) {
        Write-Log ("检测到 {0} 个正在运行的 AutoCAD 进程 (acad.exe)。直接覆盖 P3dPyPad.dll 可能因文件占用失败。" -f $acadProcs.Count) 'WARN'
        if (-not $script:IsDryRun -and -not $Force) {
            $answer = Read-Host "建议先保存图纸并关闭 AutoCAD Plant 3D。是否仍要继续？(输入 Y 继续，其他键中止)"
            if ($answer -notmatch '^(Y|y)$') {
                throw "用户已中止安装，请关闭 AutoCAD Plant 3D 后重新运行本脚本。"
            }
        }
    } else {
        Write-Log "未检测到运行中的 AutoCAD 进程，可安全部署插件文件。" 'OK'
    }

    # 3. .NET SDK（仅源码编译时需要）
    $dotnetCmd = Get-Command 'dotnet.exe' -ErrorAction SilentlyContinue
    if ($dotnetCmd) {
        $ver = ''
        try { $ver = (& $dotnetCmd.Source --version 2>$null) -join '' } catch { }
        Write-Log ("检测到 .NET SDK: {0} ({1})" -f $ver, $dotnetCmd.Source) 'OK'
    } else {
        Write-Log "未检测到 .NET SDK（仅使用已编译 DLL 部署插件时无需安装；如需源码编译请安装 .NET 8 SDK）。" 'INFO'
    }

    # 4. Node.js（Web 工作台）
    $nodeCmd = Get-Command 'node.exe' -ErrorAction SilentlyContinue
    if ($nodeCmd) {
        $nodeVer = ''
        try { $nodeVer = (& $nodeCmd.Source -v 2>$null) -join '' } catch { }
        Write-Log ("检测到 Node.js: {0}（本地 Web 工作台可用 npm start 启动）" -f $nodeVer) 'OK'
    } else {
        Write-Log "未检测到 Node.js 18+（仅影响本地托管 Web 工作台，不影响 CAD 插件与 Manifold 桌面端）。" 'INFO'
    }

    # 5. Python 与 manifold3d / PySide6（仅源码运行 Manifold 时需要）
    $pyCmd = Get-Command 'python.exe' -ErrorAction SilentlyContinue
    if ($pyCmd) {
        $pyCheck = ''
        try {
            $pyCheck = (& $pyCmd.Source -c "import sys; mods=[]; [mods.append(m) for m in ('manifold3d','PySide6','numpy','PIL') if __import__('importlib.util').util.find_spec(m)]; print(sys.version.split()[0] + '|' + ','.join(mods))" 2>$null) -join ''
        } catch { }
        if ($pyCheck -match 'manifold3d' -and $pyCheck -match 'PySide6') {
            Write-Log ("检测到 Python Manifold 环境就绪: {0}" -f $pyCheck) 'OK'
        } else {
            Write-Log ("检测到 Python ({0})，但未同时就绪 manifold3d 与 PySide6。提示：pip install manifold3d，或直接使用 Manifold 绿色版。" -f $pyCheck) 'WARN'
        }
    } else {
        Write-Log "未检测到系统 Python（若使用 Manifold 绿色版 EXE 或仅用 CAD 插件，无需安装 Python）。" 'INFO'
    }
}

function Ensure-PluginBinaries {
    Write-Log "========== [2/5] 检查插件编译产物 ==========" 'INFO'
    $releaseDir = Join-Path $RepoRoot 'build\bin\Release'
    $dll2019 = Join-Path $releaseDir '2019-2024\P3dPyPad.dll'
    $dll2025 = Join-Path $releaseDir '2025-2027\P3dPyPad.dll'
    $pkgXml  = Join-Path $RepoRoot 'installer\PackageContents.xml'

    if (-not (Test-Path -LiteralPath $pkgXml)) {
        throw ("缺少插件清单文件: {0}" -f $pkgXml)
    }

    if ((-not (Test-Path -LiteralPath $dll2019) -or -not (Test-Path -LiteralPath $dll2025)) -and $BuildPlugin) {
        $dotnetCmd = Get-Command 'dotnet.exe' -ErrorAction SilentlyContinue
        if (-not $dotnetCmd) {
            throw "已指定 -BuildPlugin 但未找到 dotnet.exe，请先安装 .NET SDK 或使用已发布的安装包。"
        }
        if ($script:IsDryRun) {
            Write-Log "[DryRun] 将执行: dotnet build P3dPyPad.sln -c Release -p:SkipBundleDeploy=true" 'DRYRUN'
        } else {
            Write-Log "正在编译双框架插件 (Release, SkipBundleDeploy=true)..." 'INFO'
            Push-Location $RepoRoot
            try {
                & $dotnetCmd.Source build 'P3dPyPad.sln' -c Release -p:SkipBundleDeploy=true
                if ($LASTEXITCODE -ne 0) {
                    throw ("dotnet build 编译失败，退出码: {0}" -f $LASTEXITCODE)
                }
            } finally {
                Pop-Location
            }
        }
    }

    $missing = @()
    if (-not (Test-Path -LiteralPath $dll2019)) { $missing += $dll2019 }
    if (-not (Test-Path -LiteralPath $dll2025)) { $missing += $dll2025 }

    if ($missing.Count -gt 0) {
        if ($script:IsDryRun) {
            Write-Log ("[DryRun] 提示：当前未找到 Release DLL（{0}）。正式安装前请先运行 dotnet build P3dPyPad.sln -c Release -p:SkipBundleDeploy=true 或追加 -BuildPlugin。" -f ($missing -join '; ')) 'WARN'
            return $false
        }
        throw ("未找到已编译的插件 DLL：{0}。请先执行 'dotnet build P3dPyPad.sln -c Release -p:SkipBundleDeploy=true'，或重新运行本脚本并追加 -BuildPlugin。" -f ($missing -join '; '))
    }

    Write-Log "双框架 Release 产物校验通过（2019-2024 与 2025-2027）。" 'OK'
    return $true
}

function Deploy-PluginBundle {
    param([bool]$HasBinaries)
    Write-Log "========== [3/5] 部署 P3dPyPad.bundle ==========" 'INFO'

    $bundleAllUsers    = Join-Path $programFiles64 'Autodesk\ApplicationPlugins\P3dPyPad.bundle'
    $bundleProgramData = Join-Path $programData 'Autodesk\ApplicationPlugins\P3dPyPad.bundle'
    $bundleCurrentUser = Join-Path $appData 'Autodesk\ApplicationPlugins\P3dPyPad.bundle'

    $targetBundle = if ($Scope -eq 'AllUsers') { $bundleAllUsers } else { $bundleCurrentUser }
    $conflictBundles = @($bundleAllUsers, $bundleProgramData, $bundleCurrentUser) | Where-Object { $_ -ne $targetBundle }

    if ($Scope -eq 'AllUsers' -and -not (Test-IsAdministrator)) {
        if ($script:IsDryRun) {
            Write-Log "[DryRun] 警告：AllUsers 模式写入 Program Files 需要管理员权限。若无管理员权限，请改用 -Scope CurrentUser。" 'WARN'
        } else {
            throw "当前未以管理员身份运行，无法写入 '$targetBundle'。请右键以管理员身份运行 PowerShell，或改用 '-Scope CurrentUser' 进行免管理员安装。"
        }
    }

    Write-Log ("目标 Bundle 路径 ({0}): {1}" -f $Scope, $targetBundle) 'INFO'

    if ($script:IsDryRun) {
        foreach ($c in $conflictBundles) {
            if (Test-Path -LiteralPath $c) {
                Write-Log ("[DryRun] 将备份并移除冲突旧副本: {0}" -f $c) 'DRYRUN'
            }
        }
        Write-Log ("[DryRun] 将先写入临时目录 '{0}.staging'，校验通过后原子切换到 '{0}'" -f $targetBundle) 'DRYRUN'
        return
    }

    if (-not $HasBinaries) {
        throw "缺少插件编译产物，无法部署 Bundle。"
    }

    if (-not $PSCmdlet.ShouldProcess($targetBundle, '部署 P3dPyPad.bundle')) {
        return
    }

    $releaseDir = Join-Path $RepoRoot 'build\bin\Release'
    $stagingDir = $targetBundle + '.staging'
    if (Test-Path -LiteralPath $stagingDir) {
        Remove-Item -LiteralPath $stagingDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $stagingDir -Force | Out-Null
    Add-RollbackAction -Type 'RemovePath' -Source '' -Destination $stagingDir

    # 1. 组装 staging 目录
    Copy-Item -LiteralPath (Join-Path $RepoRoot 'installer\PackageContents.xml') -Destination $stagingDir -Force
    $iconPath = Join-Path $RepoRoot 'installer\app_icon.ico'
    if (Test-Path -LiteralPath $iconPath) {
        Copy-Item -LiteralPath $iconPath -Destination $stagingDir -Force
    }

    $pairs = @(
        @{ Src = (Join-Path $releaseDir '2019-2024'); Dst = (Join-Path $stagingDir 'Contents\2019-2024') },
        @{ Src = (Join-Path $releaseDir '2025-2027'); Dst = (Join-Path $stagingDir 'Contents\2025-2027') }
    )
    foreach ($p in $pairs) {
        New-Item -ItemType Directory -Path $p.Dst -Force | Out-Null
        foreach ($fileName in @('P3dPyPad.dll', 'ICSharpCode.AvalonEdit.dll', 'P3dPyPad.deps.json')) {
            $srcFile = Join-Path $p.Src $fileName
            if (Test-Path -LiteralPath $srcFile) {
                Copy-Item -LiteralPath $srcFile -Destination $p.Dst -Force
            }
        }
        $resSrc = Join-Path $p.Src 'Resources'
        if (Test-Path -LiteralPath $resSrc) {
            Copy-Item -LiteralPath $resSrc -Destination (Join-Path $p.Dst 'Resources') -Recurse -Force
        }
    }

    # 共享 Resources 目录（供 DEV_PROXY.py 定位）
    $sharedResSrc = Join-Path $releaseDir '2025-2027\Resources'
    if (-not (Test-Path -LiteralPath $sharedResSrc)) {
        $sharedResSrc = Join-Path $RepoRoot 'src\P3dPyPad\Resources'
    }
    if (Test-Path -LiteralPath $sharedResSrc) {
        Copy-Item -LiteralPath $sharedResSrc -Destination (Join-Path $stagingDir 'Contents\Resources') -Recurse -Force
    }

    # 2. 校验 staging 完整性
    foreach ($mustExist in @(
        (Join-Path $stagingDir 'PackageContents.xml'),
        (Join-Path $stagingDir 'Contents\2019-2024\P3dPyPad.dll'),
        (Join-Path $stagingDir 'Contents\2025-2027\P3dPyPad.dll')
    )) {
        if (-not (Test-Path -LiteralPath $mustExist)) {
            throw ("暂存目录完整性校验失败，缺少: {0}" -f $mustExist)
        }
    }

    # 3. 备份并清理冲突副本
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    $idx = 0
    foreach ($c in $conflictBundles) {
        if (Test-Path -LiteralPath $c) {
            $idx++
            $bak = Join-Path $backupRoot ("conflict_{0}_P3dPyPad.bundle" -f $idx)
            try {
                Move-Item -LiteralPath $c -Destination $bak -Force
                Add-RollbackAction -Type 'RestoreDir' -Source $bak -Destination $c
                Write-Log ("已备份并清理冲突副本: {0} -> {1}" -f $c, $bak) 'OK'
            } catch {
                Write-Log ("警告：无法清理冲突副本 {0}（可能权限不足）：{1}" -f $c, $_.Exception.Message) 'WARN'
            }
        }
    }

    # 4. 备份现有目标并原子切换
    $targetParent = Split-Path -Parent $targetBundle
    if (-not (Test-Path -LiteralPath $targetParent)) {
        New-Item -ItemType Directory -Path $targetParent -Force | Out-Null
    }
    if (Test-Path -LiteralPath $targetBundle) {
        $oldBak = Join-Path $backupRoot 'previous_target_P3dPyPad.bundle'
        Move-Item -LiteralPath $targetBundle -Destination $oldBak -Force
        Add-RollbackAction -Type 'RestoreDir' -Source $oldBak -Destination $targetBundle
        Write-Log ("已备份旧版 Bundle 到: {0}" -f $oldBak) 'INFO'
    } else {
        Add-RollbackAction -Type 'RemovePath' -Source '' -Destination $targetBundle
    }

    Move-Item -LiteralPath $stagingDir -Destination $targetBundle -Force
    Write-Log ("P3dPyPad.bundle 部署成功: {0}" -f $targetBundle) 'OK'
}

function Register-DevProxyAndMap {
    Write-Log "========== [4/5] 部署 DEV_PROXY.py 与 variants.map ==========" 'INFO'
    $sourceProxy = Join-Path $RepoRoot 'src\P3dPyPad\Resources\DEV_PROXY.py'
    if (-not (Test-Path -LiteralPath $sourceProxy)) {
        Write-Log ("未找到源码代理脚本: {0}，跳过热更新代理部署。" -f $sourceProxy) 'WARN'
        return
    }

    $contentDirs = Get-DetectedContentDirs -ExplicitDirs $ContentDir
    if ($contentDirs.Count -eq 0) {
        Write-Log "未探测到任何 AutoCAD Plant 3D Content\CPak Common 目录。如需启用 F5 热更新，请用 -ContentDir 指定路径或设置环境变量 PLANT3D_CONTENT_DIR。" 'WARN'
        return
    }

    $asciiNoBom = New-Object System.Text.ASCIIEncoding
    foreach ($cpak in $contentDirs) {
        $customScriptsDir = Join-Path $cpak 'CustomScripts'
        $targetProxy = Join-Path $customScriptsDir 'DEV_PROXY.py'
        $mapPath = Join-Path $customScriptsDir 'variants.map'

        if ($script:IsDryRun) {
            Write-Log ("[DryRun] 将复制 DEV_PROXY.py 到 {0}，并确保 {1} 含无 BOM 的 DEV_PROXY=DEV_PROXY" -f $targetProxy, $mapPath) 'DRYRUN'
            continue
        }

        if (-not $PSCmdlet.ShouldProcess($customScriptsDir, '部署 DEV_PROXY.py 并注册 variants.map')) {
            continue
        }

        if (-not (Test-Path -LiteralPath $customScriptsDir)) {
            New-Item -ItemType Directory -Path $customScriptsDir -Force | Out-Null
        }

        Copy-Item -LiteralPath $sourceProxy -Destination $targetProxy -Force

        $lines = New-Object System.Collections.ArrayList
        $alreadyRegistered = $false
        if (Test-Path -LiteralPath $mapPath) {
            # 备份原 variants.map 以支持回滚
            New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
            $safeName = ($cpak -replace '[:\\/\s]', '_') + '_variants.map.bak'
            $mapBak = Join-Path $backupRoot $safeName
            Copy-Item -LiteralPath $mapPath -Destination $mapBak -Force
            Add-RollbackAction -Type 'RestoreFile' -Source $mapBak -Destination $mapPath

            # 去除可能存在的 UTF-8 BOM
            $rawBytes = [System.IO.File]::ReadAllBytes($mapPath)
            $startIdx = 0
            if ($rawBytes.Length -ge 3 -and $rawBytes[0] -eq 0xEF -and $rawBytes[1] -eq 0xBB -and $rawBytes[2] -eq 0xBF) {
                $startIdx = 3
                Write-Log ("检测到 {0} 含有 UTF-8 BOM，将自动剥离以防 Plant 3D 首行映射解析失败。" -f $mapPath) 'WARN'
            }
            $contentText = [System.Text.Encoding]::UTF8.GetString($rawBytes, $startIdx, $rawBytes.Length - $startIdx)
            foreach ($ln in ($contentText -split "`r?`n")) {
                $trimmed = $ln.Trim()
                if ($trimmed.Length -gt 0) {
                    [void]$lines.Add($trimmed)
                    if ($trimmed -match '^DEV_PROXY\s*=') {
                        $alreadyRegistered = $true
                    }
                }
            }
        }

        if (-not $alreadyRegistered) {
            [void]$lines.Add('DEV_PROXY=DEV_PROXY')
        }

        $finalText = ($lines.ToArray() -join "`r`n") + "`r`n"
        [System.IO.File]::WriteAllText($mapPath, $finalText, $asciiNoBom)
        Write-Log ("已部署 DEV_PROXY.py 并校验无 BOM variants.map: {0}" -f $customScriptsDir) 'OK'
    }
}

function Clean-AutoCadRegistryCache {
    if ($SkipRegistryClean) {
        Write-Log "已按参数跳过 AutoCAD 注册表缓存清理。" 'INFO'
        return
    }
    $acadRoot = 'HKCU:\Software\Autodesk\AutoCAD'
    if (-not (Test-Path -LiteralPath $acadRoot)) {
        return
    }
    $releases = Get-ChildItem -LiteralPath $acadRoot -ErrorAction SilentlyContinue
    foreach ($rel in $releases) {
        $products = Get-ChildItem -LiteralPath $rel.PSPath -ErrorAction SilentlyContinue
        foreach ($prod in $products) {
            $appKey = Join-Path $prod.PSPath 'Applications\P3dPyPad'
            if (Test-Path -LiteralPath $appKey) {
                if ($script:IsDryRun) {
                    Write-Log ("[DryRun] 将清理旧注册表键: {0}" -f $appKey) 'DRYRUN'
                } else {
                    Remove-Item -LiteralPath $appKey -Recurse -Force -ErrorAction SilentlyContinue
                    Write-Log ("已清理旧注册表缓存: {0}" -f $appKey) 'INFO'
                }
            }
            $loadedPath = Join-Path $prod.PSPath 'Loaded'
            if (Test-Path -LiteralPath $loadedPath) {
                $loadedKeys = Get-ChildItem -LiteralPath $loadedPath -ErrorAction SilentlyContinue
                foreach ($lk in $loadedKeys) {
                    if ($lk.PSChildName.ToUpperInvariant().Contains('P3DPYPAD.BUNDLE')) {
                        if ($script:IsDryRun) {
                            Write-Log ("[DryRun] 将清理旧 Loaded 缓存: {0}" -f $lk.PSPath) 'DRYRUN'
                        } else {
                            Remove-Item -LiteralPath $lk.PSPath -Recurse -Force -ErrorAction SilentlyContinue
                            Write-Log ("已清理旧 Loaded 缓存: {0}" -f $lk.PSChildName) 'INFO'
                        }
                    }
                }
            }
        }
    }
}

function Sync-LocalPyScripts {
    Write-Log "========== [5/5] 同步本地可写脚本库与收尾 ==========" 'INFO'
    $srcScripts = Join-Path $RepoRoot 'pyscripts'
    $dstScripts = Join-Path $localAppData 'P3dPyPad\pyscripts'
    if (-not $InstallScripts) {
        Write-Log "已跳过同步本地 pyscripts（-InstallScripts:$false）。" 'INFO'
        return
    }
    if (-not (Test-Path -LiteralPath $srcScripts)) {
        Write-Log ("仓库中未找到 pyscripts 目录: {0}，跳过同步。" -f $srcScripts) 'WARN'
        return
    }
    if ($script:IsDryRun) {
        Write-Log ("[DryRun] 将同步开源构件脚本库到可写目录: {0}" -f $dstScripts) 'DRYRUN'
        return
    }
    if (-not $PSCmdlet.ShouldProcess($dstScripts, '同步 pyscripts 脚本库')) {
        return
    }
    if (-not (Test-Path -LiteralPath $dstScripts)) {
        New-Item -ItemType Directory -Path $dstScripts -Force | Out-Null
    }
    Copy-Item -Path (Join-Path $srcScripts '*') -Destination $dstScripts -Recurse -Force
    Write-Log ("已同步开源构件脚本库到: {0}" -f $dstScripts) 'OK'
}

try {
    Initialize-Logging
    Write-Log ("P3dPyPad 一键安装启动 | 仓库目录: {0} | 作用域: {1}" -f $RepoRoot, $Scope) 'INFO'

    Test-Dependencies
    $hasBinaries = Ensure-PluginBinaries
    Deploy-PluginBundle -HasBinaries $hasBinaries
    Register-DevProxyAndMap
    Clean-AutoCadRegistryCache
    Sync-LocalPyScripts

    Write-Log "============================================================" 'OK'
    if ($script:IsDryRun) {
        Write-Log "DryRun 预演完成，未对系统做任何更改。去掉 -DryRun 即可正式执行。" 'DRYRUN'
    } else {
        Write-Log "P3dPyPad 部署完成！请完全退出并重新启动 AutoCAD Plant 3D。" 'OK'
        Write-Log "启动后请点击 Ribbon「参数化构件」->「脚本测试」(或输入命令 PYPAD)。" 'OK'
        Write-Log ("如需排查环境，请运行: powershell -ExecutionPolicy Bypass -File `"{0}`"" -f (Join-Path $PSScriptRoot 'Doctor-P3dPyPad.ps1')) 'INFO'
    }
    exit 0
} catch {
    Write-Log ("安装失败: {0}" -f $_.Exception.Message) 'ERROR'
    Invoke-Rollback
    if ($script:LogEnabled) {
        Write-Log ("请查看完整日志并附给技术支持: {0}" -f $LogPath) 'ERROR'
    }
    exit 1
}
