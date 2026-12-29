#Requires -Version 5.1
<#
.SYNOPSIS
    构建 Autodesk App Store 提交包：P3dPyPad.bundle（ZIP）。

.DESCRIPTION
    生成符合 Autodesk App Store AutoCAD 插件规范的 ApplicationPlugins Bundle：
        P3dPyPad.bundle/
            PackageContents.xml
            app_icon.ico
            Contents/
                Resources/               共享资源（手册、二维码、图标）
                2019-2024/               AutoCAD 2019-2024 (.NET Framework 4.7.2)
                2025-2027/               AutoCAD 2025-2027+ (.NET 8.0)
                pyscripts/               默认构件脚本库（不含 _libs 二进制）
                catalog/                 元件库 .pcat（可选，来自发布暂存）
                specs/                   等级库 .pspc/.pspx（可选，来自发布暂存）

    商店版使用 -p:AppStoreBuild=true 编译：
      · 不执行启动时 GitHub 更新检查；
      · 关于窗口隐藏赞助、外部下载与手动更新入口；
      · 输出到 build\appstore\，不覆盖日常分发的 build\bin\Release。

.PARAMETER Version
    版本号，默认 1.9.1（须与 PackageContents.xml 一致）。

.PARAMETER OutDir
    输出目录，默认 dist\appstore。

.PARAMETER SkipBuild
    跳过 dotnet 编译，复用 build\appstore\bin\Release 已有产物。

.PARAMETER SkipPyscripts
    不内置 pyscripts 默认脚本库（可显著减小体积）。

.PARAMETER SkipCatalogs
    不内置 installer\output\catalog 与 specs。

.PARAMETER CertThumbprint
    可选，代码签名证书指纹；提供时对 P3dPyPad.dll 执行 Authenticode 签名。
    注意：Autodesk App Store 的 MSI 由 Autodesk 签名，DLL 签名属可选项。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Build-AppStoreBundle.ps1
#>
[CmdletBinding()]
param(
    [string]$Version = '1.9.2',
    [string]$OutDir = '',
    [switch]$SkipBuild,
    [switch]$SkipPyscripts,
    [switch]$SkipCatalogs,
    [string]$CertThumbprint = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot = Split-Path -Parent $scriptDir
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = [System.IO.Path]::Combine($repoRoot, 'dist', 'appstore')
}
if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path

$workRoot = [System.IO.Path]::Combine($repoRoot, 'build', 'appstore')
$binRoot = [System.IO.Path]::Combine($workRoot, 'bin')
$objRoot = [System.IO.Path]::Combine($workRoot, 'obj')
$stageParent = [System.IO.Path]::Combine($workRoot, 'staging')
$bundleName = 'P3dPyPad.bundle'
$bundleDir = [System.IO.Path]::Combine($stageParent, $bundleName)
$zipPath = [System.IO.Path]::Combine($OutDir, "P3dPyPad-AppStore-v$Version.zip")

function Ensure-Dir {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }
}

