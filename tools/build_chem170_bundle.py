#!/usr/bin/env python3
"""Build ChemicalPlant170 release bundle for AutoCAD Plant 3D (2019/2026)."""
import argparse
import os
import re
import shutil
import sqlite3
import uuid
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "dev_reload.log")
SPEC_TYPE = "Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification"


def _read_version() -> str:
    text = (REPO / "installer" / "build_pad_exe.py").read_text(encoding="utf-8")
    return re.search(r'APP_VERSION\s*=\s*"([^"]+)"', text).group(1)


def _default_src(year: str) -> Path:
    env_dir = os.environ.get("P3D_CPAK_DIR")
    if env_dir:
        return Path(env_dir)
    drive = os.environ.get("SystemDrive", "C:") + "\\"
    return Path(drive) / f"AutoCAD Plant 3D {year} Content" / "CPak Common"


def _update_repo_descriptor(db_path: Path, name: str, display_name: str, category: str, content_type: str = "Standard"):
    con = sqlite3.connect(db_path)
    cols = [d[1] for d in con.execute("PRAGMA table_info(RepositoryDescriptor)").fetchall()]
    guid = "{" + str(uuid.uuid4()).upper() + "}"
    updates, params = [], []
    for col, val in [
        ("Type", SPEC_TYPE),
        ("Id", guid),
        ("Name", name),
        ("DisplayName", display_name),
        ("Category", category),
        ("ContentType", content_type),
    ]:
        if col in cols:
            updates.append(f"{col}=?")
            params.append(val)
    if updates:
        con.execute(f"UPDATE RepositoryDescriptor SET {', '.join(updates)} WHERE rowid=1", params)
        con.commit()
    con.close()


def _build_pspx(cpak: Path, base_name: str):
    pspx_path = cpak / f"{base_name}.pspx"
    pspc_name = f"{base_name}.pspc"
    files = {
        "_rels/.rels": (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Type="Plant/Specification/BranchTable" Target="/content/branchtable.xml" Id="PlantBranchTable" />'
            '<Relationship Type="Plant/Specification/PartPriorities" Target="/content/PartUsePriorities.xml" Id="PlantPartPriorities" />'
            '<Relationship Type="Plant/Specification/SpecNotes" Target="/content/SpecNotes.xml" Id="PlantSpecNotes" />'
            '<Relationship Type="Plant/Specification/SpecSheetSettings" Target="/content/SpecSheetSettings.xml" Id="PlantSpecSheetSettings" />'
            f'<Relationship Type="Plant/Specification/Data" Target="{pspc_name}" TargetMode="External" Id="PlantSpecContent" />'
            "</Relationships>"
        ),
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="text/xml" />'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />'
            "</Types>"
        ),
        "content/branchtable.xml": (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<SpecificationBranchTable xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
            ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
            "  <BranchSymbols />\n  <Branches />\n</SpecificationBranchTable>"
        ),
        "content/PartUsePriorities.xml": (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
            ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
            "  <PartUsePriorites />\n</SpecificationPartUsePriorities>"
        ),
        "content/SpecNotes.xml": (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<SpecificaitonNotes xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
            ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" />'
        ),
        "content/SpecSheetSettings.xml": (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<SpecSheetSettings xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
            ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
            "  <RangeDelimiter>to</RangeDelimiter>\n"
            "  <DisplayHeaders>false</DisplayHeaders>\n"
            "  <SpecSheetGrouping>0</SpecSheetGrouping>\n"
            "  <SpecSheetUnits>Undefined</SpecSheetUnits>\n"
            "  <ClassOrder />\n  <AliasNames />\n  <HiddenNames />\n"
            "</SpecSheetSettings>"
        ),
    }
    with zipfile.ZipFile(pspx_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in files.items():
            zf.writestr(arcname, content)


def _generate_specs(src: Path, cpak: Path):
    specs = [
        ("ChemicalPlant170.pcat", "ChemicalPlant170", "ChemicalPlant170 Pipe Spec", "Standard"),
        ("SUPPORTS Catalog metric.acat", "ChemicalPlant170支吊架", "ChemicalPlant170 Support Spec", "Supports"),
    ]
    for cat_name, base_name, display_name, content_type in specs:
        dst = cpak / f"{base_name}.pspc"
        shutil.copy2(src / cat_name, dst)
        _update_repo_descriptor(dst, base_name, display_name, "Chemical Plant 170", content_type=content_type)
        _build_pspx(cpak, base_name)
        print(f"  Generated spec: {base_name}.pspc/.pspx")


def build(year: str, src: Path, spec_dir: Path | None):
    if not src.is_dir():
        raise FileNotFoundError(f"CPak Common source directory not found: {src}")

    version = _read_version()
    bundle_name = f"ChemicalPlant170-Plant3D{year}-v{version}"
    out_dir = REPO / "dist" / bundle_name
    zip_path = REPO / "installer" / "output" / f"{bundle_name}.zip"

    print(f"Building {bundle_name} from {src} ...")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    doc = REPO / "docs" / f"使用说明(AutoCAD Plant 3D {year}).md"
    if doc.is_file():
        shutil.copy2(doc, out_dir / doc.name)
        print(f"  Copied doc: {doc.name}")

    cpak = out_dir / "CPak Common"
    cpak.mkdir()
    for name in ("ChemicalPlant170.pcat", "SUPPORTS Catalog metric.acat"):
        shutil.copy2(src / name, cpak / name)
        print(f"  Copied: {name}")

    for folder in ("ChemicalPlant170", "CustomScripts"):
        src_folder = src / folder
        if src_folder.is_dir():
            shutil.copytree(src_folder, cpak / folder, ignore=IGNORE)
            count = sum(1 for f in (cpak / folder).rglob("*") if f.is_file())
            print(f"  Copied {folder}: {count} files")

    if spec_dir:
        if not spec_dir.is_dir():
            raise FileNotFoundError(f"Spec directory not found: {spec_dir}")
        specs_out = out_dir / "Spec Sheets (等级库工作表)"
        specs_out.mkdir()
        for f in sorted(spec_dir.glob("*.psp*")):
            shutil.copy2(f, specs_out / f.name)
            print(f"  Copied spec: {f.name}")
    else:
        _generate_specs(src, cpak)

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in sorted(out_dir.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(out_dir.parent).as_posix())
    size_mb = zip_path.stat().st_size / 1048576
    print(f"Done: {zip_path} ({size_mb:.1f} MB)")


def main():
    parser = argparse.ArgumentParser(description="Build ChemicalPlant170 bundle for AutoCAD Plant 3D.")
    parser.add_argument("--year", default="2026", choices=["2019", "2026", "2027"], help="Target Plant 3D version year")
    parser.add_argument("--src", type=Path, default=None, help="Path to CPak Common directory (or set P3D_CPAK_DIR)")
    parser.add_argument("--spec-dir", type=Path, default=None, help="Optional directory containing .pspc/.pspx files")
    args = parser.parse_args()

    src = args.src or _default_src(args.year)
    build(args.year, src, args.spec_dir)


if __name__ == "__main__":
    main()
