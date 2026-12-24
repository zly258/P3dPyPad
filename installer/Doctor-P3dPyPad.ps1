#Requires -Version 5.1
<#
.SYNOPSIS
    P3dPyPad 一键环境自检与诊断报告脚本（兼容 Windows PowerShell 5.1 与 PowerShell 7+）。

.DESCRIPTION
    全面检查 AutoCAD Plant 3D 版本与注册表、P3dPyPad.bundle 加载与多副本冲突、
    DEV_PROXY.py 与 variants.map（含 UTF-8 BOM 检测）、.NET、Node.js、
    Python/manifold3d/PySide6、关键目录写入权限与近期崩溃/热更新日志，
    生成可直接复制粘贴发给同事或技术支持的纯文本诊断报告，并对每个失败项给出中文修复建议。

.PARAMETER RepoRoot
    可选，P3dPyPad 仓库根目录路径。默认自动推导为本脚本所在目录的上一级。

.PARAMETER OutputFile
    可选，将诊断报告保存到指定文本文件。若省略则默认同时保存到 %LOCALAPPDATA%\P3dPyPad\Logs\doctor_YYYYMMDD_HHMMSS.txt。

.PARAMETER CopyToClipboard
    将完整诊断报告直接复制到 Windows 剪贴板，方便粘贴到聊天窗口或 Issue。

.PARAMETER NoSave
    仅在控制台打印报告，不写入日志文件。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Doctor-P3dPyPad.ps1
    运行体检并在控制台输出诊断报告，同时保存到本地日志目录。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Doctor-P3dPyPad.ps1 -CopyToClipboard
    运行体检并将完整诊断报告复制到剪贴板。
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = '',
    [string]$OutputFile = '',
    [switch]$CopyToClipboard,
    [switch]$NoSave
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue'

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $parentDir = Split-Path -Parent $PSScriptRoot
    if (-not [string]::IsNullOrWhiteSpace($parentDir) -and (Test-Path -LiteralPath $parentDir)) {
        $RepoRoot = (Resolve-Path -LiteralPath $parentDir).Path
    }
}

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

$script:Checks = New-Object System.Collections.ArrayList

function Add-Check {
    param(
        [string]$Category,
        [string]$Name,
        [ValidateSet('PASS', 'WARN', 'FAIL', 'INFO')]
        [string]$Status,
        [string]$Detail,
        [string]$Fix = ''
    )
    $obj = New-Object PSObject -Property @{
        Category = $Category
        Name     = $Name
        Status   = $Status
        Detail   = $Detail
        Fix      = $Fix
    }
    [void]$script:Checks.Add($obj)
}

function Test-IsAdmin {
    try {
        $id = [Security.Principal.WindowsIdentity]::GetCurrent()
        $p = New-Object Security.Principal.WindowsPrincipal($id)
        return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $false
    }
}

function Test-DirWritable {
    param([string]$PathToTest)
    try {
        if (-not (Test-Path -LiteralPath $PathToTest)) {
            $parent = Split-Path -Parent $PathToTest
            if ([string]::IsNullOrWhiteSpace($parent) -or -not (Test-Path -LiteralPath $parent)) {
                return $false
            }
            $PathToTest = $parent
        }
        $probe = Join-Path $PathToTest (".p3d_write_probe_{0}.tmp" -f ([Guid]::NewGuid().ToString('N')))
        [System.IO.File]::WriteAllText($probe, 'ok')
        Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue
        return $true
    } catch {
        return $false
    }
}

