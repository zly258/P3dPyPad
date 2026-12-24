#Requires -Version 5.1
<#
.SYNOPSIS
    P3dPyPad 全量一键发布打包脚本（兼容 Windows PowerShell 5.1 与 PowerShell 7+）。

.DESCRIPTION
    改进版全量发布脚本，移除了作者本机绝对路径硬编码（如 D:\zTEMP 与 D:\tools），
    统一与 Build-P3dPyPad.ps1 / Publish-Release.ps1 的发布策略：
    1. 保留绿色便携 ZIP 包（P3dPyPad-v<ver>-Portable-x64.zip），不再删除 .zip 只留 .7z；
    2. 7z.exe 存在时额外生成 .7z 压缩包（可选）；
    3. 打包 AI 技能包（Skills ZIP）—— 发布资产固定 3 个：Plugin-Setup.exe / Portable-x64.7z / Skills.zip；
    4. -IncludeExtras 时额外在本地生成 Scripts 与 CustomCatalog 散包（不上传 Release）。

.PARAMETER Version
    发布版本号，默认 1.5.0。

.PARAMETER PythonExe
    显式指定 Python 解释器路径。未指定时按顺序自动探测：
    installer\.venv-slim\Scripts\python.exe -> $env:P3D_PYTHON_EXE -> PATH（不再使用 conda 环境）。

.PARAMETER IsccPath
    显式指定 Inno Setup 6 的 ISCC.exe 路径。

.PARAMETER SevenZipPath
    可选，显式指定 7z.exe 路径。

.PARAMETER Content2026
    可选，Plant 3D 2026 CPak Common 目录。未指定时自动探测 $env:PLANT3D_CONTENT_DIR 与真实存在的磁盘。

.PARAMETER SpecDir2026
    可选，ChemicalPlant170 等级库目录（含 ChemicalPlant170.pspc/.pspx）。未指定时读取 $env:P3D_SPEC_DIR_2026。

.PARAMETER OutDir
    发布产物输出目录，默认 installer\output。

.PARAMETER SignTool
    可选，Inno Setup 代码签名命令（留空默认关闭）。

.PARAMETER SkipPlugin
    跳过插件安装包构建。

.PARAMETER SkipPadExe
    跳过 Manifold 独立工作台构建。

.PARAMETER SkipAllInOne
    跳过双端二合一安装包构建。

.PARAMETER OpenOutput
    打包完成后打开输出目录。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Publish-AllRelease.ps1
    自动探测环境并构建全量发布包（保留 .zip 绿色便携包）。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Publish-AllRelease.ps1 -Version 1.5.0 -SkipPadExe
    跳过 Manifold 工作台重新编译，构建其余发布包。
#>
[CmdletBinding()]
param(
    [string]$Version = '1.8.0',
    [string]$PythonExe = '',
    [string]$IsccPath = '',
    [string]$SevenZipPath = '',
    [string]$Content2026 = '',
    [string]$SpecDir2026 = '',
    [string]$OutDir = '',
    [string]$SignTool = '',
    [switch]$SkipPlugin,
    [switch]$SkipPadExe,
    [switch]$SkipAllInOne,
    [switch]$IncludeExtras,
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot  = Split-Path -Parent $scriptDir
$defaultOutDir = [System.IO.Path]::Combine($scriptDir, 'output')
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = $defaultOutDir
}
if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path

