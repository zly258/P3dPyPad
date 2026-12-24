#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建通用自定义扩展元件库与等级库（P3dPyPadCustom）发布包（Plant 3D 2019-2027）。"""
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
    from plant3d_manifold.catalog.manager import add_catalog_item_to_spec, create_project_spec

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
        from plant3d_manifold.catalog.store import backfill_valve_actuator_fields
        v_fixed = backfill_valve_actuator_fields(cat_fix)
        if v_fixed:
            print(f"  Backfilled {v_fixed} Valve rows in {pipe_cat.name} (ActuatorHeight/ActuatorWidth/Length)")
        cat_fix.commit()
    finally:
        cat_fix.close()

    # 优先选用公制标准等级库模板，确保包含 CatalogId/CatalogPartId/LookUps/Pipe 等完整结构
    donor_candidates = [
        src / "CustomPartsSpecs" / "CustomParts Metric.pspc",
        Path(r"C:\AutoCAD Plant 3D 2027 Content\CPak Common\CustomPartsSpecs\CustomParts Metric.pspc"),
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

    # 清理 ComponentDesignation='Custom'（Spec Editor 会过滤隐藏带 Custom 标记的行）、统一 CatalogId，并补齐全部 *_PNP 视图
    from plant3d_manifold.catalog.store import _ensure_pnp_view, backfill_valve_actuator_fields
    sp_fix = sqlite3.connect(str(dst))
    try:
        cols_s = {r[1] for r in sp_fix.execute("PRAGMA table_info(EngineeringItems)")}
        if "ComponentDesignation" in cols_s:
            sp_fix.execute("UPDATE EngineeringItems SET ComponentDesignation=NULL WHERE ComponentDesignation='Custom'")
        if "CatalogId" in cols_s:
            sp_fix.execute("UPDATE EngineeringItems SET CatalogId=? WHERE CatalogId='ChemicalPlant170'", (base_name,))
        backfill_valve_actuator_fields(sp_fix)
        for (cls_name,) in sp_fix.execute("SELECT DISTINCT PnPClassName FROM PnPBase").fetchall():
            _ensure_pnp_view(sp_fix, cls_name, force_recreate=False)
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

        from plant3d_manifold.catalog.store import _set_counter
        _set_counter(dst, "PnPSys_PnPBase_PnPID", next_id)
        dst.commit()
    finally:
        src.close()
        dst.close()
    return added


PIPES_CATALOG_NAME = "P3dPyPad Pipes and Fittings Catalog"
VALVES_CATALOG_NAME = "P3dPyPad Valves Catalog"


def split_catalog_into_two(src_pcat: Path, src_thumbs: Path, out_cat: Path, out_specs: Path):
    """按 Plant 3D 原厂 CPak ASME 规范将单库拆分为「管道管件元件库」与「阀门元件库」，并同步更新等级库 CatalogId。"""
    import sys
    import uuid

    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from plant3d_manifold.catalog.store import _ensure_pnp_view, _pnpid_tables

    out_cat.mkdir(parents=True, exist_ok=True)

    def _prune(dst_pcat: Path, keep_valves: bool, cat_name: str, cat_desc: str):
        shutil.copy2(src_pcat, dst_pcat)
        con = sqlite3.connect(str(dst_pcat))
        cur = con.cursor()
        if keep_valves:
            del_ids = [r[0] for r in cur.execute(
                "SELECT PnPID FROM PnPBase WHERE PnPClassName NOT IN ('RepositoryDescriptor', 'Port', 'Valve')"
            ).fetchall()]
        else:
            del_ids = [r[0] for r in cur.execute(
                "SELECT PnPID FROM PnPBase WHERE PnPClassName = 'Valve'"
            ).fetchall()]

        if del_ids:
            marks = ",".join("?" for _ in del_ids)
            rel_ids = [r[0] for r in cur.execute(f"SELECT PnPID FROM PartPort WHERE Part IN ({marks})", del_ids).fetchall()]
            port_ids = [r[0] for r in cur.execute(f"SELECT Port FROM PartPort WHERE Part IN ({marks})", del_ids).fetchall()]
            if rel_ids:
                rm = ",".join("?" for _ in rel_ids)
                cur.execute(f"DELETE FROM PnPRowRelations WHERE RelationshipTypeName='PartPort' AND RELID IN ({rm})", rel_ids)
            cur.execute(f"DELETE FROM PartPort WHERE Part IN ({marks})", del_ids)
            if port_ids:
                pm = ",".join("?" for _ in port_ids)
                cur.execute(f"DELETE FROM Port WHERE PnPID IN ({pm})", port_ids)
                cur.execute(f"DELETE FROM PnPBase WHERE PnPClassName='Port' AND PnPID IN ({pm})", port_ids)
            for tbl in _pnpid_tables(con):
                if tbl in ("RepositoryDescriptor", "PnPBase", "Port", "PartPort") or tbl.startswith("PnP"):
                    continue
                cur.execute(f'DELETE FROM "{tbl}" WHERE PnPID IN ({marks})', del_ids)
            cur.execute(f"DELETE FROM PnPBase WHERE PnPID IN ({marks})", del_ids)

        repo_guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, f"p3dpypad:catalog:{cat_name}")).upper() + "}"
        cur.execute(
            "UPDATE RepositoryDescriptor SET Name=?, RepositoryID=?, Description=?, ContentType='Standard', Version='5_0', OriginalVersion='5_0'",
            (cat_name, repo_guid, cat_desc),
        )
        for (cls,) in cur.execute("SELECT DISTINCT PnPClassName FROM PnPBase").fetchall():
            _ensure_pnp_view(con, cls, force_recreate=False)
        con.commit()
        con.execute("VACUUM")
        fams = cur.execute(
            "SELECT DISTINCT e.PartFamilyId, b.PnPClassName FROM EngineeringItems e JOIN PnPBase b ON e.PnPID=b.PnPID"
        ).fetchall()
        tot = cur.execute("SELECT COUNT(*) FROM EngineeringItems").fetchone()[0]
        con.close()
        print(f"  Created {dst_pcat.name}: rows={tot}, families={len(fams)}")
        return fams

    def _copy_thumbs(dst_thumb_root: Path, fams):
        if dst_thumb_root.exists():
            shutil.rmtree(dst_thumb_root)
        copied = 0
        for sub in ("32", "64", "200", "640"):
            src_sub = src_thumbs / sub
            dst_sub = dst_thumb_root / sub
            dst_sub.mkdir(parents=True, exist_ok=True)
            for pfid, cls in fams:
                g = str(uuid.UUID(bytes_le=pfid))
                fname = f"{cls}_{g}_{sub}.png"
                sp = src_sub / fname
                if sp.is_file():
                    shutil.copy2(sp, dst_sub / fname)
                    copied += 1
        print(f"  Copied {copied} matched thumbnails -> {dst_thumb_root.name}/{{32,64,200,640}}")

    pipes_fams = _prune(out_cat / f"{PIPES_CATALOG_NAME}.pcat", False, PIPES_CATALOG_NAME, "P3dPyPad 通用管道管件与法兰元件库")
    valves_fams = _prune(out_cat / f"{VALVES_CATALOG_NAME}.pcat", True, VALVES_CATALOG_NAME, "P3dPyPad 通用阀门与执行机构元件库")
    _copy_thumbs(out_cat / PIPES_CATALOG_NAME, pipes_fams)
    _copy_thumbs(out_cat / VALVES_CATALOG_NAME, valves_fams)

    pspc = out_specs / "P3dPyPadCustom.pspc"
    if pspc.is_file():
        con = sqlite3.connect(str(pspc))
        c_v = con.execute(
            "UPDATE EngineeringItems SET CatalogId=? "
            "WHERE PnPID IN (SELECT PnPID FROM PnPBase WHERE PnPClassName='Valve')",
            (VALVES_CATALOG_NAME,),
        ).rowcount
        c_p = con.execute(
            "UPDATE EngineeringItems SET CatalogId=? "
            "WHERE PnPID IN (SELECT PnPID FROM PnPBase WHERE PnPClassName!='Valve') "
            "AND CatalogId IN ('P3dPyPadCustom', ?)",
            (PIPES_CATALOG_NAME, PIPES_CATALOG_NAME),
        ).rowcount
        con.commit()
        dist = con.execute("SELECT CatalogId, COUNT(*) FROM EngineeringItems GROUP BY CatalogId").fetchall()
        con.close()
        print(f"  Updated P3dPyPadCustom.pspc CatalogId: valves={c_v}, pipes_fittings={c_p} | dist={dist}")