# ================= 1. 系统与运行环境 =================
$isAdmin = Test-IsAdmin
$osInfo = [Environment]::OSVersion.VersionString
$psVer = $PSVersionTable.PSVersion.ToString()
Add-Check -Category '系统环境' -Name '操作系统与 PowerShell' -Status 'INFO' `
    -Detail ("OS={0} | PS={1} | 管理员权限={2}" -f $osInfo, $psVer, $(if ($isAdmin) { '是' } else { '否' }))

# ================= 2. AutoCAD 与 Plant 3D 版本及注册表 =================
$acadRegKeys = @()
$hklmAcad = 'HKLM:\SOFTWARE\Autodesk\AutoCAD'
if (Test-Path -LiteralPath $hklmAcad) {
    $rels = Get-ChildItem -LiteralPath $hklmAcad -ErrorAction SilentlyContinue
    foreach ($rel in $rels) {
        $prods = Get-ChildItem -LiteralPath $rel.PSPath -ErrorAction SilentlyContinue
        foreach ($prod in $prods) {
            $props = Get-ItemProperty -LiteralPath $prod.PSPath -ErrorAction SilentlyContinue
            $prodName = ''
            if ($props -and ($props.PSObject.Properties.Name -contains 'ProductName')) {
                $prodName = [string]$props.ProductName
            }
            if (-not [string]::IsNullOrWhiteSpace($prodName)) {
                $acadRegKeys += ("{0}\{1} ({2})" -f $rel.PSChildName, $prod.PSChildName, $prodName)
            }
        }
    }
}
if ($acadRegKeys.Count -gt 0) {
    Add-Check -Category 'AutoCAD Plant 3D' -Name '注册表产品探测' -Status 'PASS' `
        -Detail ($acadRegKeys -join '; ')
} else {
    Add-Check -Category 'AutoCAD Plant 3D' -Name '注册表产品探测' -Status 'WARN' `
        -Detail '未在 HKLM\SOFTWARE\Autodesk\AutoCAD 读取到已安装产品键' `
        -Fix '若仅使用 Manifold 独立工作台或 Web 端可忽略；若需用 CAD 插件，请确认已安装 AutoCAD Plant 3D 2019-2027。'
}

$plantYears = @()
foreach ($yr in @('2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019')) {
    $arx = Join-Path $programFiles64 ("Autodesk\AutoCAD {0}\PLNT3D\PnP3dACPAdapter.arx" -f $yr)
    if (Test-Path -LiteralPath $arx) {
        $plantYears += $yr
    }
}
if ($plantYears.Count -gt 0) {
    Add-Check -Category 'AutoCAD Plant 3D' -Name 'Plant 3D 适配器 (PnP3dACPAdapter.arx)' -Status 'PASS' `
        -Detail ("已检测到 Plant 3D 版本: {0}" -f ($plantYears -join ', '))
} else {
    Add-Check -Category 'AutoCAD Plant 3D' -Name 'Plant 3D 适配器 (PnP3dACPAdapter.arx)' -Status 'WARN' `
        -Detail '默认 Program Files 路径未找到 PLNT3D\PnP3dACPAdapter.arx' `
        -Fix '请确认安装了 AutoCAD Plant 3D（而非普通 AutoCAD）；若安装在非 C 盘，可忽略此提示并手动核对安装目录。'
}

# ================= 3. Bundle 部署与多副本冲突 =================
$bundleLocations = @(
    @{ Label = 'ProgramFiles(推荐)'; Path = (Join-Path $programFiles64 'Autodesk\ApplicationPlugins\P3dPyPad.bundle') },
    @{ Label = 'ProgramData(旧版)';  Path = (Join-Path $programData 'Autodesk\ApplicationPlugins\P3dPyPad.bundle') },
    @{ Label = 'AppData(用户级)';    Path = (Join-Path $appData 'Autodesk\ApplicationPlugins\P3dPyPad.bundle') }
)
$foundBundles = @()
foreach ($loc in $bundleLocations) {
    if (Test-Path -LiteralPath $loc.Path) {
        $foundBundles += $loc
    }
}

if ($foundBundles.Count -eq 0) {
    Add-Check -Category 'CAD 插件 Bundle' -Name 'P3dPyPad.bundle 存在性' -Status 'FAIL' `
        -Detail '三个标准 ApplicationPlugins 目录下均未找到 P3dPyPad.bundle' `
        -Fix '请运行 installer\Install-P3dPyPad.ps1（或双击 P3dPyPad-Plugin-Setup-v1.5.0.exe）部署插件，然后重启 AutoCAD Plant 3D。'
} elseif ($foundBundles.Count -gt 1) {
    $pathsStr = ($foundBundles | ForEach-Object { "{0}: {1}" -f $_.Label, $_.Path }) -join ' | '
    Add-Check -Category 'CAD 插件 Bundle' -Name 'P3dPyPad.bundle 多副本冲突' -Status 'FAIL' `
        -Detail ("检测到 {0} 个副本并存，可能导致加载旧版 DLL：{1}" -f $foundBundles.Count, $pathsStr) `
        -Fix '请重新运行 installer\Install-P3dPyPad.ps1，脚本会自动备份并清理冲突的旧副本。'
} else {
    $activeBundle = $foundBundles[0]
    $pkgXml = Join-Path $activeBundle.Path 'PackageContents.xml'
    $dll19  = Join-Path $activeBundle.Path 'Contents\2019-2024\P3dPyPad.dll'
    $dll25  = Join-Path $activeBundle.Path 'Contents\2025-2027\P3dPyPad.dll'
    $missingParts = @()
    if (-not (Test-Path -LiteralPath $pkgXml)) { $missingParts += 'PackageContents.xml' }
    if (-not (Test-Path -LiteralPath $dll19))  { $missingParts += 'Contents\2019-2024\P3dPyPad.dll' }
    if (-not (Test-Path -LiteralPath $dll25))  { $missingParts += 'Contents\2025-2027\P3dPyPad.dll' }

    if ($missingParts.Count -gt 0) {
        Add-Check -Category 'CAD 插件 Bundle' -Name 'Bundle 文件完整性' -Status 'FAIL' `
            -Detail ("路径 {0} 缺少关键文件: {1}" -f $activeBundle.Path, ($missingParts -join ', ')) `
            -Fix '请重新编译或重新运行安装包/Install-P3dPyPad.ps1 补齐完整文件。'
    } elseif ($activeBundle.Label -like 'ProgramData*') {
        Add-Check -Category 'CAD 插件 Bundle' -Name 'Bundle 位置兼容性' -Status 'WARN' `
            -Detail ("当前位于 {0}，AutoCAD 2025+ 默认不再扫描 ProgramData" -f $activeBundle.Path) `
            -Fix '建议运行 Install-P3dPyPad.ps1 -Scope AllUsers 迁移到 Program Files（或 -Scope CurrentUser 迁移到 AppData）。'
    } else {
        $verInfo = ''
        try {
            [xml]$xmlDoc = Get-Content -LiteralPath $pkgXml -Raw -Encoding UTF8
            $verInfo = $xmlDoc.ApplicationPackage.AppVersion
        } catch { }
        Add-Check -Category 'CAD 插件 Bundle' -Name 'Bundle 部署状态' -Status 'PASS' `
            -Detail ("位置={0} | 版本={1} | 双框架 DLL 齐全" -f $activeBundle.Path, $verInfo)
    }
}