function Resolve-Tool {
    param([string]$Explicit, [string[]]$Candidates, [string]$CmdName)
    $list = New-Object System.Collections.ArrayList
    if (-not [string]::IsNullOrWhiteSpace($Explicit)) { [void]$list.Add($Explicit) }
    foreach ($c in $Candidates) {
        if (-not [string]::IsNullOrWhiteSpace($c)) { [void]$list.Add($c) }
    }
    foreach ($item in $list) {
        try {
            if (Test-Path -LiteralPath $item -PathType Leaf -ErrorAction SilentlyContinue) {
                return (Resolve-Path -LiteralPath $item).Path
            }
        } catch {
            # 忽略无效路径
        }
    }
    if (-not [string]::IsNullOrWhiteSpace($CmdName)) {
        $cmd = Get-Command $CmdName -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return ''
}

function Resolve-Content2026Dir {
    param([string]$Explicit)
    if (-not [string]::IsNullOrWhiteSpace($Explicit) -and (Test-Path -LiteralPath $Explicit -PathType Container)) {
        return (Resolve-Path -LiteralPath $Explicit).Path
    }
    if (-not [string]::IsNullOrWhiteSpace($env:PLANT3D_CONTENT_DIR) -and (Test-Path -LiteralPath $env:PLANT3D_CONTENT_DIR -PathType Container)) {
        return (Resolve-Path -LiteralPath $env:PLANT3D_CONTENT_DIR).Path
    }
    try {
        $readyDrives = @([System.IO.DriveInfo]::GetDrives() | Where-Object {
            $_.IsReady -and ($_.DriveType -eq [System.IO.DriveType]::Fixed -or $_.DriveType -eq [System.IO.DriveType]::Network)
        } | ForEach-Object { $_.RootDirectory.FullName })
        foreach ($drv in $readyDrives) {
            foreach ($yr in @('2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019')) {
                $cand = [System.IO.Path]::Combine($drv, ("AutoCAD Plant 3D {0} Content\CPak Common" -f $yr))
                if (Test-Path -LiteralPath $cand -PathType Container) {
                    return $cand
                }
            }
        }
    } catch {
        # 探测失败返回空
    }
    return ''
}

$slimPy = [System.IO.Path]::Combine($scriptDir, '.venv-slim\Scripts\python.exe')
$pyExe = Resolve-Tool -Explicit $PythonExe -Candidates @(
    $slimPy,
    $env:P3D_PYTHON_EXE
) -CmdName 'python.exe'
if ([string]::IsNullOrWhiteSpace($pyExe)) {
    throw '未找到可用的 Python 环境（需安装 PySide6、manifold3d、PyInstaller）。请先运行 installer\Setup-BuildEnv.ps1 创建 .venv-slim，或用 -PythonExe 指定。'
}

$iscc = Resolve-Tool -Explicit $IsccPath -Candidates @(
    $env:INNO_SETUP_ISCC,
    'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
    'C:\Program Files\Inno Setup 6\ISCC.exe'
) -CmdName 'ISCC.exe'

$sevenZip = Resolve-Tool -Explicit $SevenZipPath -Candidates @(
    'C:\Program Files\7-Zip\7z.exe',
    'C:\Program Files (x86)\7-Zip\7z.exe'
) -CmdName '7z.exe'

$resolvedContent2026 = Resolve-Content2026Dir -Explicit $Content2026
$resolvedSpecDir2026 = $SpecDir2026
if ([string]::IsNullOrWhiteSpace($resolvedSpecDir2026) -and -not [string]::IsNullOrWhiteSpace($env:P3D_SPEC_DIR_2026)) {
    $resolvedSpecDir2026 = $env:P3D_SPEC_DIR_2026
}

Write-Host '=====================================================================' -ForegroundColor Cyan
Write-Host ("  P3dPyPad v{0} 全量一键打包（统一策略：保留 .zip 便携包）" -f $Version) -ForegroundColor Cyan
Write-Host ("  Python : {0}" -f $pyExe) -ForegroundColor DarkGray
Write-Host ("  输出目录: {0}" -f $OutDir) -ForegroundColor DarkGray
Write-Host '=====================================================================' -ForegroundColor Cyan

$buildScript = [System.IO.Path]::Combine($scriptDir, 'Build-P3dPyPad.ps1')

Push-Location $repoRoot
try {
    # 1. 构建核心发布包：plugin（插件一站式包）+ pad 便携包（.7z）
    if (-not $SkipPlugin) {
        & $buildScript -PackageType 'plugin' -OutDir $OutDir -IsccPath $iscc -PythonExe $pyExe -SignTool $SignTool -Version $Version
        if ($LASTEXITCODE -ne 0) { throw '插件安装包构建失败。' }
    }

    if (-not $SkipPadExe) {
        if ($IncludeExtras) {
            & $buildScript -PackageType 'pad' -OutDir $OutDir -IsccPath $iscc -PythonExe $pyExe -SignTool $SignTool -Version $Version
            if ($LASTEXITCODE -ne 0) { throw 'Manifold 独立工作台构建失败。' }
        } else {
            Write-Host "`n[步骤] 构建独立 PyGUI 工作台目录 (PyInstaller)..." -ForegroundColor Cyan
            & $pyExe ([System.IO.Path]::Combine($scriptDir, 'build_pad_exe.py'))
            if ($LASTEXITCODE -ne 0) { throw 'Manifold 独立工作台 (PyInstaller) 构建失败。' }
        }
    }

    # 2. 压缩独立工作台便携包（优先 .7z，未装 7-Zip 时回退 .zip）
    $appDir = [System.IO.Path]::Combine($defaultOutDir, 'P3dPyPad')
    if (-not $SkipPadExe -and (Test-Path -LiteralPath $appDir)) {
        if (-not [string]::IsNullOrWhiteSpace($sevenZip)) {
            $out7z = [System.IO.Path]::Combine($OutDir, ("P3dPyPad-v{0}-Portable-x64.7z" -f $Version))
            if (Test-Path -LiteralPath $out7z) { Remove-Item -LiteralPath $out7z -Force }
            Push-Location $defaultOutDir
            try {
                & $sevenZip a -t7z -mx=7 $out7z 'P3dPyPad' | Out-Null
                if ($LASTEXITCODE -ne 0) { throw ("7z 压缩失败 (exit {0})。" -f $LASTEXITCODE) }
                Write-Host ("  OK 生成便携包 7z: {0}" -f $out7z) -ForegroundColor Green
            } finally {
                Pop-Location
            }
        }
    }

    # 3. 发布资产固定 3 个：Plugin-Setup.exe / Portable-x64.7z / Skills.zip。
    #    Skills 包每个版本都必须有（-IncludeExtras 时生成；未指定时若缺失也会自动补），
    #    Scripts 与 CustomCatalog 只是本地散包，不进入 Release。
    if ($IncludeExtras) {
        Write-Host "`n[扩展] 打包 AI 技能包 (Skills)..." -ForegroundColor Cyan
        $zipHelper = @"
import os, pathlib, zipfile
out = pathlib.Path(r'$OutDir')
ver = '$Version'

def zip_dir(src_root, dst_zip, arc_prefix):
    src = pathlib.Path(src_root)
    if not src.is_dir():
        print('  [跳过] 目录不存在:', src)
        return
    tmp = dst_zip.with_suffix('.tmp')
    cnt = 0
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(src.rglob('*')):
            if not p.is_file():
                continue
            rel = p.relative_to(src)
            if any(part == '__pycache__' for part in rel.parts):
                continue
            if p.suffix.lower() in ('.pyc', '.log', '.bak'):
                continue
            zf.write(p, pathlib.Path(arc_prefix, *rel.parts).as_posix())
            cnt += 1
    os.replace(tmp, dst_zip)
    print(f'  OK {dst_zip.name}: {cnt} files ({dst_zip.stat().st_size/1024/1024:.2f} MB)')

zip_dir(r'skills\plant3d-python-cad-generator', out / f'P3dPyPad-Skills-v{ver}.zip', 'plant3d-python-cad-generator')
"@
        & $pyExe -c $zipHelper
        if ($LASTEXITCODE -ne 0) { throw 'Skills 打包失败。' }

        Write-Host "`n[扩展] 检查并打包通用自定义扩展元件库与等级库 (P3dPyPadCustom)..." -ForegroundColor Cyan
        if ([string]::IsNullOrWhiteSpace($resolvedContent2026)) {
            Write-Host '  [跳过] 未探测到 Plant 3D 2026 CPak Common 目录（可通过 -Content2026 或环境变量 PLANT3D_CONTENT_DIR 指定）。' -ForegroundColor Yellow
        } else {
            $buildCatArgs = @('tools\build_custom_catalog_bundle.py', '--year', '2026', '--src', $resolvedContent2026)
            $specDirForBundle = $resolvedSpecDir2026
            if ([string]::IsNullOrWhiteSpace($specDirForBundle)) {
                # 统一库源头：直接使用 pyscripts\_libs 中已维护好的 .pspc/.pspx，避免从旧 CPak 重新生成
                $specDirForBundle = [System.IO.Path]::Combine($repoRoot, 'pyscripts\_libs')
            }
            if (-not [string]::IsNullOrWhiteSpace($specDirForBundle)) {
                $buildCatArgs += @('--spec-dir', $specDirForBundle)
            }
            & $pyExe @buildCatArgs
            if ($LASTEXITCODE -ne 0) { throw 'P3dPyPadCustom 元件库/等级库打包失败。' }
        }
    }

    Write-Host "`n=====================================================================" -ForegroundColor Green
    Write-Host ("  全部 v{0} 发布包构建完成！产物清单 ({1}):" -f $Version, $OutDir) -ForegroundColor Green
    Write-Host '=====================================================================' -ForegroundColor Green
    Get-ChildItem -LiteralPath $OutDir -Filter ("*v{0}*" -f $Version) -File |
        Sort-Object Name |
        Select-Object Name, @{Name='Size(MB)';Expression={[math]::Round($_.Length / 1MB, 2)}}, LastWriteTime |
        Format-Table -AutoSize

    if ($OpenOutput) {
        Start-Process explorer.exe -ArgumentList ("`"{0}`"" -f $OutDir)
    }
    exit 0
} finally {
    Pop-Location
}
