#Requires -Version 7.0
[CmdletBinding()]
param(
    [string]$IsccPath,
    [switch]$SkipBuild,
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot = Split-Path -Parent $scriptDir
$issPath = Join-Path $scriptDir 'P3dPyPad.iss'
$releaseDir = Join-Path $repoRoot 'build\bin\Release'
$outputDir = Join-Path $scriptDir 'output'

function Resolve-Iscc {
    param([string]$ExplicitPath)

    $candidates = @(
        $ExplicitPath,
        $env:INNO_SETUP_ISCC,
        'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
        'C:\Program Files\Inno Setup 6\ISCC.exe'
    ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }

    $command = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    throw '未找到 Inno Setup 6 的 ISCC.exe。请安装 Inno Setup 6，或用 -IsccPath 显式指定。'
}

Push-Location $repoRoot
try {
    if (-not $SkipBuild) {
        Write-Host '[1/2] 编译 C# 插件 (Release, 跳过本机 Bundle 部署)...'
        dotnet build 'P3dPyPad.sln' -c Release -p:SkipBundleDeploy=true
        if ($LASTEXITCODE -ne 0) {
            throw "C# 编译失败 (exit $LASTEXITCODE)。"
        }
    }

    $requiredDlls = @(
        (Join-Path $releaseDir '2019-2024\P3dPyPad.dll'),
        (Join-Path $releaseDir '2025-2027\P3dPyPad.dll')
    )
    foreach ($pluginDll in $requiredDlls) {
        if (-not (Test-Path -LiteralPath $pluginDll)) {
            throw "未找到双版本 Release 产物: $pluginDll。请先构建或去掉 -SkipBuild。"
        }
    }

    $iscc = Resolve-Iscc -ExplicitPath $IsccPath

    # 准备元件库与等级库暂存目录，使其一并打入 Plugin-Setup.exe
    $stageCat = Join-Path $outputDir 'catalog'
    $stageSpec = Join-Path $outputDir 'specs'
    New-Item -ItemType Directory -Path $stageCat -Force | Out-Null
    New-Item -ItemType Directory -Path $stageSpec -Force | Out-Null

    $distBundle = Get-ChildItem -Path (Join-Path $repoRoot 'dist') -Filter 'P3dPyPad-CustomCatalog-*' -Directory -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if ($distBundle) {
        $cpakSrc = Join-Path $distBundle.FullName 'CPak Common'
        if (Test-Path -LiteralPath $cpakSrc) {
            Get-ChildItem -LiteralPath $cpakSrc -File | Where-Object { $_.Extension -in '.pcat', '.acat' } | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageCat $_.Name) -Force
            }
        }
        $specSrc = Join-Path $distBundle.FullName 'Spec Sheets (等级库工作表)'
        if (Test-Path -LiteralPath $specSrc) {
            Get-ChildItem -LiteralPath $specSrc -Filter '*.psp*' -File | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageSpec $_.Name) -Force
            }
        }
        Write-Host "[准备] 已将通用扩展元件库与等级库放入打包暂存区 ($($distBundle.Name))"
    }

    Write-Host "[2/2] 使用 Inno Setup 打包一站式插件安装程序 (含插件+脚本+元件库+等级库): $iscc"
    & $iscc '/DPACKAGE_TYPE=plugin' $issPath
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup 打包失败 (exit $LASTEXITCODE)。"
    }

    $installer = Get-ChildItem -LiteralPath $outputDir -Filter 'P3dPyPad-Plugin-Setup-*.exe' -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if (-not $installer) {
        throw "打包成功但未在 $outputDir 找到 P3dPyPad-Plugin-Setup-*.exe。"
    }

    $sizeMb = [math]::Round($installer.Length / 1MB, 2)
    Write-Host ''
    Write-Host "[完成] 插件安装包: $($installer.FullName) ($sizeMb MB)"

    if ($OpenOutput) {
        Start-Process explorer.exe -ArgumentList "/select,`"$($installer.FullName)`""
    }
}
finally {
    Pop-Location
}