# 检查注册表 Loaded 记录（判断是否已被 AutoCAD 加载过）
$loadedMatches = @()
$hkcuAcad = 'HKCU:\Software\Autodesk\AutoCAD'
if (Test-Path -LiteralPath $hkcuAcad) {
    foreach ($rel in (Get-ChildItem -LiteralPath $hkcuAcad -ErrorAction SilentlyContinue)) {
        foreach ($prod in (Get-ChildItem -LiteralPath $rel.PSPath -ErrorAction SilentlyContinue)) {
            $lp = Join-Path $prod.PSPath 'Loaded'
            if (Test-Path -LiteralPath $lp) {
                foreach ($k in (Get-ChildItem -LiteralPath $lp -ErrorAction SilentlyContinue)) {
                    if ($k.PSChildName.ToUpperInvariant().Contains('P3DPYPAD')) {
                        $loadedMatches += ("{0}\{1} -> {2}" -f $rel.PSChildName, $prod.PSChildName, $k.PSChildName)
                    }
                }
            }
        }
    }
}
if ($loadedMatches.Count -gt 0) {
    Add-Check -Category 'CAD 插件 Bundle' -Name 'AutoCAD 加载记录 (HKCU Loaded)' -Status 'PASS' `
        -Detail ($loadedMatches -join '; ')
} else {
    Add-Check -Category 'CAD 插件 Bundle' -Name 'AutoCAD 加载记录 (HKCU Loaded)' -Status 'INFO' `
        -Detail '当前 HKCU\Loaded 中暂无 P3dPyPad 记录（首次安装后需启动一次 AutoCAD Plant 3D 才会写入）'
}

