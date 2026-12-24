#Requires -Version 7.0
<#
.SYNOPSIS
    打包 AutoCAD Plant 3D 插件独立安装包（统一入口 => Build-P3dPyPad.ps1 -PackageType plugin）。

.DESCRIPTION
    保留为单独打包插件安装包的入口，内部复用 Build-P3dPyPad.ps1 的编译、元件库暂存、
    Inno Setup 打包与 SHA256 清单逻辑，避免两份实现漂移。

.PARAMETER IsccPath
    显式指定 Inno Setup 6 的 ISCC.exe 路径。

.PARAMETER Version
    发布版本号，默认从 P3dPyPad.iss 自动读取。

.PARAMETER SignTool
    可选，传给 Inno Setup 的签名命令。

.PARAMETER SkipBuild
    跳过 dotnet build C# 插件编译步骤（复用 build\bin\Release 下已有双框架 DLL）。

.PARAMETER OpenOutput
    打包完成后在资源管理器中打开输出目录。

.EXAMPLE
    pwsh -File installer/Publish-PluginExe.ps1
#>
[CmdletBinding()]
param(
    [string]$IsccPath = '',
    [string]$Version = '',
    [string]$SignTool = '',
    [switch]$SkipBuild,
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$buildScript = Join-Path $PSScriptRoot 'Build-P3dPyPad.ps1'
$buildArgs = @{
    PackageType = 'plugin'
    IsccPath    = $IsccPath
    Version     = $Version
    SignTool    = $SignTool
    SkipBuild   = $SkipBuild
    OpenOutput  = $OpenOutput
}

& $buildScript @buildArgs
exit $LASTEXITCODE
