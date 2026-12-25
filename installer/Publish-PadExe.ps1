#Requires -Version 7.0
<#
.SYNOPSIS
    打包 Manifold 独立桌面工作台（统一入口 => Build-P3dPyPad.ps1 -PackageType pad）。

.DESCRIPTION
    保留为单独打包工作台的入口，内部复用 Build-P3dPyPad.ps1 的 PyInstaller 目录构建与
    绿色便携包（P3dPyPad-v<ver>-Portable-x64.7z）压缩逻辑；不再生成 .zip 或 P3dPyPad-Setup.exe。

.PARAMETER PythonExe
    显式指定用于 PyInstaller 打包的 python.exe 路径；未指定时优先使用 installer\.venv-slim。

.PARAMETER IsccPath
    显式指定 Inno Setup 6 的 ISCC.exe 路径。

.PARAMETER Version
    发布版本号，默认从 P3dPyPad.iss 自动读取。

.PARAMETER SignTool
    可选，传给 Inno Setup 的签名命令。

.PARAMETER OpenOutput
    打包完成后在资源管理器中打开输出目录。

.EXAMPLE
    pwsh -File installer/Publish-PadExe.ps1
#>
[CmdletBinding()]
param(
    [string]$PythonExe = '',
    [string]$IsccPath = '',
    [string]$Version = '',
    [string]$SignTool = '',
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$buildScript = Join-Path $PSScriptRoot 'Build-P3dPyPad.ps1'
$buildArgs = @{
    PackageType = 'pad'
    PythonExe   = $PythonExe
    IsccPath    = $IsccPath
    Version     = $Version
    SignTool    = $SignTool
    OpenOutput  = $OpenOutput
}

& $buildScript @buildArgs
exit $LASTEXITCODE