# ================= 4. DEV_PROXY 与 variants.map =================
$contentCandidates = New-Object System.Collections.ArrayList
if (-not [string]::IsNullOrWhiteSpace($env:PLANT3D_CONTENT_DIR)) {
    [void]$contentCandidates.Add($env:PLANT3D_CONTENT_DIR)
}
$contentDrives = @([System.IO.DriveInfo]::GetDrives() | Where-Object {
    $_.IsReady -and ($_.DriveType -eq [System.IO.DriveType]::Fixed -or $_.DriveType -eq [System.IO.DriveType]::Network)
} | ForEach-Object { $_.Name })
foreach ($drv in $contentDrives) {
    foreach ($yr in @('2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019')) {
        $p = [System.IO.Path]::Combine($drv, ("AutoCAD Plant 3D {0} Content\CPak Common" -f $yr))
        if (Test-Path -LiteralPath $p) {
            [void]$contentCandidates.Add($p)
        }
    }
}
$uniqueContent = @($contentCandidates | Select-Object -Unique)
if ($uniqueContent.Count -eq 0) {
    Add-Check -Category '热更新代理' -Name 'Plant 3D Content 目录' -Status 'WARN' `
        -Detail '未探测到 CPak Common 目录（PLANT3D_CONTENT_DIR 未设置且 C~F 盘无默认路径）' `
        -Fix '若需使用 CAD 插件 F5 热更新，请设置环境变量 PLANT3D_CONTENT_DIR 指向实际 CPak Common，并运行 Install-P3dPyPad.ps1。'
} else {
    foreach ($cpak in $uniqueContent) {
        $csDir = Join-Path $cpak 'CustomScripts'
        $proxyPy = Join-Path $csDir 'DEV_PROXY.py'
        $mapFile = Join-Path $csDir 'variants.map'
        $issues = @()
        if (-not (Test-Path -LiteralPath $proxyPy)) { $issues += '缺少 DEV_PROXY.py' }
        if (-not (Test-Path -LiteralPath $mapFile)) {
            $issues += '缺少 variants.map'
        } else {
            $bytes = [System.IO.File]::ReadAllBytes($mapFile)
            if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
                $issues += 'variants.map 含有 UTF-8 BOM（会破坏 Plant 3D 首行映射解析）'
            }
            $txt = [System.Text.Encoding]::UTF8.GetString($bytes)
            if ($txt -notmatch '(?m)^\s*DEV_PROXY\s*=') {
                $issues += 'variants.map 未注册 DEV_PROXY=DEV_PROXY'
            }
        }
        if ($issues.Count -eq 0) {
            Add-Check -Category '热更新代理' -Name ("CustomScripts ({0})" -f $cpak) -Status 'PASS' `
                -Detail 'DEV_PROXY.py 存在且 variants.map 为无 BOM 并已注册 DEV_PROXY'
        } else {
            Add-Check -Category '热更新代理' -Name ("CustomScripts ({0})" -f $cpak) -Status 'FAIL' `
                -Detail ($issues -join '；') `
                -Fix ("运行 Install-P3dPyPad.ps1 -ContentDir `"{0}`" 自动修复，修复后请完全退出并重启 AutoCAD Plant 3D。" -f $cpak)
        }
    }
}

# ================= 5. .NET / Node.js / Python-Manifold =================
$dotnetCmd = Get-Command 'dotnet.exe' -ErrorAction SilentlyContinue
if ($dotnetCmd) {
    $sdks = @()
    try { $sdks = @(& $dotnetCmd.Source --list-sdks 2>$null) } catch { }
    Add-Check -Category '运行与编译环境' -Name '.NET SDK' -Status 'PASS' `
        -Detail ("路径={0} | SDK 数量={1}" -f $dotnetCmd.Source, $sdks.Count)
} else {
    Add-Check -Category '运行与编译环境' -Name '.NET SDK' -Status 'INFO' `
        -Detail '未安装 .NET SDK（终端用户直接使用插件安装包无需安装；仅源码编译需要）'
}

