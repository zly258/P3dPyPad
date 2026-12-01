#!/usr/bin/env python3
"""Build ChemicalPlant170_2019.zip bundle for AutoCAD Plant 3D 2019."""
import re, shutil, sqlite3, uuid, zipfile
from pathlib import Path

SRC  = Path(r"C:\AutoCAD Plant 3D 2019 Content\CPak Common")
REPO = Path(__file__).resolve().parents[1]
VERSION = re.search(
    r'APP_VERSION\s*=\s*"([^"]+)"',
    (REPO / "installer" / "build_pad_exe.py").read_text(encoding="utf-8"),
).group(1)
OUT_DIR  = REPO / "dist" / "ChemicalPlant170_2019"
ZIP_PATH = REPO / "installer" / "output" / ("ChemicalPlant170-Plant3D2019-v%s.zip" % VERSION)

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "dev_reload.log")

SPEC_TYPE = "Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification"


def fresh_guid():
    return "{" + str(uuid.uuid4()).upper() + "}"


def copy_catalogs():
    cpak = OUT_DIR / "CPak Common"
    cpak.mkdir(parents=True, exist_ok=True)
    for name in ["ChemicalPlant170.pcat", "SUPPORTS Catalog metric.acat"]:
        shutil.copy2(SRC / name, cpak / name)
        print(f"  Copied: {name}")


def _update_repo_descriptor(db_path, name, display_name, category, content_type="Standard"):
    con = sqlite3.connect(db_path)
    cols = [d[1] for d in con.execute("PRAGMA table_info(RepositoryDescriptor)").fetchall()]
    updates, params = [], []
    for col, val in [("Type", SPEC_TYPE), ("Id", fresh_guid()),
                     ("Name", name), ("DisplayName", display_name),
                     ("Category", category), ("ContentType", content_type)]:
        if col in cols:
            updates.append(f"{col}=?")
            params.append(val)
    if updates:
        sql = "UPDATE RepositoryDescriptor SET " + ", ".join(updates) + " WHERE rowid=1"
        con.execute(sql, params)
        con.commit()
    row = con.execute("SELECT * FROM RepositoryDescriptor LIMIT 1").fetchone()
    print(f"  RepoDesc: {row}")
    con.close()


def build_pipe_spec():
    cpak = OUT_DIR / "CPak Common"
    dst = cpak / "ChemicalPlant170.pspc"
    shutil.copy2(SRC / "ChemicalPlant170.pcat", dst)
    _update_repo_descriptor(dst, "ChemicalPlant170",
                            "ChemicalPlant170 Pipe Spec", "Chemical Plant 170",
                            content_type="Standard")
    _build_pspx(cpak, "ChemicalPlant170")
    print("  Done: ChemicalPlant170.pspc/.pspx")


def build_support_spec():
    cpak = OUT_DIR / "CPak Common"
    dst  = cpak / "ChemicalPlant170\u652f\u540a\u67b6.pspc"
    shutil.copy2(SRC / "SUPPORTS Catalog metric.acat", dst)
    _update_repo_descriptor(
        dst,
        "ChemicalPlant170\u652f\u540a\u67b6",
        "ChemicalPlant170 Support Spec",
        "Chemical Plant 170",
        content_type="Supports",
    )
    _build_pspx(cpak, "ChemicalPlant170\u652f\u540a\u67b6")
    print("  Done: ChemicalPlant170\u652f\u540a\u67b6.pspc/.pspx")


