#Requires -Version 7.0
[CmdletBinding()]
param(
    [switch]$Force,
    [string]$OccSource = $env:CONDA_PREFIX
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

Write-Host '[1/3] 创建独立 CPython 构建环境（不继承 conda 的 MKL/UCRT）...' -ForegroundColor Cyan
& $uv venv --clear --python 3.12 --python-preference only-managed $venvDir
if ($LASTEXITCODE -ne 0) {
    throw "创建虚拟环境失败 (exit $LASTEXITCODE)。"
}

Write-Host '[2/3] 安装构建依赖...' -ForegroundColor Cyan
& $uv pip install --python $venvPython -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "安装依赖失败 (exit $LASTEXITCODE)。"
}

Write-Host '[3/3] 引入 pythonocc-core 几何内核...' -ForegroundColor Cyan
$sitePackages = Join-Path $venvDir 'Lib\site-packages'
$occDst = Join-Path $sitePackages 'OCC'
if (-not $OccSource) {
    throw '未找到 pythonocc-core 来源环境。请先激活装了 pythonocc-core 的 conda 环境，或用 -OccSource 指定。'
}
$occSrc = Join-Path $OccSource 'Lib\site-packages\OCC'
if (-not (Test-Path -LiteralPath $occSrc)) {
    throw "来源环境没有 OCC 包: $occSrc"
}
if (Test-Path -LiteralPath $occDst) {
    Remove-Item -LiteralPath $occDst -Recurse -Force
}
Copy-Item -Recurse -LiteralPath $occSrc -Destination $occDst
$occCore = Join-Path $occDst 'Core'
$condaBin = Join-Path $OccSource 'Library\bin'
Get-ChildItem -LiteralPath $condaBin -File | Where-Object {
    $_.Name -match '^(TK[^\\]+|tbb[^\\]*|freetype[^\\]*|freeimage[^\\]*|zlib[^\\]*|libpng[^\\]*|libjpeg[^\\]*|libtiff[^\\]*|libwebp[^\\]*)\.dll$'
} | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $occCore -Force
}
& $venvPython -c "from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox; print('OCC ok', BRepPrimAPI_MakeBox(1.0,1.0,1.0).Shape().IsNull())"
if ($LASTEXITCODE -ne 0) {
    throw 'pythonocc-core 引入后自检失败。'
}

Write-Host "[完成] 构建环境: $venvDir" -ForegroundColor Green
