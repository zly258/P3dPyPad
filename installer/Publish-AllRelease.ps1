#Requires -Version 7.0
<#
.SYNOPSIS
    P3dPyPad 全量一键打包脚本（插件安装包 + OCC 独立工作台 ZIP/7z + 脚本包 + Skills 包 + 化工元件库与等级库 2026/2019）。
.EXAMPLE
    pwsh -File installer\Publish-AllRelease.ps1
    pwsh -File installer\Publish-AllRelease.ps1 -Version 1.4.0 -SkipPadExe
#>
[CmdletBinding()]
param(
    [string]$Version = '1.4.0',
    [string]$PythonExe = '',
    [string]$IsccPath = '',
    [string]$SevenZipPath = '',
    [string]$Content2026 = 'C:\AutoCAD Plant 3D 2026 Content\CPak Common',
    [string]$SpecDir2026 = 'D:\zTEMP\Project 1\等级库工作表',
    [switch]$SkipPlugin,
    [switch]$SkipPadExe,
    [switch]$OpenOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptDir = $PSScriptRoot
$repoRoot  = Split-Path -Parent $scriptDir
$outputDir = Join-Path $scriptDir 'output'
New-Item -ItemType Directory -Path $outputDir -Force | Out-Null

function Resolve-Tool {
    param([string]$Explicit, [string[]]$Candidates, [string]$CmdName)
    foreach ($c in (@($Explicit) + $Candidates)) {
        if (-not [string]::IsNullOrWhiteSpace($c) -and (Test-Path -LiteralPath $c)) {
            return (Resolve-Path -LiteralPath $c).Path
        }
    }
    if ($CmdName) {
        $cmd = Get-Command $CmdName -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return ''
}

$pyExe = Resolve-Tool -Explicit $PythonExe -Candidates @(
    $env:P3D_PYTHON_EXE,
    'D:\tools\miniconda3\envs\occ\python.exe'
) -CmdName 'python.exe'
if (-not $pyExe) { throw '未找到可用的 Python 环境（需安装 PySide6、pythonocc-core、PyInstaller）。' }

$iscc = Resolve-Tool -Explicit $IsccPath -Candidates @(
    $env:INNO_SETUP_ISCC,
    'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
    'C:\Program Files\Inno Setup 6\ISCC.exe'
) -CmdName 'ISCC.exe'

$sevenZip = Resolve-Tool -Explicit $SevenZipPath -Candidates @(
    'C:\Program Files\7-Zip\7z.exe',
    'C:\Program Files (x86)\7-Zip\7z.exe'
) -CmdName '7z.exe'

Write-Host '=====================================================================' -ForegroundColor Cyan
Write-Host "  P3dPyPad v$Version 全量一键打包" -ForegroundColor Cyan
Write-Host "  Python: $pyExe" -ForegroundColor DarkGray
Write-Host '=====================================================================' -ForegroundColor Cyan

Push-Location $repoRoot
try {
    # 1. 插件独立安装包 (C# Release 2019-2024 + 2025-2026 + Inno Setup)
    if (-not $SkipPlugin) {
        Write-Host "`n[1/4] 打包 AutoCAD Plant 3D 插件安装程序..." -ForegroundColor Cyan
        if (-not $iscc) { throw '未找到 Inno Setup 6 (ISCC.exe)。' }
        & (Join-Path $scriptDir 'Publish-PluginExe.ps1') -IsccPath $iscc
    } else {
        Write-Host "`n[1/4] 跳过插件安装程序 (-SkipPlugin)" -ForegroundColor Yellow
    }

    # 2. OCC 独立桌面工作台 (Portable EXE + ZIP + 7z)
    if (-not $SkipPadExe) {
        Write-Host "`n[2/4] 打包 OCC 独立桌面工作台 (Portable EXE / ZIP / 7z)..." -ForegroundColor Cyan
        & (Join-Path $scriptDir 'Publish-PadExe.ps1') -PythonExe $pyExe
    } else {
        Write-Host "`n[2/4] 跳过 OCC 桌面工作台重新编译 (-SkipPadExe)" -ForegroundColor Yellow
    }

    $appDir = Join-Path $outputDir 'P3dPyPad'
    if ($sevenZip -and (Test-Path -LiteralPath $appDir)) {
        $out7z = Join-Path $outputDir "P3dPyPad-v$Version-Portable-x64.7z"
        if (Test-Path -LiteralPath $out7z) { Remove-Item -LiteralPath $out7z -Force }
        Push-Location $outputDir
        try {
            & $sevenZip a -t7z -mx=7 "P3dPyPad-v$Version-Portable-x64.7z" 'P3dPyPad' | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "7z 压缩失败 (exit $LASTEXITCODE)。" }
        } finally {
            Pop-Location
        }
        Write-Host "  OK 7z: $out7z" -ForegroundColor Green
    }

    # 3. 打包 Scripts 与 Skills ZIP
    Write-Host "`n[3/4] 打包自定义构件脚本包 (Scripts) 与 AI 技能包 (Skills)..." -ForegroundColor Cyan
    & $pyExe -c @"
import os, pathlib, zipfile
out = pathlib.Path(r'$outputDir')
ver = '$Version'

def zip_dir(src_root, dst_zip, arc_prefix):
    src = pathlib.Path(src_root)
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

zip_dir('pyscripts', out / f'P3dPyPad-Scripts-v{ver}.zip', 'pyscripts')
zip_dir(r'skills\plant3d-python-cad-generator', out / f'P3dPyPad-Skills-v{ver}.zip', 'plant3d-python-cad-generator')
"@
    if ($LASTEXITCODE -ne 0) { throw 'Scripts/Skills 打包失败。' }

    # 4. 打包化工元件库与等级库 (Plant 3D 2024/2025/2026)
    Write-Host "`n[4/4] 打包化工元件库与等级库 (ChemicalPlant170 Plant 3D 2026)..." -ForegroundColor Cyan
    & $pyExe -c @"
import os, pathlib, shutil, sqlite3, tempfile, uuid, zipfile

out = pathlib.Path(r'$outputDir')
ver = '$Version'
cpak = pathlib.Path(r'$Content2026')
spec_dir = pathlib.Path(r'$SpecDir2026')
dst_zip = out / f'ChemicalPlant170-Plant3D2026-v{ver}.zip'
root_prefix = f'ChemicalPlant170-Plant3D2026-v{ver}'

if not cpak.is_dir():
    print('  [跳过] 未找到 2026 CPak Common:', cpak)
    raise SystemExit(0)

# 为 2026 包同步生成独立的支吊架等级库 ChemicalPlant170支吊架.pspc/.pspx (ContentType='Supports')
SPEC_TYPE = 'Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification'

def make_pspx_bytes(pspc_name):
    import io
    buf = io.BytesIO()
    RELS = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Type="Plant/Specification/BranchTable" Target="/content/branchtable.xml" Id="PlantBranchTable" />'
        '<Relationship Type="Plant/Specification/PartPriorities" Target="/content/PartUsePriorities.xml" Id="PlantPartPriorities" />'
        '<Relationship Type="Plant/Specification/SpecNotes" Target="/content/SpecNotes.xml" Id="PlantSpecNotes" />'
        '<Relationship Type="Plant/Specification/SpecSheetSettings" Target="/content/SpecSheetSettings.xml" Id="PlantSpecSheetSettings" />'
        f'<Relationship Type="Plant/Specification/Data" Target="{pspc_name}" TargetMode="External" Id="PlantSpecContent" />'
        '</Relationships>'
    )
    CT = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="text/xml" />'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />'
        '</Types>'
    )
    BT = '<?xml version="1.0" encoding="utf-8"?>\n<SpecificationBranchTable xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n  <BranchSymbols />\n  <Branches />\n</SpecificationBranchTable>'
    PUP = '<?xml version="1.0" encoding="utf-8"?>\n<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n  <PartUsePriorites />\n</SpecificationPartUsePriorities>'
    SN = '<?xml version="1.0" encoding="utf-8"?>\n<SpecificaitonNotes xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" />'
    SSS = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<SpecSheetSettings xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
        '  <RangeDelimiter>to</RangeDelimiter><DisplayHeaders>false</DisplayHeaders>'
        '  <SpecSheetGrouping>0</SpecSheetGrouping><SpecSheetUnits>Undefined</SpecSheetUnits>'
        '  <ClassOrder /><AliasNames /><HiddenNames />'
        '</SpecSheetSettings>'
    )
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('_rels/.rels', RELS)
        z.writestr('[Content_Types].xml', CT)
        z.writestr('content/branchtable.xml', BT)
        z.writestr('content/PartUsePriorities.xml', PUP)
        z.writestr('content/SpecNotes.xml', SN)
        z.writestr('content/SpecSheetSettings.xml', SSS)
    return buf.getvalue()

