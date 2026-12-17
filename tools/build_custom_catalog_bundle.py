#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建通用自定义扩展元件库与等级库（P3dPyPadCustom）发布包（Plant 3D 2019-2026）。"""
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


def _generate_specs(src: Path, spec_out: Path):
    import sys

    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from plant3d_occ.catalog.manager import add_catalog_item_to_spec, create_project_spec

    spec_out.mkdir(parents=True, exist_ok=True)
    # 兼容旧源元件库名称（P3dPyPadCustom.pcat 或 ChemicalPlant170.pcat）
    pipe_cat = src / "P3dPyPadCustom.pcat"
    if not pipe_cat.is_file():
        pipe_cat = src / "ChemicalPlant170.pcat"
    if not pipe_cat.is_file():
        return

    base_name = "P3dPyPadCustom"
    dst = spec_out / f"{base_name}.pspc"
    dst_pspx = spec_out / f"{base_name}.pspx"
    for p in (dst, dst_pspx):
        if p.is_file():
            p.unlink()

    # 规范化源元件库的 RepositoryDescriptor.Name 与 ComponentDesignation（禁止保留旧名 ChemicalPlant170 或 Custom 过滤标记）
    cat_fix = sqlite3.connect(str(pipe_cat))
    try:
        cat_fix.execute(
            "UPDATE RepositoryDescriptor SET Name=?, Description=?",
            (base_name, f"P3dPyPad catalog {base_name}"),
        )
        cols_c = {r[1] for r in cat_fix.execute("PRAGMA table_info(EngineeringItems)")}
        if "ComponentDesignation" in cols_c:
            cat_fix.execute("UPDATE EngineeringItems SET ComponentDesignation=NULL WHERE ComponentDesignation='Custom'")
        cat_fix.commit()
    finally:
        cat_fix.close()

    # 优先选用公制标准等级库模板，确保包含 CatalogId/CatalogPartId/LookUps/Pipe 等完整结构
    donor_candidates = [
        src / "CustomPartsSpecs" / "CustomParts Metric.pspc",
        Path(r"C:\AutoCAD Plant 3D 2026 Content\CPak Common\CustomPartsSpecs\CustomParts Metric.pspc"),
    ]
    donor = next((str(p) for p in donor_candidates if p.is_file()), None)

    res = create_project_spec(
        str(spec_out),
        base_name,
        donor_spec_path=donor,
        description="P3dPyPad 通用扩展元件等级库",
        include_pipe=True,
    )

    cat_con = sqlite3.connect(str(pipe_cat))
    try:
        templates = [
            r[0]
            for r in cat_con.execute(
                "SELECT DISTINCT ContentGeometryTemplate FROM EngineeringItems "
                "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != '' "
                "ORDER BY ContentGeometryTemplate"
            ).fetchall()
        ]
    finally:
        cat_con.close()

    total_added = 0
    for tmpl in templates:
        info = add_catalog_item_to_spec(str(pipe_cat), str(dst), tmpl)
        total_added += int(info.get("added_rows") or 0)

    # 同步源元件库中的 BoltSet（ContentGeometryTemplate 为空，不会被上面的模板循环捕获；缺失会导致法兰/阀门连接报找不到 BoltSet）
    bolt_added = _copy_boltsets_to_spec(str(pipe_cat), str(dst), base_name)

    # 清理 ComponentDesignation='Custom'（Spec Editor 会过滤隐藏带 Custom 标记的行）并统一 CatalogId
    sp_fix = sqlite3.connect(str(dst))
    try:
        cols_s = {r[1] for r in sp_fix.execute("PRAGMA table_info(EngineeringItems)")}
        if "ComponentDesignation" in cols_s:
            sp_fix.execute("UPDATE EngineeringItems SET ComponentDesignation=NULL WHERE ComponentDesignation='Custom'")
        if "CatalogId" in cols_s:
            sp_fix.execute("UPDATE EngineeringItems SET CatalogId=? WHERE CatalogId='ChemicalPlant170'", (base_name,))
        sp_fix.commit()
    finally:
        sp_fix.close()

    print(
        f"  Generated spec: {base_name}.pspc/.pspx "
        f"(pipe_rows={res.get('pipe_rows', 0)}, catalog_templates={len(templates)}, "
        f"catalog_rows={total_added}, boltset_rows={bolt_added})"
    )