$nodeCmd = Get-Command 'node.exe' -ErrorAction SilentlyContinue
if ($nodeCmd) {
    $nv = ''
    try { $nv = (& $nodeCmd.Source -v 2>$null) -join '' } catch { }
    $major = 0
    if ($nv -match '^v(\d+)\.') { $major = [int]$Matches[1] }
    if ($major -ge 18) {
        Add-Check -Category '运行与编译环境' -Name 'Node.js (Web 端)' -Status 'PASS' `
            -Detail ("版本={0} ({1})" -f $nv, $nodeCmd.Source)
    } else {
        Add-Check -Category '运行与编译环境' -Name 'Node.js (Web 端)' -Status 'WARN' `
            -Detail ("当前版本 {0} 低于要求的 18+" -f $nv) `
            -Fix '请升级 Node.js 至 18 LTS 及以上版本后再运行 npm start。'
    }
} else {
    Add-Check -Category '运行与编译环境' -Name 'Node.js (Web 端)' -Status 'WARN' `
        -Detail '未检测到 node.exe（仅影响本地托管 Web 工作台）' `
        -Fix '如需本地运行 npm start，请安装 Node.js 18+；若可直接访问外网，可用浏览器打开 https://zly258.github.io/P3dPyPad/。'
}

$pyCmd = Get-Command 'python.exe' -ErrorAction SilentlyContinue
if (-not $pyCmd) {
    Add-Check -Category '运行与编译环境' -Name 'Python + Manifold + PySide6' -Status 'WARN' `
        -Detail 'PATH 中未检测到 python.exe（如直接使用 Manifold 绿色版 EXE 可忽略）' `
        -Fix '源码运行 Manifold 桌面端请安装 Python 3.10+，再 pip install manifold3d PySide6 numpy matplotlib Pillow。'
} else {
    $probeCode = "import sys, importlib.util as u; req=['manifold3d','PySide6','numpy','PIL','matplotlib','numba']; ok=[m for m in req if u.find_spec(m)]; miss=[m for m in req if not u.find_spec(m)]; print(sys.version.split()[0] + '|' + ','.join(ok) + '|' + ','.join(miss))"
    $pyOut = ''
    try { $pyOut = (& $pyCmd.Source -c $probeCode 2>$null) -join '' } catch { }
    $parts = $pyOut -split '\|'
    if ($parts.Count -ge 3) {
        $pyVer = $parts[0]
        $okMods = $parts[1]
        $missMods = $parts[2]
        $coreMiss = @($missMods -split ',' | Where-Object { $_ -in @('manifold3d', 'PySide6', 'numpy', 'PIL') })
        if ($coreMiss.Count -eq 0) {
            Add-Check -Category '运行与编译环境' -Name 'Python + Manifold + PySide6' -Status 'PASS' `
                -Detail ("Python {0} ({1}) | 已就绪: {2} | 缺失可选: {3}" -f $pyVer, $pyCmd.Source, $okMods, $(if ([string]::IsNullOrWhiteSpace($missMods)) { '无' } else { $missMods }))
        } else {
            Add-Check -Category '运行与编译环境' -Name 'Python + Manifold + PySide6' -Status 'FAIL' `
                -Detail ("Python {0} ({1}) 缺少核心模块: {2}" -f $pyVer, $pyCmd.Source, ($coreMiss -join ', ')) `
                -Fix '请先 pip install manifold3d，再执行 pip install PySide6 numpy matplotlib Pillow（可选 numba）。'
        }
    } else {
        Add-Check -Category '运行与编译环境' -Name 'Python + Manifold + PySide6' -Status 'WARN' `
            -Detail ("检测到 {0} 但模块探测未返回预期格式" -f $pyCmd.Source) `
            -Fix '请确认当前 Python 已通过 pip 安装 dependencies（requirements.txt），或激活正确的虚拟环境后再执行 Doctor-P3dPyPad.ps1。'
    }
}

# ================= 6. 目录权限与关键文件 =================
$pfPlugins = Join-Path $programFiles64 'Autodesk\ApplicationPlugins'
$pfWritable = Test-DirWritable -PathToTest $pfPlugins
Add-Check -Category '目录与权限' -Name 'Program Files 插件目录写权限' `
    -Status $(if ($pfWritable) { 'PASS' } else { 'WARN' }) `
    -Detail ("{0} 可写={1}" -f $pfPlugins, $(if ($pfWritable) { '是' } else { '否' })) `
    -Fix $(if ($pfWritable) { '' } else { '安装系统级插件请右键以管理员身份运行；无管理员权限时请使用 Install-P3dPyPad.ps1 -Scope CurrentUser。' })

$userCfgDir = Join-Path $appData 'P3dPyPad'
$userWritable = Test-DirWritable -PathToTest $userCfgDir
Add-Check -Category '目录与权限' -Name '用户配置目录写权限 (%APPDATA%\P3dPyPad)' `
    -Status $(if ($userWritable) { 'PASS' } else { 'FAIL' }) `
    -Detail ("{0} 可写={1}" -f $userCfgDir, $(if ($userWritable) { '是' } else { '否' })) `
    -Fix $(if ($userWritable) { '' } else { '请检查当前 Windows 账号对 %APPDATA% 的读写权限或安全软件拦截策略。' })