readme_md = f'''# ChemicalPlant170 化工元件库与等级库（Plant 3D 2024 / 2025 / 2026）

## 包含内容
- `CPak Common/ChemicalPlant170.pcat`：化工管道/管件/法兰/阀门/仪表元件库（含公制 BoltSet 螺栓与 Gasket 垫片，四通 BranchAngle1=90° 已修复）
- `CPak Common/SUPPORTS Catalog metric.acat`：公制支吊架元件库
- `CPak Common/ChemicalPlant170/`：元件库高清预览图（640/200/64/32）
- `CPak Common/CustomScripts/`：自定义参数化构件 Python 脚本与注册元数据（已修复 `PLUG_HEX_TH` / `BUSHING_HEX_TH` / `UNION_SW_GBT14383` 兼容问题）
- `Spec Sheets (等级库工作表)/ChemicalPlant170.pspc/.pspx`：化工管道等级库（含公制直管、管件、法兰、阀门、仪表及对应 PN16/PN40/CL150/CL300/CL600 螺栓与垫片，法兰可直接配对连接）
- `Spec Sheets (等级库工作表)/ChemicalPlant170支吊架.pspc/.pspx`：独立支吊架等级库（`ContentType=Supports`，在支吊架等级库中打开并插入模型）

## 安装与使用步骤
1. 将 `CPak Common` 内所有文件复制到本机 `C:\\AutoCAD Plant 3D <版本> Content\\CPak Common\\`（合并覆盖）。
2. 将 `Spec Sheets (等级库工作表)` 内的 `.pspc` 与 `.pspx` 复制到当前项目的 `Spec Sheets`（或 `等级库工作表`）目录。
3. 打开 AutoCAD Plant 3D，在命令行执行 `PLANTREGISTERCUSTOMSCRIPTS` 并重启 Plant 3D。
4. 管道/法兰/阀门/四通/丝堵请在 **ChemicalPlant170** 管道等级库中选用；支吊架请在 **ChemicalPlant170支吊架**（或 `PipeSupportsSpec`）支吊架等级库中选用插入。
'''