def _copy_boltsets_to_spec(cat_path: str, spec_path: str, catalog_id: str) -> int:
    """将元件库中全部 BoltSet（螺栓组）复制到等级库，并补全 IsLugSet=0/1 与 PartCategory。"""
    import uuid

    src = sqlite3.connect(cat_path)
    dst = sqlite3.connect(spec_path)
    added = 0
    try:
        src.row_factory = sqlite3.Row
        bolt_ids = [
            r[0] for r in src.execute(
                "SELECT PnPID FROM PnPBase WHERE PnPClassName='BoltSet' ORDER BY PnPID"
            ).fetchall()
        ]
        if not bolt_ids:
            return 0

        next_id = int(dst.execute("SELECT COALESCE(MAX(PnPID), 0) FROM PnPBase").fetchone()[0]) + 1
        tables = ("PnPBase", "EngineeringItems", "Fasteners", "BoltSet")
        dst_cols = {}
        for t in tables:
            try:
                dst_cols[t] = {r[1] for r in dst.execute(f"PRAGMA table_info([{t}])")}
            except sqlite3.Error:
                dst_cols[t] = set()

        # 记录已有 (NominalDiameter, PressureClass, Facing, IsLugSet) 键，避免重复并自动补齐对夹螺栓组 (IsLugSet=1)
        existing_keys = set()
        zero_rows = []
        lug_family_map = {}

        def _clean_num_in_set(val):
            if val is None:
                return val
            s = str(val).strip()
            if s.endswith(".0"):
                s = s[:-2]
            return s

        for old_id in bolt_ids:
            new_id = next_id
            next_id += 1
            cached = {}
            for t in tables:
                if not dst_cols[t]:
                    continue
                row = src.execute(f"SELECT * FROM [{t}] WHERE PnPID=?", (old_id,)).fetchone()
                if row is None:
                    continue
                data = {k: row[k] for k in row.keys() if k in dst_cols[t]}
                data["PnPID"] = new_id
                if t == "EngineeringItems":
                    if "CatalogPartFamilyId" in dst_cols[t] and row["PartFamilyId"] is not None:
                        data["CatalogPartFamilyId"] = row["PartFamilyId"]
                    if "CatalogId" in dst_cols[t]:
                        data["CatalogId"] = catalog_id
                    if "ComponentDesignation" in dst_cols[t]:
                        data["ComponentDesignation"] = None
                    if "PartCategory" in dst_cols[t] and not data.get("PartCategory"):
                        data["PartCategory"] = "Fasteners"
                elif t == "BoltSet":
                    if "IsLugSet" in dst_cols[t] and data.get("IsLugSet") is None:
                        data["IsLugSet"] = 0
                    if "NumberInSet" in dst_cols[t]:
                        data["NumberInSet"] = _clean_num_in_set(data.get("NumberInSet"))
                cached[t] = data
                cols = list(data.keys())
                qcols = ",".join(f'"{c}"' for c in cols)
                marks = ",".join("?" for _ in cols)
                dst.execute(f"INSERT INTO [{t}] ({qcols}) VALUES ({marks})", [data[c] for c in cols])
            ei = cached.get("EngineeringItems", {})
            bs = cached.get("BoltSet", {})
            key = (ei.get("NominalDiameter"), ei.get("PressureClass"), ei.get("Facing"), int(bs.get("IsLugSet") or 0))
            existing_keys.add(key)
            if int(bs.get("IsLugSet") or 0) == 0:
                zero_rows.append(cached)
            added += 1

        # 为尚未拥有 IsLugSet=1 的法兰规格克隆对夹/双头螺柱组（满足 WF/LUG 阀门连接查询）
        for cached in zero_rows:
            ei0 = cached.get("EngineeringItems", {})
            key1 = (ei0.get("NominalDiameter"), ei0.get("PressureClass"), ei0.get("Facing"), 1)
            if key1 in existing_keys:
                continue
            existing_keys.add(key1)
            new_id = next_id
            next_id += 1
            fam_key = (ei0.get("PressureClass"), ei0.get("Facing"))
            if fam_key not in lug_family_map:
                lug_family_map[fam_key] = uuid.uuid5(
                    uuid.NAMESPACE_DNS, f"p3dpypad:boltset:lug:{fam_key[0]}:{fam_key[1]}"
                ).bytes_le
            lug_fam_id = lug_family_map[fam_key]
            for t in tables:
                if t not in cached:
                    continue
                data = dict(cached[t])
                data["PnPID"] = new_id
                if t == "PnPBase" and "PnPGuid" in data:
                    data["PnPGuid"] = uuid.uuid5(
                        uuid.NAMESPACE_DNS,
                        f"p3dpypad:boltset:lug:pnp:{ei0.get('NominalDiameter')}:{fam_key[0]}:{fam_key[1]}",
                    ).bytes_le
                elif t == "EngineeringItems":
                    if "PartFamilyId" in data:
                        data["PartFamilyId"] = lug_fam_id
                    if "CatalogPartFamilyId" in data:
                        data["CatalogPartFamilyId"] = lug_fam_id
                    if "SizeRecordId" in data:
                        data["SizeRecordId"] = uuid.uuid5(
                            uuid.NAMESPACE_DNS,
                            f"p3dpypad:boltset:lug:size:{ei0.get('NominalDiameter')}:{fam_key[0]}:{fam_key[1]}",
                        ).bytes_le
                elif t == "BoltSet":
                    data["IsLugSet"] = 1
                cols = list(data.keys())
                qcols = ",".join(f'"{c}"' for c in cols)
                marks = ",".join("?" for _ in cols)
                dst.execute(f"INSERT INTO [{t}] ({qcols}) VALUES ({marks})", [data[c] for c in cols])
            added += 1

        from plant3d_occ.catalog.store import _set_counter
        _set_counter(dst, "PnPSys_PnPBase_PnPID", next_id)
        dst.commit()
    finally:
        src.close()
        dst.close()
    return added