def _build_pspx(cpak, base_name):
    pspx_path = cpak / (base_name + ".pspx")
    pspc_name = base_name + ".pspc"
    RELS = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Type="Plant/Specification/BranchTable" Target="/content/branchtable.xml" Id="PlantBranchTable" />'
        '<Relationship Type="Plant/Specification/PartPriorities" Target="/content/PartUsePriorities.xml" Id="PlantPartPriorities" />'
        '<Relationship Type="Plant/Specification/SpecNotes" Target="/content/SpecNotes.xml" Id="PlantSpecNotes" />'
        '<Relationship Type="Plant/Specification/SpecSheetSettings" Target="/content/SpecSheetSettings.xml" Id="PlantSpecSheetSettings" />'
        f'<Relationship Type="Plant/Specification/Data" Target="{pspc_name}" TargetMode="External" Id="PlantSpecContent" />'
        "</Relationships>"
    )
    CT = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="text/xml" />'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />'
        "</Types>"
    )
    BT = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<SpecificationBranchTable xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
        "  <BranchSymbols />\n  <Branches />\n</SpecificationBranchTable>"
    )
    PUP = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
        "  <PartUsePriorites />\n</SpecificationPartUsePriorities>"
    )
    SN = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<SpecificaitonNotes xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" />'
    )
    SSS = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<SpecSheetSettings xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
        "  <RangeDelimiter>to</RangeDelimiter>\n"
        "  <DisplayHeaders>false</DisplayHeaders>\n"
        "  <SpecSheetGrouping>0</SpecSheetGrouping>\n"
        "  <SpecSheetUnits>Undefined</SpecSheetUnits>\n"
        "  <ClassOrder />\n  <AliasNames />\n  <HiddenNames />\n"
        "  <BranchTableEditorSettings>\n"
        "    <IsDisplayCellShaded>false</IsDisplayCellShaded>\n"
        "    <HorizontalAxisTitle>Header</HorizontalAxisTitle>\n"
        "    <VerticalAxisTitle>Branch</VerticalAxisTitle>\n"
        "    <LegendNotes />\n"
        "    <DisplayLegendNotesType>eAboveLegend</DisplayLegendNotesType>\n"
        "    <DisplayBranchCellsStyle>eAll</DisplayBranchCellsStyle>\n"
        "  </BranchTableEditorSettings>\n"
        "  <WallThicknessMatchProperties />\n"
        "  <LongDescPartSizeStyle />\n"
        "  <LongDescPartFamilyStyle />\n"
        "</SpecSheetSettings>"
    )
    with zipfile.ZipFile(pspx_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("_rels/.rels", RELS)
        zf.writestr("[Content_Types].xml", CT)
        zf.writestr("content/branchtable.xml", BT)
        zf.writestr("content/PartUsePriorities.xml", PUP)
        zf.writestr("content/SpecNotes.xml", SN)
        zf.writestr("content/SpecSheetSettings.xml", SSS)


def copy_custom_scripts():
    src_cs = SRC / "CustomScripts"
    dst_cs = OUT_DIR / "CPak Common" / "CustomScripts"
    shutil.copytree(src_cs, dst_cs, ignore=IGNORE)
    count = sum(1 for f in dst_cs.rglob("*") if f.is_file())
    print(f"  Copied CustomScripts: {count} files")


def write_install_script():
    ps1 = OUT_DIR / "install_2019.ps1"
    lines = [
        "#Requires -Version 5.1",
        "<#",
        ".SYNOPSIS",
        "    Install ChemicalPlant170 for AutoCAD Plant 3D 2019.",
        ".PARAMETER ContentDir",
        "    Target CPak Common directory.",
        "#>",
        "param([string]$ContentDir = 'C:\\AutoCAD Plant 3D 2019 Content\\CPak Common')",
        "$ErrorActionPreference = \"Stop\"",
        "$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path",
        "$SrcDir = Join-Path $ScriptDir \"CPak Common\"",
        "if (-not (Test-Path $ContentDir)) { Write-Error \"\u627e\u4e0d\u5230\u76ee\u6807\u76ee\u5f55: $ContentDir\"; exit 1 }",
        "Write-Host \"\u6b63\u5728\u5b89\u88c5\u5230: $ContentDir\" -ForegroundColor Cyan",
        "foreach ($f in @(\"ChemicalPlant170.pcat\", \"SUPPORTS Catalog metric.acat\")) {",
        "    $s = Join-Path $SrcDir $f; $d = Join-Path $ContentDir $f",
        "    if (Test-Path $s) { Copy-Item -LiteralPath $s -Destination $d -Force",
        "        Write-Host \"  OK \u5143\u4ef6\u5e93: $f\" -ForegroundColor Green } }",
        "foreach ($f in @(\"ChemicalPlant170.pspc\",\"ChemicalPlant170.pspx\",",
        "    \"ChemicalPlant170\u652f\u540a\u67b6.pspc\",\"ChemicalPlant170\u652f\u540a\u67b6.pspx\")) {",
        "    $s = Join-Path $SrcDir $f; $d = Join-Path $ContentDir $f",
        "    if (Test-Path $s) { Copy-Item -LiteralPath $s -Destination $d -Force",
        "        Write-Host \"  OK \u7b49\u7ea7\u5e93: $f\" -ForegroundColor Green } }",
        "$srcCS = Join-Path $SrcDir \"CustomScripts\"",
        "$dstCS = Join-Path $ContentDir \"CustomScripts\"",
        "if (Test-Path $srcCS) {",
        "    if (-not (Test-Path $dstCS)) { New-Item -ItemType Directory -Path $dstCS | Out-Null }",
        "    Copy-Item -LiteralPath \"$srcCS\\*\" -Destination $dstCS -Recurse -Force",
        "    $cnt = (Get-ChildItem $srcCS -Recurse -File).Count",
        "    Write-Host \"  OK \u811a\u672c: $cnt \u4e2a\u6587\u4ef6\" -ForegroundColor Green }",
        "Write-Host \"\"",
        "Write-Host \"\u5b89\u88c5\u5b8c\u6210\uff01\u8bf7\u91cd\u542f AutoCAD Plant 3D 2019\u3002\" -ForegroundColor Cyan",
    ]
    ps1.write_text("\n".join(lines), encoding="utf-8")
    print("  Wrote: install_2019.ps1")


def write_readme():
    md = OUT_DIR / "\u4f7f\u7528\u8bf4\u660e.md"
    content = (
        "# ChemicalPlant170_2019 \u4f7f\u7528\u8bf4\u660e\n\n"
        "## \u5305\u542b\u5185\u5bb9\n\n"
        "| \u6587\u4ef6 | \u8bf4\u660e |\n"
        "|------|------|\n"
        "| ChemicalPlant170.pcat | \u7ba1\u9053\u5143\u4ef6\u5e93\uff081752\u4e2a\u6784\u4ef6\uff09 |\n"
        "| SUPPORTS Catalog metric.acat | \u652f\u540a\u67b6\u5143\u4ef6\u5e93\uff086353\u4e2a\u6784\u4ef6\uff09 |\n"
        "| ChemicalPlant170.pspc/.pspx | \u7ba1\u9053\u7b49\u7ea7\u5e93 |\n"
        "| ChemicalPlant170\u652f\u540a\u67b6.pspc/.pspx | \u652f\u540a\u67b6\u7b49\u7ea7\u5e93 |\n"
        "| CustomScripts/ | \u53c2\u6570\u5316\u811a\u672c 172\u5957 |\n"
        "| install_2019.ps1 | \u5b89\u88c5\u811a\u672c |\n\n"
        "## \u5b89\u88c5\n\n"
        "\u4ee5\u7ba1\u7406\u5458\u8eab\u4efd\u8fd0\u884c PowerShell\uff1a\n\n"
        "```powershell\n"
        "cd <\u89e3\u538b\u76ee\u5f55>\n"
        ".\\install_2019.ps1\n"
        "```\n\n"
        "## \u91cd\u8981\u8bf4\u660e\n\n"
        "- **.acat \u5fc5\u987b\u653e\u5728 CPak Common \u76ee\u5f55**\n"
        "- **.pspc \u7b49\u7ea7\u5e93\u63a8\u8350\u653e\u5728 CPak Common**\n"
        "- \u5b89\u88c5\u540e\u9700\u91cd\u542f Plant 3D 2019\n"
        "- \u82e5\u7b49\u7ea7\u5e93\u5217\u8868\u672a\u663e\u793a\uff0c\u624b\u52a8\u52a0\u8f7d .pspx \u6587\u4ef6\n\n"
        "## \u6b65\u9aa4\n\n"
        "1. \u8fd0\u884c install_2019.ps1\n"
        "2. \u91cd\u542f Plant 3D 2019\n"
        "3. \u5de5\u7a0b\u8bbe\u7f6e \u2192 \u7b49\u7ea7\u5e93 \u2192 \u6dfb\u52a0\n"
        "4. \u9009 ChemicalPlant170 \u6216 ChemicalPlant170\u652f\u540a\u67b6\n\n"
        "## \u53c2\u6570\n\n"
        "| \u5c5e\u6027 | \u503c |\n"
        "|------|-----|\n"
        "| \u9002\u7528\u7248\u672c | AutoCAD Plant 3D 2019 |\n"
        "| \u7ba1\u9053\u7b49\u7ea7\u6784\u4ef6\u6570 | 1752 |\n"
        "| \u652f\u540a\u67b6\u6784\u4ef6\u6570 | 6353 |\n"
        "| \u811a\u672c\u7ec4\u6570 | 172 |\n"
    )
    md.write_text(content, encoding="utf-8")
    print("  Wrote: \u4f7f\u7528\u8bf4\u660e.md")


def build_zip():
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in sorted(OUT_DIR.rglob("*")):
            if f.is_file():
                arcname = f.relative_to(OUT_DIR)
                zf.write(f, arcname.as_posix())
    size_mb = ZIP_PATH.stat().st_size / 1048576
    files = sum(1 for f in OUT_DIR.rglob("*") if f.is_file())
    print(f"  ZIP: {ZIP_PATH.name} ({size_mb:.1f} MB, {files} source files)")


def main():
    print("Building ChemicalPlant170_2019 bundle...")
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    print("1/6 Copying catalogs...")
    copy_catalogs()
    print("2/6 Building pipe spec...")
    build_pipe_spec()
    print("3/6 Building support spec...")
    build_support_spec()
    print("4/6 Copying CustomScripts...")
    copy_custom_scripts()
    print("5/6 Writing install script and readme...")
    write_install_script()
    write_readme()
    print("6/6 Packaging zip...")
    build_zip()
    print("Done!")


if __name__ == "__main__":
    main()