$crashLog = Join-Path ([System.IO.Path]::GetTempPath()) 'p3dpypad_crash.log'
if (Test-Path -LiteralPath $crashLog) {
    $fi = Get-Item -LiteralPath $crashLog
    Add-Check -Category '日志线索' -Name 'Manifold 崩溃日志' -Status 'WARN' `
        -Detail ("存在崩溃日志: {0}（最后修改: {1}，大小: {2} 字节）" -f $crashLog, $fi.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $fi.Length) `
        -Fix '若近期 Manifold 桌面端发生过闪退，请把该日志文件一并发送给同事或提 Issue。'
} else {
    Add-Check -Category '日志线索' -Name 'Manifold 崩溃日志' -Status 'PASS' `
        -Detail '未发现近期崩溃日志 (%TEMP%\p3dpypad_crash.log)'
}

# ================= 汇总输出 =================
$passCnt = @($script:Checks | Where-Object { $_.Status -eq 'PASS' }).Count
$warnCnt = @($script:Checks | Where-Object { $_.Status -eq 'WARN' }).Count
$failCnt = @($script:Checks | Where-Object { $_.Status -eq 'FAIL' }).Count
$infoCnt = @($script:Checks | Where-Object { $_.Status -eq 'INFO' }).Count

$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('====================================================================')
[void]$sb.AppendLine('P3dPyPad 环境自检诊断报告（可直接复制粘贴发给同事）')
[void]$sb.AppendLine('====================================================================')
[void]$sb.AppendLine(("生成时间 : {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
[void]$sb.AppendLine(("主机/用户: {0} / {1}" -f $env:COMPUTERNAME, $env:USERNAME))
[void]$sb.AppendLine(("仓库路径 : {0}" -f $RepoRoot))
[void]$sb.AppendLine(("汇总统计 : PASS={0} | WARN={1} | FAIL={2} | INFO={3}" -f $passCnt, $warnCnt, $failCnt, $infoCnt))
[void]$sb.AppendLine('--------------------------------------------------------------------')

foreach ($c in $script:Checks) {
    [void]$sb.AppendLine(("[{0,-4}] [{1}] {2}" -f $c.Status, $c.Category, $c.Name))
    [void]$sb.AppendLine(("       详情: {0}" -f $c.Detail))
    if (-not [string]::IsNullOrWhiteSpace($c.Fix)) {
        [void]$sb.AppendLine(("       建议: {0}" -f $c.Fix))
    }
}
[void]$sb.AppendLine('====================================================================')

$reportText = $sb.ToString()
Write-Host $reportText

if (-not $NoSave) {
    if ([string]::IsNullOrWhiteSpace($OutputFile)) {
        $logDir = Join-Path $localAppData 'P3dPyPad\Logs'
        if (-not (Test-Path -LiteralPath $logDir)) {
            New-Item -ItemType Directory -Path $logDir -Force | Out-Null
        }
        $OutputFile = Join-Path $logDir ("doctor_{0}.txt" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
    }
    try {
        [System.IO.File]::WriteAllText($OutputFile, $reportText, (New-Object System.Text.UTF8Encoding($true)))
        Write-Host ("诊断报告已保存至: {0}" -f $OutputFile) -ForegroundColor Cyan
    } catch {
        Write-Host ("保存诊断报告失败: {0}" -f $_.Exception.Message) -ForegroundColor Yellow
    }
}

if ($CopyToClipboard) {
    try {
        $reportText | Set-Clipboard
        Write-Host "完整诊断报告已复制到剪贴板，可直接 Ctrl+V 粘贴给同事。" -ForegroundColor Green
    } catch {
        Write-Host ("复制到剪贴板失败: {0}" -f $_.Exception.Message) -ForegroundColor Yellow
    }
}

if ($failCnt -gt 0) {
    exit 1
}
exit 0