def build(year: str, src: Path, spec_dir: Path | None):
    if not src.is_dir():
        raise FileNotFoundError(f"CPak Common source directory not found: {src}")

    version = _read_version()
    bundle_name = f"P3dPyPad-CustomCatalog-Plant3D{year}-v{version}"
    out_dir = REPO / "dist" / bundle_name
    zip_path = REPO / "installer" / "output" / f"{bundle_name}.zip"

    print(f"Building {bundle_name} from {src} ...")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    doc = REPO / "docs" / "工程师使用手册.md"
    if not doc.is_file():
        doc = REPO / "docs" / f"使用说明(AutoCAD Plant 3D {year}).md"
    if doc.is_file():
        shutil.copy2(doc, out_dir / doc.name)

    cpak = out_dir / "CPak Common"
    cpak.mkdir()
    for fname in ("P3dPyPadCustom.pcat", "ChemicalPlant170.pcat"):
        fp = src / fname
        if fp.is_file():
            dst_name = "P3dPyPadCustom.pcat"
            shutil.copy2(fp, cpak / dst_name)
            print(f"  Copied catalog: {dst_name}")
            break

    for folder in ("P3dPyPadCustom", "ChemicalPlant170", "CustomScripts"):
        src_folder = src / folder
        if src_folder.is_dir():
            dst_name = "P3dPyPadCustom" if folder == "ChemicalPlant170" else folder
            shutil.copytree(src_folder, cpak / dst_name, ignore=IGNORE, dirs_exist_ok=True)
            count = sum(1 for f in (cpak / dst_name).rglob("*") if f.is_file())
            print(f"  Copied {dst_name}: {count} files")

    specs_out = out_dir / "Spec Sheets (等级库工作表)"
    if spec_dir and spec_dir.is_dir():
        specs_out.mkdir()
        for f in sorted(spec_dir.glob("*.psp*")):
            shutil.copy2(f, specs_out / f.name)
    else:
        _generate_specs(src, specs_out)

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
    parser = argparse.ArgumentParser(description="Build P3dPyPadCustom catalog & spec bundle for AutoCAD Plant 3D.")
    parser.add_argument("--year", default="2026", choices=["2019", "2024", "2025", "2026"], help="Target Plant 3D version year")
    parser.add_argument("--src", type=Path, default=None, help="Path to CPak Common directory (or set P3D_CPAK_DIR)")
    parser.add_argument("--spec-dir", type=Path, default=None, help="Optional directory containing .pspc/.pspx files")
    args = parser.parse_args()

    src = args.src or _default_src(args.year)
    build(args.year, src, args.spec_dir)


if __name__ == "__main__":
    main()
