#Requires -Version 7.0
[CmdletBinding()]
param(
    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$venvDir = Join-Path $scriptDir '.venv-slim'
$requirements = Join-Path $scriptDir 'requirements-build.txt'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'

if ((Test-Path -LiteralPath $venvPython) -and -not $Force) {
    Write-Host "[跳过] 构建环境已存在: $venvDir（用 -Force 重建）" -ForegroundColor Yellow
    exit 0
}

$uvCommand = Get-Command 'uv.exe' -ErrorAction SilentlyContinue
if (-not $uvCommand) {
    throw '未找到 uv。请先安装 uv（https://docs.astral.sh/uv/），或手动创建 installer\.venv-slim 并安装 requirements-build.txt。'
}

$uv = $uvCommand.Source

Write-Host '[1/3] 创建独立 CPython 构建环境（PyPI wheel，不再依赖 conda 的 MKL/UCRT）...' -ForegroundColor Cyan
& $uv venv --clear --python 3.12 --python-preference only-managed $venvDir
if ($LASTEXITCODE -ne 0) {
    throw "创建虚拟环境失败 (exit $LASTEXITCODE)。"
}

Write-Host '[2/3] 安装构建依赖...' -ForegroundColor Cyan
& $uv pip install --python $venvPython -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "安装依赖失败 (exit $LASTEXITCODE)。"
}

Write-Host '[3/3] 校验 Manifold-3D 几何内核...' -ForegroundColor Cyan
& $venvPython -c "import manifold3d; m=manifold3d.Manifold.cube([1.0,1.0,1.0]); print('manifold3d ok, cube volume =', m.volume())"
if ($LASTEXITCODE -ne 0) {
    throw 'manifold3d 自检失败（requirements-build.txt 应已安装 manifold3d）。'
}

Write-Host "[完成] 构建环境: $venvDir" -ForegroundColor Green