def validate_spec_catalog_links(spec_path: Path, cpak_dir: Path, extra_dirs=()):
    """构建期门禁：等级库引用的元件库必须能找到，且零件族必须对得上。

    Spec Editor 打开 .pspc 时，按 ``EngineeringItems.CatalogId`` 去 CPak Common 里
    找同名的 .pcat 并加载对应零件族；找不到（例如拆库后 CatalogId 还指着已经不存在的
    旧单库）时，该类的零件——典型就是阀门——就不会显示。打包前必须拦住这种不自洽的包。

    返回问题描述列表；空列表表示通过。
    """
    spec_path = Path(spec_path)
    cpak_dir = Path(cpak_dir)
    if not spec_path.is_file():
        return []

    search_dirs = [cpak_dir] + [Path(d) for d in extra_dirs if d and Path(d).is_dir()]
    catalog_files = {}
    for d in search_dirs:
        for p in sorted(d.glob("*.pcat")):
            try:
                c = sqlite3.connect(str(p))
                try:
                    row = c.execute("SELECT Name FROM RepositoryDescriptor LIMIT 1").fetchone()
                finally:
                    c.close()
            except sqlite3.Error:
                continue
            if row and row[0]:
                catalog_files.setdefault(str(row[0]), p)

    problems = []
    con = sqlite3.connect(str(spec_path))
    try:
        cat_ids = [r[0] for r in con.execute(
            "SELECT DISTINCT CatalogId FROM EngineeringItems "
            "WHERE CatalogId IS NOT NULL AND TRIM(CatalogId) <> '' ORDER BY 1"
        ).fetchall()]
        for cid in cat_ids:
            cid = str(cid)
            p = catalog_files.get(cid)
            if p is None:
                problems.append("等级库引用的元件库 %r 找不到同名 .pcat（Spec Editor 将不显示该库零件）" % cid)
                continue
            try:
                c = sqlite3.connect(str(p))
                try:
                    fams = {r[0] for r in c.execute(
                        "SELECT DISTINCT PartFamilyId FROM EngineeringItems").fetchall()}
                finally:
                    c.close()
            except sqlite3.Error as exc:
                problems.append("无法读取元件库 %s：%s" % (p.name, exc))
                continue
            missing = [r[0] for r in con.execute(
                "SELECT DISTINCT CatalogPartFamilyId FROM EngineeringItems "
                "WHERE CatalogId=? AND CatalogPartFamilyId IS NOT NULL", (cid,)).fetchall()
                if r[0] not in fams]
            if missing:
                problems.append(
                    "等级库中 CatalogId=%r 有 %d 个零件族在 %s 中找不到对应 PartFamilyId"
                    % (cid, len(missing), p.name))
    finally:
        con.close()
    return problems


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

    # 优先打包按原厂结构拆分的两套元件库（管道管件库 + 阀门库），不存在时回退单库 P3dPyPadCustom.pcat
    split_cats = [PIPES_CATALOG_NAME, VALVES_CATALOG_NAME]
    libs_repo = REPO / "pyscripts" / "_libs"
    out_cat_repo = REPO / "installer" / "output" / "catalog"
    copied_split = 0
    for cname in split_cats:
        pcat_fp = libs_repo / f"{cname}.pcat"
        if not pcat_fp.is_file():
            pcat_fp = out_cat_repo / f"{cname}.pcat"
        if not pcat_fp.is_file():
            pcat_fp = src / f"{cname}.pcat"
        if pcat_fp.is_file():
            shutil.copy2(pcat_fp, cpak / f"{cname}.pcat")
            print(f"  Copied catalog: {cname}.pcat")
            copied_split += 1
        thumb_dir = libs_repo / cname
        if not thumb_dir.is_dir():
            thumb_dir = out_cat_repo / cname
        if not thumb_dir.is_dir():
            thumb_dir = src / cname
        if thumb_dir.is_dir():
            shutil.copytree(thumb_dir, cpak / cname, ignore=IGNORE, dirs_exist_ok=True)
            count = sum(1 for f in (cpak / cname).rglob("*") if f.is_file())
            print(f"  Copied {cname}: {count} files")

    if copied_split == 0:
        for fname in ("P3dPyPadCustom.pcat", "ChemicalPlant170.pcat"):
            fp = src / fname
            if fp.is_file():
                shutil.copy2(fp, cpak / "P3dPyPadCustom.pcat")
                print("  Copied catalog: P3dPyPadCustom.pcat")
                break
        for folder in ("P3dPyPadCustom", "ChemicalPlant170"):
            src_folder = src / folder
            if src_folder.is_dir():
                shutil.copytree(src_folder, cpak / "P3dPyPadCustom", ignore=IGNORE, dirs_exist_ok=True)
                break

    cs_folder = src / "CustomScripts"
    if cs_folder.is_dir():
        shutil.copytree(cs_folder, cpak / "CustomScripts", ignore=IGNORE, dirs_exist_ok=True)
        count = sum(1 for f in (cpak / "CustomScripts").rglob("*") if f.is_file())
        print(f"  Copied CustomScripts: {count} files")

    specs_out = out_dir / "Spec Sheets (等级库工作表)"
    if spec_dir and spec_dir.is_dir():
        specs_out.mkdir()
        for f in sorted(spec_dir.glob("*.psp*")):
            shutil.copy2(f, specs_out / f.name)
    else:
        _generate_specs(src, specs_out)

    # 构建期门禁：拆库后若等级库的 CatalogId 仍指向旧单库 / 指向不存在的库，
    # Spec Editor 打开时阀门等整类零件会不显示。宁可在打包阶段直接失败，也不发这种包。
    spec_candidate = specs_out / "P3dPyPadCustom.pspc"
    if spec_candidate.is_file():
        # 仅当打包为双拆库时，不把开发机 src 里的旧单库 P3dPyPadCustom.pcat 拿来兜底，
        # 否则会放行「CatalogId 仍指着旧单库」的半拆分等级库；内置库 CustomParts Metric Catalog 允许从 src 查。
        extra = [src] if copied_split == 0 else []
        problems = validate_spec_catalog_links(spec_candidate, cpak, extra_dirs=extra)
        if copied_split > 0:
            problems = [p for p in problems if "'CustomParts Metric Catalog'" not in p]
        if problems:
            raise RuntimeError("等级库与元件库引用不一致，已中止打包：\n  " + "\n  ".join(problems))

    # 统一库文件暂存回仓库唯一源头 pyscripts/_libs，避免 installer/output/catalog|specs 成为第二份副本
    libs_repo.mkdir(parents=True, exist_ok=True)
    for f in cpak.glob("*.pcat"):
        shutil.copy2(f, libs_repo / f.name)
    for cname in split_cats:
        src_dir = cpak / cname
        if src_dir.is_dir():
            shutil.copytree(src_dir, libs_repo / cname, ignore=IGNORE, dirs_exist_ok=True)
    for f in sorted(specs_out.glob("*.psp*")):
        shutil.copy2(f, libs_repo / f.name)
    print(f"  Synced catalogs/specs -> {libs_repo}")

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
    parser.add_argument("--year", default="2026", choices=["2019", "2024", "2025", "2026", "2027"], help="Target Plant 3D version year")
    parser.add_argument("--src", type=Path, default=None, help="Path to CPak Common directory (or set P3D_CPAK_DIR)")
    parser.add_argument("--spec-dir", type=Path, default=None, help="Optional directory containing .pspc/.pspx files")
    parser.add_argument("--split-only", action="store_true", help="Only split installer/output/catalog/P3dPyPadCustom.pcat into 2 catalogs")
    parser.add_argument(
        "--fix-valves",
        nargs="+",
        type=Path,
        default=None,
        help="In-place backfill Valve ActuatorHeight/ActuatorWidth/ActuatorType/Length on one or more .pcat/.pspc files",
    )
    args = parser.parse_args()

    if args.fix_valves:
        import sys
        if str(REPO) not in sys.path:
            sys.path.insert(0, str(REPO))
        from plant3d_manifold.catalog.store import backfill_valve_actuator_fields
        for db_path in args.fix_valves:
            if not db_path.is_file():
                print(f"  [SKIP] Not found: {db_path}")
                continue
            fixed = backfill_valve_actuator_fields(str(db_path))
            print(f"  [OK] {db_path}: backfilled {fixed} Valve rows")
        return

    if args.split_only:
        out_cat = REPO / "installer" / "output" / "catalog"
        out_specs = REPO / "installer" / "output" / "specs"
        split_catalog_into_two(out_cat / "P3dPyPadCustom.pcat", out_cat / "P3dPyPadCustom", out_cat, out_specs)
        return

    src = args.src or _default_src(args.year)
    build(args.year, src, args.spec_dir)


if __name__ == "__main__":
    main()
