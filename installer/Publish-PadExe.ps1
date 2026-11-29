#Requires -Version 7.0
[CmdletBinding()]
param(
    [string]$PythonExe,
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot = Split-Path -Parent $scriptDir
$builder = Join-Path $scriptDir 'build_pad_exe.py'
$outputDir = Join-Path $scriptDir 'output'

function Resolve-Python {
    param([string]$ExplicitPath)
    # 优先使用专用的瘦身构建环境（pip 版 numpy 走 OpenBLAS，不拖 conda 的整套 MKL）。
    $slimVenv = Join-Path $scriptDir '.venv-slim\Scripts\python.exe'
    $candidates = @($ExplicitPath, $env:P3D_PYTHON_EXE, $(if (Test-Path -LiteralPath $slimVenv) { $slimVenv })) |
        Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }
    $command = Get-Command 'python.exe' -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }
    throw '未找到专用构建环境。请先运行 installer\Setup-BuildEnv.ps1，或用 -PythonExe 指定安装了 PySide6、numpy、Pillow 的 python.exe。'
}

$python = Resolve-Python -ExplicitPath $PythonExe
$previousIoEncoding = $env:PYTHONIOENCODING
$previousUtf8Mode = $env:PYTHONUTF8
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
Push-Location $repoRoot
try {
    Write-Host "[1/1] 使用 Python 打包独立 EXE: $python"
    & $python $builder
    if ($LASTEXITCODE -ne 0) {
        throw "打包失败 (exit $LASTEXITCODE)。"
    }

    $zip = Get-ChildItem -LiteralPath $outputDir -Filter 'P3dPyPad-*-Portable-*.zip' -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    $appDir = Join-Path $outputDir 'P3dPyPad'
    if (-not $zip -and -not (Test-Path -LiteralPath $appDir)) {
        throw "打包完成但未在 $outputDir 找到 P3dPyPad 产物。"
    }

    Write-Host ''
    if (Test-Path -LiteralPath $appDir) {
        Write-Host "[完成] 绿色目录: $appDir"
    }
    if ($zip) {
        $sizeMb = [math]::Round($zip.Length / 1MB, 2)
        Write-Host "[完成] 便携 ZIP: $($zip.FullName) ($sizeMb MB)"
    }

    if ($OpenOutput) {
        $target = if ($zip) { $zip.FullName } else { $appDir }
        if ($zip) {
            Start-Process explorer.exe -ArgumentList "/select,`"$target`""
        }
        else {
            Start-Process explorer.exe -ArgumentList "`"$target`""
        }
    }
}
finally {
    Pop-Location
    $env:PYTHONIOENCODING = $previousIoEncoding
    $env:PYTHONUTF8 = $previousUtf8Mode
}