tmp_zip = dst_zip.with_suffix('.tmp')
cnt = 0
with tempfile.TemporaryDirectory() as td:
    sup_pspc = pathlib.Path(td) / 'ChemicalPlant170支吊架.pspc'
    sup_acat = cpak / 'SUPPORTS Catalog metric.acat'
    if sup_acat.is_file():
        shutil.copy2(sup_acat, sup_pspc)
        con = sqlite3.connect(sup_pspc)
        con.execute(
            'UPDATE RepositoryDescriptor SET Name=?, RepositoryID=?, Type=?, ContentType=? WHERE rowid=1',
            ('ChemicalPlant170支吊架', '{' + str(uuid.uuid4()).upper() + '}', SPEC_TYPE, 'Supports'),
        )
        con.commit()
        con.close()

    with zipfile.ZipFile(tmp_zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr(f'{root_prefix}/使用说明(AutoCAD Plant 3D 2024-2026).md', readme_md.encode('utf-8'))
        cnt += 1
        for fname in ['ChemicalPlant170.pcat', 'SUPPORTS Catalog metric.acat']:
            fp = cpak / fname
            if fp.is_file():
                zf.write(fp, f'{root_prefix}/CPak Common/{fname}')
                cnt += 1
        for sub in ['ChemicalPlant170', 'CustomScripts']:
            sd = cpak / sub
            if sd.is_dir():
                for p in sorted(sd.rglob('*')):
                    if not p.is_file():
                        continue
                    rel = p.relative_to(sd)
                    if any(part == '__pycache__' for part in rel.parts):
                        continue
                    if p.suffix.lower() in ('.pyc', '.log', '.bak'):
                        continue
                    zf.write(p, f'{root_prefix}/CPak Common/{sub}/{rel.as_posix()}')
                    cnt += 1
        for fname in ['ChemicalPlant170.pspc', 'ChemicalPlant170.pspx']:
            fp = spec_dir / fname
            if fp.is_file():
                zf.write(fp, f'{root_prefix}/Spec Sheets (等级库工作表)/{fname}')
                cnt += 1
        if sup_pspc.is_file():
            zf.write(sup_pspc, f'{root_prefix}/Spec Sheets (等级库工作表)/ChemicalPlant170支吊架.pspc')
            zf.writestr(
                f'{root_prefix}/Spec Sheets (等级库工作表)/ChemicalPlant170支吊架.pspx',
                make_pspx_bytes('ChemicalPlant170支吊架.pspc'),
            )
            cnt += 2
os.replace(tmp_zip, dst_zip)
print(f'  OK {dst_zip.name}: {cnt} files ({dst_zip.stat().st_size/1024/1024:.2f} MB)')
"@
    if ($LASTEXITCODE -ne 0) { throw 'ChemicalPlant170 2026 打包失败。' }

    # 发布资产固定 5 个（不得多、不得少）：
    #   P3dPyPad-Plugin-Setup-v<ver>.exe
    #   P3dPyPad-v<ver>-Portable-x64.7z
    #   P3dPyPad-Scripts-v<ver>.zip
    #   P3dPyPad-Skills-v<ver>.zip
    #   ChemicalPlant170-Plant3D2026-v<ver>.zip
    $expected = @(
        "P3dPyPad-Plugin-Setup-v$Version.exe",
        "P3dPyPad-v$Version-Portable-x64.7z",
        "P3dPyPad-Scripts-v$Version.zip",
        "P3dPyPad-Skills-v$Version.zip",
        "ChemicalPlant170-Plant3D2026-v$Version.zip"
    )
    $actual = @(Get-ChildItem -LiteralPath $outputDir -Filter "*v$Version*" -File | Select-Object -ExpandProperty Name)
    $missing = @($expected | Where-Object { $actual -notcontains $_ })
    $extra = @($actual | Where-Object { $expected -notcontains $_ })
    if ($missing.Count -gt 0) { throw "缺少发布产物: $($missing -join ', ')" }
    if ($extra.Count -gt 0) {
        Write-Host "[警告] 检测到多余产物（发布资产固定 5 个，已删除）: $($extra -join ', ')" -ForegroundColor Yellow
        foreach ($name in $extra) { Remove-Item -LiteralPath (Join-Path $outputDir $name) -Force }
    }

    Write-Host "`n=====================================================================" -ForegroundColor Green
    Write-Host "  全部 v$Version 发布包构建完成！产物清单（固定 5 个）($outputDir):" -ForegroundColor Green
    Write-Host '=====================================================================' -ForegroundColor Green
    Get-ChildItem -LiteralPath $outputDir -Filter "*v$Version*" -File |
        Sort-Object Name |
        Select-Object Name, @{Name='Size(MB)';Expression={[math]::Round($_.Length / 1MB, 2)}}, LastWriteTime |
        Format-Table -AutoSize

    if ($OpenOutput) {
        Start-Process explorer.exe -ArgumentList "`"$outputDir`""
    }
}
finally {
    Pop-Location
}