function Copy-FilteredTree {
    param(
        [string]$Src,
        [string]$Dst,
        [string[]]$ExcludeNames = @()
    )
    if (-not (Test-Path -LiteralPath $Src)) { return }
    $srcRoot = (Resolve-Path -LiteralPath $Src).Path.TrimEnd('\', '/')
    Ensure-Dir $Dst
    $items = Get-ChildItem -LiteralPath $Src -Recurse -Force
    foreach ($item in $items) {
        $rel = $item.FullName.Substring($srcRoot.Length).TrimStart('\', '/')
        if ([string]::IsNullOrWhiteSpace($rel)) { continue }
        $parts = $rel -split '[\\/]'
        $skip = $false
        foreach ($p in $parts) {
            if ($ExcludeNames -contains $p) { $skip = $true; break }
        }
        if ($skip) { continue }
        $target = [System.IO.Path]::Combine($Dst, $rel)
        if ($item.PSIsContainer) {
            Ensure-Dir $target
        } else {
            $parent = Split-Path -Parent $target
            if (-not [string]::IsNullOrWhiteSpace($parent)) { Ensure-Dir $parent }
            Copy-Item -LiteralPath $item.FullName -Destination $target -Force
        }
    }
}

function Get-TreeSize {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    $sum = 0
    foreach ($f in Get-ChildItem -LiteralPath $Path -Recurse -File -Force) { $sum += $f.Length }
    return $sum
}

Write-Host "[1/5] 校验 PackageContents.xml ..."
$pkgXmlPath = [System.IO.Path]::Combine($scriptDir, 'PackageContents.xml')
if (-not (Test-Path -LiteralPath $pkgXmlPath)) { throw "缺少 PackageContents.xml: $pkgXmlPath" }
[xml]$pkgXml = Get-Content -LiteralPath $pkgXmlPath -Raw -Encoding UTF8
$xmlVersion = [string]$pkgXml.ApplicationPackage.AppVersion
if ($xmlVersion -ne $Version) {
    throw "版本不一致：脚本 -Version=$Version，PackageContents.xml AppVersion=$xmlVersion。请先同步两处版本号。"
}
$company = $pkgXml.ApplicationPackage.CompanyDetails
foreach ($attr in @('Name', 'Url', 'Email')) {
    $val = ''
    if ($company -ne $null -and $company.PSObject.Properties[$attr]) { $val = [string]$company.$attr }
    if ([string]::IsNullOrWhiteSpace($val)) {
        throw "PackageContents.xml 的 CompanyDetails.$attr 为空，Autodesk App Store 要求填写有效信息。"
    }
}
$iconRel = ''
if ($pkgXml.ApplicationPackage.PSObject.Properties['Icon']) { $iconRel = [string]$pkgXml.ApplicationPackage.Icon }
if ([string]::IsNullOrWhiteSpace($iconRel)) {
    throw "PackageContents.xml 缺少 Icon 属性（Autodesk 建议 ./app_icon.ico）。"
}

Write-Host "[2/5] 编译商店版插件（AppStoreBuild=true，输出到 build\appstore）..."
$relRoot = [System.IO.Path]::Combine($binRoot, 'Release')
if (-not $SkipBuild) {
    Ensure-Dir $binRoot
    Ensure-Dir $objRoot
    $dotnetCmd = Get-Command dotnet.exe -ErrorAction SilentlyContinue
    if (-not $dotnetCmd) { throw "未找到 dotnet.exe，请安装 .NET SDK，或使用 -SkipBuild 复用已有产物。" }
    $sln = [System.IO.Path]::Combine($repoRoot, 'P3dPyPad.sln')
    $binArg = '-p:BaseOutputPath=' + $binRoot + '\'
    $objArg = '-p:BaseIntermediateOutputPath=' + $objRoot + '\'
    & $dotnetCmd.Source build $sln -c Release '-p:SkipBundleDeploy=true' '-p:AppStoreBuild=true' $binArg $objArg
    if ($LASTEXITCODE -ne 0) { throw "dotnet build 失败，退出码 $LASTEXITCODE" }
}
foreach ($tfm in @('2019-2024', '2025-2027')) {
    $dll = [System.IO.Path]::Combine($relRoot, $tfm, 'P3dPyPad.dll')
    if (-not (Test-Path -LiteralPath $dll)) {
        throw "缺少编译产物: $dll（去掉 -SkipBuild 重新编译）"
    }
}

Write-Host "[3/5] 组装 P3dPyPad.bundle ..."
if (Test-Path -LiteralPath $stageParent) {
    $resolvedStage = (Resolve-Path -LiteralPath $stageParent).Path
    $guardPrefix = $workRoot.TrimEnd('\', '/')
    if (-not $resolvedStage.StartsWith($guardPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "拒绝清理非构建暂存目录: $resolvedStage"
    }
    Remove-Item -LiteralPath $resolvedStage -Recurse -Force
}
Ensure-Dir $bundleDir
Ensure-Dir ([System.IO.Path]::Combine($bundleDir, 'Contents'))

Copy-Item -LiteralPath $pkgXmlPath -Destination $bundleDir -Force
Copy-Item -LiteralPath ([System.IO.Path]::Combine($scriptDir, 'app_icon.ico')) -Destination $bundleDir -Force

foreach ($tfm in @('2019-2024', '2025-2027')) {
    $srcTfm = [System.IO.Path]::Combine($relRoot, $tfm)
    $dstTfm = [System.IO.Path]::Combine($bundleDir, 'Contents', $tfm)
    Copy-FilteredTree -Src $srcTfm -Dst $dstTfm -ExcludeNames @('PackageContents.xml', 'pdb', 'alipay_qr.png')
    $resourcesSrc = [System.IO.Path]::Combine($repoRoot, 'src', 'P3dPyPad', 'Resources')
    Copy-FilteredTree -Src $resourcesSrc -Dst ([System.IO.Path]::Combine($dstTfm, 'Resources')) -ExcludeNames @('pdb', 'alipay_qr.png')
}
$resourcesShared = [System.IO.Path]::Combine($repoRoot, 'src', 'P3dPyPad', 'Resources')
Copy-FilteredTree -Src $resourcesShared -Dst ([System.IO.Path]::Combine($bundleDir, 'Contents', 'Resources')) -ExcludeNames @('pdb', 'alipay_qr.png')

if (-not $SkipPyscripts) {
    $pySrc = [System.IO.Path]::Combine($repoRoot, 'pyscripts')
    $pyDst = [System.IO.Path]::Combine($bundleDir, 'Contents', 'pyscripts')
    $exclude = @('_libs', 'system_defaults', 'test_scripts', 'cad_renders', '__pycache__')
    foreach ($sub in @('custom_scripts', 'supports')) {
        Copy-FilteredTree -Src ([System.IO.Path]::Combine($pySrc, $sub)) -Dst ([System.IO.Path]::Combine($pyDst, $sub)) -ExcludeNames $exclude
    }
    foreach ($f in @('index.html')) {
        $fp = [System.IO.Path]::Combine($pySrc, $f)
        if (Test-Path -LiteralPath $fp) {
            Ensure-Dir $pyDst
            Copy-Item -LiteralPath $fp -Destination ([System.IO.Path]::Combine($pyDst, $f)) -Force
        }
    }
} else {
    Write-Host "  -SkipPyscripts：不内置默认脚本库。"
}

if (-not $SkipCatalogs) {
    foreach ($name in @('catalog', 'specs')) {
        $srcCat = [System.IO.Path]::Combine($scriptDir, 'output', $name)
        if (Test-Path -LiteralPath $srcCat) {
            Copy-FilteredTree -Src $srcCat -Dst ([System.IO.Path]::Combine($bundleDir, 'Contents', $name)) -ExcludeNames @()
        } else {
            Write-Warning "未找到 installer\output\$name，跳过内置 $name（一键部署将需用户手动选择库目录）。可先运行 Publish-AllRelease.ps1 生成。"
        }
    }
} else {
    Write-Host "  -SkipCatalogs：不内置元件库与等级库。"
}

if (-not [string]::IsNullOrWhiteSpace($CertThumbprint)) {
    $signtool = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if (-not $signtool) {
        $candidates = @(
            "${env:ProgramFiles(x86)}\Windows Kits\10\bin\x64\signtool.exe",
            "${env:ProgramFiles}\Windows Kits\10\bin\x64\signtool.exe"
        )
        foreach ($c in $candidates) { if (Test-Path -LiteralPath $c) { $signtool = Get-Item -LiteralPath $c; break } }
    }
    if (-not $signtool) { throw "提供了 -CertThumbprint 但未找到 signtool.exe。" }
    $stPath = if ($signtool.PSObject.Properties['Source'] -and $signtool.Source) { $signtool.Source } else { $signtool.FullName }
    foreach ($tfm in @('2019-2024', '2025-2027')) {
        $dll = [System.IO.Path]::Combine($bundleDir, 'Contents', $tfm, 'P3dPyPad.dll')
        & $stPath sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /sha1 $CertThumbprint $dll
        if ($LASTEXITCODE -ne 0) { throw "签名失败: $dll" }
    }
    Write-Host "  已对 P3dPyPad.dll 签名。"
}

Write-Host "[4/5] 生成提交 ZIP ..."
if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
Compress-Archive -Path $bundleDir -DestinationPath $zipPath -CompressionLevel Optimal -Force

$zipSize = (Get-Item -LiteralPath $zipPath).Length
$bundleSize = Get-TreeSize -Path $bundleDir
$limit = 150MB
if ($zipSize -gt $limit) {
    throw ("提交 ZIP 超过 Autodesk App Store 约 150MB 上限：{0:N1} MB。请使用 -SkipCatalogs 或 -SkipPyscripts 精简。" -f ($zipSize / 1MB))
}

Write-Host "[5/5] 写入校验文件 ..."
$hash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash
$shaPath = [System.IO.Path]::Combine($OutDir, "SHA256-AppStore-v$Version.txt")
Set-Content -LiteralPath $shaPath -Value ("{0}  {1}" -f $hash, (Split-Path -Leaf $zipPath)) -Encoding ASCII

$manifest = [ordered]@{
    product       = 'P3dPyPad'
    version       = $Version
    productCode   = [string]$pkgXml.ApplicationPackage.ProductCode
    upgradeCode   = [string]$pkgXml.ApplicationPackage.UpgradeCode
    appVersion    = $xmlVersion
    frameworks    = @('2019-2024', '2025-2027')
    storeBuild    = $true
    includes      = [ordered]@{
        pyscripts = (-not $SkipPyscripts)
        catalogs  = (-not $SkipCatalogs)
    }
    bundleBytes   = $bundleSize
    zip           = (Split-Path -Leaf $zipPath)
    zipBytes      = $zipSize
    zipSha256     = $hash
    builtAtUtc    = [DateTime]::UtcNow.ToString('o')
}
$manifestPath = [System.IO.Path]::Combine($OutDir, "appstore_manifest_v$Version.json")
$manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding UTF8

Write-Host ""
Write-Host ("完成：{0}" -f $zipPath)
Write-Host ("  Bundle 展开大小：{0:N1} MB" -f ($bundleSize / 1MB))
Write-Host ("  ZIP 大小：{0:N1} MB（上限 150 MB）" -f ($zipSize / 1MB))
Write-Host ("  SHA256：{0}" -f $hash)
Write-Host ("  清单：{0}" -f $manifestPath)
