#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于 AutoCAD Plant 3D 原厂母本克隆构建与审计 `.pcat/.pspc/.pspx`。

严禁从零手写 SQLite ``CREATE TABLE`` 或自造 XML 拼接 Plant 3D 库文件。
本脚本统一复用仓库 ``plant3d_manifold.catalog.store`` 与 ``branchtable``，
克隆原厂 ``CustomParts Metric Catalog.pcat`` / ``CustomParts Metric.pspc/.pspx``
作为底层 Schema Donor，并通过 ``tools/audit_libraries.py`` 强制校验原生
``PnPDatabase`` 元数据、16 字节二进制 BLOB GUID、``_PNP`` 视图、OPC ``.pspx``
关系与四档缩略图完整性。

常用命令：
    # 1. 仅审计任意 CPak Common/ 目录（不修改任何文件）
    python skills/plant3d-python-cad-generator/scripts/build_catalog_spec.py \
        --audit-only "<Package>/CPak Common"

    # 2. 单子目录快速构建标准元件库 + 等级库
    python skills/plant3d-python-cad-generator/scripts/build_catalog_spec.py \
        --rebuild-package "<Package>/CPak Common" \
        --plant "C:/AutoCAD Plant 3D 2026 Content" \
        --from-folder my_fittings --catalog MyFittingsCatalog --spec MyFittingsSpec

    # 3. 多库包配置化重建（支持从旧库备份只读迁移元数据并清理残缺 Schema）
    python skills/plant3d-python-cad-generator/scripts/build_catalog_spec.py \
        --rebuild-package "<Package>/CPak Common" \
        --plant "C:/AutoCAD Plant 3D 2026 Content" \
        --config "<config.json>" \
        --migrate-from "<backup_dir>" \
        --manifests-dir "<Package>/manifests" \
        --verification-report "<Package>/verification_report.json"
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import uuid
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as _xml_escape

# 自动定位仓库根目录（兼容仓库内与全局 skill 目录调用）
_SCRIPT_DIR = Path(__file__).resolve().parent
_CANDIDATE_ROOT = _SCRIPT_DIR.parents[2]
REPO_ROOT = _CANDIDATE_ROOT if (_CANDIDATE_ROOT / "plant3d_manifold").is_dir() else Path.cwd().resolve()
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

from plant3d_manifold.catalog import branchtable, store
from plant3d_manifold.catalog.model import inspect_script, stable_uuid
import audit_libraries
import deliver as deliver_gate

THUMB_SIZES = (32, 64, 200, 640)
_FORBIDDEN_CPAK_FILES = frozenset({"README.md", "verification_report.json", "overview.png", "CATALOG_INDEX.csv"})
_FORBIDDEN_CPAK_DIRS = frozenset({"CatalogAndSpecs", "Catalogs", "Specs", "libs", "scripts"})
_REGISTRY_FILES = frozenset({"variants.map", "ScriptGroup.xml", "variants.xml"})
_ASCII_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")

# 非法端型到 DefaultConnectorsConfig.xml 合法端型的统一映射
_ENDTYPE_NORMALIZE = {
    "BW": "BV",
    "EF": "BV",
    "PE": "PL",
    "THD": "THDF",
    "CL": "TC",
    "GR": "GRV",
}

# 用于缺少显式 DN/OD 时的参数名兜底提取顺序
_DN_FALLBACK_KEYS = (
    "DN", "DN1", "D", "D1", "OD", "D_OUT", "D_BASE", "DO", "DI", "ID1", "D_FL", "D_BODY", "B", "W",
)

# 额外建表 SQL 兜底（当某版本原厂母本缺某子类表时使用）
_EXTRA_FALLBACK_SQL = {
    "PipeRunComponent": 'CREATE TABLE "PipeRunComponent"("PnPID" integer, Primary key ("PnPID"))',
    "BleedRing": 'CREATE TABLE "BleedRing"("PnPID" integer, Primary key ("PnPID"))',
    "SpacerDisk": 'CREATE TABLE "SpacerDisk"("PnPID" integer, Primary key ("PnPID"))',
    "Flange": 'CREATE TABLE "Flange"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Coupling": 'CREATE TABLE "Coupling"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Strainer": 'CREATE TABLE "Strainer"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Gasket": 'CREATE TABLE "Gasket"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Support": 'CREATE TABLE "Support"("PnPID" integer, "PartSubType" VarChar (255), Primary key ("PnPID"))',
}

_DN_PAIR_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)\s*[xX×]\s*(?:DN\s*)?(\d+(?:\.\d+)?)", re.IGNORECASE)
_DN_SINGLE_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)", re.IGNORECASE)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_end_type(raw: Any, fallback: str = "BV") -> str:
    et = str(raw or "").strip()
    if not et:
        return fallback
    up = et.upper()
    if up in _ENDTYPE_NORMALIZE:
        return _ENDTYPE_NORMALIZE[up]
    return et


def _resolve_donors(plant_root: Path) -> dict[str, str]:
    """从 Plant 3D Content 目录解析原厂公制 .pcat/.pspc/.pspx Donor。"""
    info = store.domain_info("piping")
    pr = str(plant_root)
    cat_donor = store.donor_file(pr, info["catalog_donor"])
    spec_donor = store.donor_file(pr, info["spec_donor"])
    pspx_donor = store.donor_file(pr, info["pspx_donor"])
    schema_donor = store.donor_file(pr, info["schema_donor"])

    if not os.path.isfile(cat_donor):
        for cand in sorted(plant_root.rglob("*.pcat")):
            cat_donor = str(cand)
            schema_donor = str(cand)
            break
    if not os.path.isfile(spec_donor):
        for cand in sorted(plant_root.rglob("*.pspc")):
            spec_donor = str(cand)
            break
    if not os.path.isfile(pspx_donor):
        for cand in sorted(plant_root.rglob("*.pspx")):
            if zipfile.is_zipfile(cand):
                pspx_donor = str(cand)
                break

    if not os.path.isfile(cat_donor):
        raise FileNotFoundError(f"找不到 Plant 3D 元件库母本: {plant_root}")
    if not os.path.isfile(spec_donor):
        raise FileNotFoundError(f"找不到 Plant 3D 等级库母本: {plant_root}")
    if not os.path.isfile(pspx_donor) or not zipfile.is_zipfile(pspx_donor):
        raise FileNotFoundError(f"找不到有效的 Plant 3D .pspx 母本: {plant_root}")

    return {
        "catalog_donor": cat_donor,
        "spec_donor": spec_donor,
        "pspx_donor": pspx_donor,
        "schema_donor": schema_donor if os.path.isfile(schema_donor) else cat_donor,
    }


def _load_schema_sql(schema_donor: str, is_spec: bool = False) -> dict[str, str]:
    """加载原厂母本及其同目录辅助库的建表 DDL，供 store._ensure_chain 使用。"""
    schema_sql: dict[str, str] = {}
    donors = [schema_donor]
    donor_dir = os.path.dirname(schema_donor)
    for extra_name in (
        "CustomParts Metric Catalog.pcat",
        "Instrumentation Metric.pcat",
        "SUPPORTS Catalog metric.acat",
        "NOZZLE Catalog.acat",
    ):
        cand = os.path.join(donor_dir, extra_name)
        if os.path.isfile(cand) and os.path.normcase(cand) != os.path.normcase(schema_donor):
            donors.append(cand)
    for dpath in donors:
        try:
            con = sqlite3.connect(f"file:{Path(dpath).as_posix()}?mode=ro", uri=True)
            try:
                for name, sql in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"):
                    if sql:
                        schema_sql.setdefault(name, sql)
            finally:
                con.close()
        except sqlite3.Error:
            pass
    for k, v in store._FALLBACK_TABLE_SQL.items():
        schema_sql.setdefault(k, v)
    for k, v in _EXTRA_FALLBACK_SQL.items():
        schema_sql.setdefault(k, v)
    schema_sql["Valve"] = store._VALVE_SQL if is_spec else store._VALVE_CATALOG_SQL
    return schema_sql


def _read_old_db_metadata(old_pcat_path: Path) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]]]:
    """从备份的旧 .pcat 中只读提取行级工程元数据与旧 Pipe 裸管记录。

    返回:
        (meta_by_key, old_pipe_rows)
        其中 meta_by_key 键为 (ScriptName, PartNumber)。
    """
    meta: dict[tuple[str, str], dict[str, Any]] = {}
    old_pipes: list[dict[str, Any]] = []
    if not old_pcat_path.is_file():
        return meta, old_pipes

    con = sqlite3.connect(f"file:{old_pcat_path.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "EngineeringItems" not in tables:
            return meta, old_pipes
        ei_cols = {r[1] for r in con.execute("PRAGMA table_info(EngineeringItems)")}

        # 读取模板映射（兼容旧库将模板拆成独立表的情况）
        tpl_map: dict[str, str] = {}
        if "ContentGeometryTemplate" not in ei_cols and "ContentGeometryTemplate" in tables:
            for tr in con.execute("SELECT PartFamilyId, ScriptName FROM ContentGeometryTemplate"):
                tpl_map[str(tr["PartFamilyId"])] = str(tr["ScriptName"])

        # 读取子端口（支持 Port+PartPort 或独立 PartPort 两种旧结构）
        ports_by_part: dict[int, list[dict[str, Any]]] = defaultdict(list)
        if "PartPort" in tables:
            pp_cols = {r[1] for r in con.execute("PRAGMA table_info(PartPort)")}
            if "Port" in tables and {"Part", "Port"} <= pp_cols:
                p_cols = {r[1] for r in con.execute("PRAGMA table_info(Port)")}
                pn_expr = "pp.Name" if "Name" in pp_cols else ("pp.PortName" if "PortName" in pp_cols else "p.PortName")
                p_nd = "p.NominalDiameter" if "NominalDiameter" in p_cols else "NULL"
                p_od = "p.MatchingPipeOd" if "MatchingPipeOd" in p_cols else "NULL"
                p_et = "p.EndType" if "EndType" in p_cols else "NULL"
                p_pc = "p.PressureClass" if "PressureClass" in p_cols else "NULL"
                p_fc = "p.Facing" if "Facing" in p_cols else "NULL"
                for pr in con.execute(
                    f"SELECT pp.Part AS PartID, {pn_expr} AS PName, {p_nd} AS ND, "
                    f"{p_od} AS OD, {p_et} AS ET, {p_pc} AS PC, {p_fc} AS FC "
                    f"FROM PartPort pp JOIN Port p ON p.PnPID = pp.Port "
                    f"ORDER BY pp.Part, PName"
                ):
                    ports_by_part[int(pr["PartID"])].append(dict(pr))
            elif "OwnerPnPID" in pp_cols:
                for pr in con.execute("SELECT * FROM PartPort ORDER BY OwnerPnPID, PortName"):
                    pd = dict(pr)
                    ports_by_part[int(pd["OwnerPnPID"])].append({
                        "PartID": int(pd["OwnerPnPID"]),
                        "PName": pd.get("PortName"),
                        "ND": pd.get("NominalDiameter"),
                        "OD": pd.get("MatchingPipeOd"),
                        "ET": pd.get("EndType"),
                        "PC": None,
                        "FC": None,
                    })

        # 连接 PnPBase 拿旧类名
        has_base = "PnPBase" in tables
        base_join = "LEFT JOIN PnPBase b ON b.PnPID = e.PnPID" if has_base else ""
        cls_sel = "b.PnPClassName AS _OldClass" if has_base else "'' AS _OldClass"
        for row in con.execute(f"SELECT e.*, {cls_sel} FROM EngineeringItems e {base_join}"):
            d = dict(row)
            pid = int(d["PnPID"])
            stem = str(d.get("ContentGeometryTemplate") or "").strip()
            if not stem and d.get("PartFamilyId") is not None:
                stem = tpl_map.get(str(d["PartFamilyId"]), "")
            pn = str(d.get("ItemCode") or d.get("PartNumber") or "").strip()
            entry = {
                "stem": stem,
                "part_number": pn,
                "old_class": str(d.get("_OldClass") or ""),
                "nominal_diameter": d.get("NominalDiameter"),
                "matching_pipe_od": d.get("MatchingPipeOd"),
                "wall_thickness": d.get("WallThickness"),
                "end_type": d.get("EndType"),
                "facing": d.get("Facing"),
                "pressure_class": d.get("PressureClass"),
                "material": d.get("Material"),
                "material_code": d.get("MaterialCode"),
                "standard": d.get("CompatibleStandard") or d.get("Standard"),
                "short_desc": d.get("ShortDescription"),
                "long_desc": d.get("PartSizeLongDesc") or d.get("LongDescription"),
                "family_long_desc": d.get("PartFamilyLongDesc"),
                "iso_type": d.get("IsoSymbolType"),
                "iso_skey": d.get("IsoSymbolSKEY"),
                "iso_def": d.get("ContentIsoSymbolDefinition"),
                "ports": ports_by_part.get(pid, []),
            }
            if stem and pn:
                meta[(stem, pn)] = entry
            if entry["old_class"] == "Pipe":
                old_pipes.append(entry)
    finally:
        con.close()
    return meta, old_pipes


def _format_cn_long_desc(row_ctx: dict[str, Any], desc_style: str | None = None) -> str:
    """按 15_cn_spec_rules_and_naming.md §3 模板格式化中文国标/化标 LongDesc。

    仅当 ``desc_style == 'cn_gb_hg'`` 时生效；缺失字段自动省略分隔符，避免出现多余 ``—`` 或双空格。
    """
    if desc_style != "cn_gb_hg":
        return ""
    pnp_class = str(row_ctx.get("pnp_class") or "").strip()
    short = str(row_ctx.get("short") or "").strip()
    mat = str(row_ctx.get("material") or "").strip()
    std = str(row_ctx.get("standard") or "").strip()
    facing = str(row_ctx.get("facing") or "").strip().upper()
    pressure = str(row_ctx.get("pressure") or "").strip()
    sch = str(row_ctx.get("schedule") or "").strip()
    series = str(row_ctx.get("series") or "").strip().upper()
    code = str(row_ctx.get("code") or row_ctx.get("item_code") or "").strip()
    length = row_ctx.get("length")
    len_str = f"L={float(length):g}" if isinstance(length, (int, float)) and length > 0 else ""
    nominals = list(row_ctx.get("nominals") or [])
    ods = list(row_ctx.get("ods") or [])
    wt = row_ctx.get("wall_thickness")
    dn1 = float(nominals[0]) if nominals and float(nominals[0] or 0) > 0 else 0.0
    dn2 = float(nominals[1]) if len(nominals) > 1 and float(nominals[1] or 0) > 0 else 0.0
    od1 = float(ods[0]) if ods and float(ods[0] or 0) > 0 else 0.0
    wt1 = float(wt) if isinstance(wt, (int, float)) and float(wt) > 0 else 0.0
    bar_match = re.search(r"(\d+(?:\.\d+)?)", pressure)
    bar = bar_match.group(1) if bar_match else ""
    is_hg = "HG" in std.upper()
    is_b = series in ("B", "II")
    stem_up = str(row_ctx.get("stem") or "").upper()
    short_text = short or pnp_class

    def _join_parts(parts: list[str]) -> str:
        return " ".join(p.strip() for p in parts if p and p.strip())

    # 1. 金属管道
    if pnp_class == "Pipe":
        dim = f"{od1:g}x{wt1:g}" if (od1 > 0 and wt1 > 0) else (f"{od1:g}" if od1 > 0 else "")
        tail = "-".join(x for x in (mat, dim, std) if x)
        return _join_parts([short_text, tail])

    # 2/3. 国标 / 化标法兰
    if pnp_class in ("Flange", "BlindFlange"):
        fl_type = ""
        for tok in ("PL", "BL", "WN", "SO", "SW", "TH", "LJ"):
            if tok in code.upper() or tok in stem_up:
                fl_type = tok
                break
        if pnp_class == "BlindFlange" and not fl_type:
            fl_type = "BL"
        if is_hg:
            dn_tok = f"{fl_type}{dn1:g}{'(B)' if is_b else ''}" if dn1 > 0 else fl_type
            spec_tok = f"{dn_tok}-{bar}" if (dn_tok and bar) else (dn_tok or bar)
            return _join_parts([short_text, std, spec_tok, facing, mat])
        dn_pn = "-".join(x for x in (f"DN{dn1:g}" if dn1 > 0 else "", f"PN{bar}" if bar else "") if x)
        return _join_parts([short_text, dn_pn, fl_type, facing, "II" if is_b else "", mat, std])

    # 5. 螺栓/螺柱
    if pnp_class in ("BoltSet", "Fastener"):
        grade = str(row_ctx.get("grade") or pressure).strip()
        base = _join_parts([short_text, std, code, grade])
        return f"{base}（配螺母及平垫圈）" if base else ""

    # 6/7. 国标 / 化标垫片
    if pnp_class == "Gasket":
        step_dn = float(row_ctx.get("gasket_hg_thick_step_dn") or 300.0)
        raw_t = row_ctx.get("thickness") or wt1
        if is_hg:
            thick = float(raw_t) if raw_t and float(raw_t) > 0 else (1.5 if dn1 <= step_dn else 3.0)
            dn_bar = "-".join(x for x in (f"{dn1:g}" if dn1 > 0 else "", bar) if x)
            return _join_parts([short_text, std, facing, dn_bar, mat, f"T={thick:g}"])
        thick = float(raw_t) if raw_t and float(raw_t) > 0 else 3.0
        dn_pn = "-".join(x for x in (f"DN{dn1:g}" if dn1 > 0 else "", f"PN{bar}" if bar else "") if x)
        return _join_parts([short_text, facing, dn_pn, std, mat, f"t={thick:g}"])

    # 8. 可曲挠橡胶接头
    if "KDTF" in code.upper() or "橡胶接头" in short_text or "挠性接头" in short_text:
        mpa = f"{float(bar) / 10.0:g}" if bar else ""
        kdtf_dim = f"{mpa}x{dn1:g}" if (mpa and dn1 > 0) else (f"{dn1:g}" if dn1 > 0 else mpa)
        tail = ";".join(x for x in (kdtf_dim, len_str, std) if x)
        return _join_parts([short_text, std if not tail else "", f"KDTF {tail}" if tail else "KDTF"])

    # 9. 常规阀门
    if pnp_class == "Valve":
        dn_tok = f"DN{dn1:g}" if dn1 > 0 else ""
        struct_std = str(row_ctx.get("struct_standard") or "").strip()
        flange_std = str(row_ctx.get("flange_standard") or "").strip()
        head = _join_parts([short_text, code, dn_tok, facing])
        semi = ";".join(x for x in (len_str, std, struct_std, flange_std) if x)
        return f"{head};{semi}" if (head and semi) else (head or semi)

    # 4. 金属管件
    if pnp_class in ("Elbow", "Tee", "Cross", "Reducer", "Cap", "Coupling", "Nipple", "Olet"):
        dn_tok = ""
        if dn1 > 0:
            dn_tok = f"DN{dn1:g}x{dn2:g}" if (dn2 > 0 and abs(dn2 - dn1) > 1e-6) else f"DN{dn1:g}"
        dash_grp = "—".join(x for x in ("II" if is_b else "", sch, mat) if x)
        return _join_parts([short_text, code, dn_tok, dash_grp, std])

    return ""


def _normalize_size_row(
    job: dict[str, Any],
    size: dict[str, Any],
    old_meta: dict[str, Any] | None,
    override: dict[str, Any],
    pressure_override: str | None = None,
    desc_style: str | None = None,
) -> dict[str, Any]:
    """合并脚本 inspect 结果与备份旧库元数据，规范化端型/口径/压力等级。"""
    sz = copy.deepcopy(size)
    stem = job["stem"]
    ports = max(1, int(job.get("ports") or 1))
    call = sz.get("call") or {}
    preset = str(sz.get("preset") or "")
    pnp_class = str(job.get("pnp_class") or "")

    # 1. 回填旧库真实工程字段
    if old_meta:
        old_nd = old_meta.get("nominal_diameter")
        old_od = old_meta.get("matching_pipe_od")
        old_wt = old_meta.get("wall_thickness")
        if old_nd is not None and float(old_nd or 0) > 0:
            sz["nominals"] = list(sz.get("nominals") or [0.0])
            sz["nominals"][0] = float(old_nd)
        if old_od is not None and float(old_od or 0) > 0:
            sz["ods"] = list(sz.get("ods") or [0.0])
            sz["ods"][0] = float(old_od)
        if old_wt is not None and float(old_wt or 0) > 0 and not sz.get("wall_thickness"):
            sz["wall_thickness"] = float(old_wt)
        if old_meta.get("facing") and not sz.get("facing"):
            sz["facing"] = str(old_meta["facing"]).strip()
        if old_meta.get("pressure_class") and not sz.get("pressure"):
            sz["pressure"] = str(old_meta["pressure_class"]).strip()
        if old_meta.get("material") and not sz.get("material"):
            sz["material"] = str(old_meta["material"]).strip()
        if old_meta.get("material_code") and not sz.get("material_code"):
            sz["material_code"] = str(old_meta["material_code"]).strip()
        if old_meta.get("standard") and not sz.get("standard"):
            sz["standard"] = str(old_meta["standard"]).strip()
        if old_meta.get("short_desc") and not sz.get("short"):
            sz["short"] = str(old_meta["short_desc"]).strip()[:255]
        if old_meta.get("long_desc"):
            sz["long"] = str(old_meta["long_desc"]).strip()[:255]
        if not sz.get("iso") and old_meta.get("iso_type"):
            iso_skey = old_meta.get("iso_skey")
            sz["iso"] = f"TYPE={old_meta['iso_type']},SKEY={iso_skey}" if iso_skey else f"TYPE={old_meta['iso_type']}"

        # 子端口 S2..S4 从旧库迁移
        old_ports = {str(p.get("PName") or "").upper(): p for p in (old_meta.get("ports") or [])}
        sz["nominals"] = list(sz.get("nominals") or [0.0] * ports)
        sz["ods"] = list(sz.get("ods") or [0.0] * ports)
        sz["ends"] = list(sz.get("ends") or ["BV"] * ports)
        while len(sz["nominals"]) < ports:
            sz["nominals"].append(sz["nominals"][0])
        while len(sz["ods"]) < ports:
            sz["ods"].append(sz["ods"][0])
        while len(sz["ends"]) < ports:
            sz["ends"].append(sz["ends"][0])
        if old_meta.get("end_type"):
            sz["ends"][0] = _normalize_end_type(old_meta["end_type"], sz["ends"][0])
        for idx in range(2, ports + 1):
            op = old_ports.get(f"S{idx}")
            if op:
                if op.get("ND") is not None and float(op["ND"] or 0) > 0:
                    sz["nominals"][idx - 1] = float(op["ND"])
                if op.get("OD") is not None and float(op["OD"] or 0) > 0:
                    sz["ods"][idx - 1] = float(op["OD"])
                if op.get("ET"):
                    sz["ends"][idx - 1] = _normalize_end_type(op["ET"], sz["ends"][0])

    # 2. 保证数组长度与端口数严格对齐
    nominals = list(sz.get("nominals") or [0.0] * ports)
    ods = list(sz.get("ods") or [0.0] * ports)
    ends = list(sz.get("ends") or ["BV"] * ports)
    while len(nominals) < ports:
        nominals.append(nominals[0] if nominals else 0.0)
    while len(ods) < ports:
        ods.append(ods[0] if ods else 0.0)
    while len(ends) < ports:
        ends.append(ends[0] if ends else "BV")

    # 3. 兜底正值 NominalDiameter / MatchingPipeOd（除 Support 外禁止 <= 0）
    is_support = pnp_class == "Support"
    m_pair = _DN_PAIR_RE.search(preset)
    m_single = _DN_SINGLE_RE.search(preset)
    if not is_support and float(nominals[0] or 0) <= 0:
        derived = None
        if m_pair:
            derived = float(m_pair.group(1))
        elif m_single:
            derived = float(m_single.group(1))
        else:
            for key in _DN_FALLBACK_KEYS:
                if key in call:
                    try:
                        fv = float(call[key])
                        if fv > 0:
                            derived = fv
                            break
                    except (TypeError, ValueError):
                        pass
        if derived:
            nominals[0] = derived
    if not is_support and float(ods[0] or 0) <= 0 and float(nominals[0] or 0) > 0:
        ods[0] = float(nominals[0])
    for idx in range(1, ports):
        if not is_support and float(nominals[idx] or 0) <= 0:
            if idx == 1 and m_pair:
                nominals[idx] = float(m_pair.group(2))
            elif float(nominals[0] or 0) > 0:
                nominals[idx] = float(nominals[0])
        if not is_support and float(ods[idx] or 0) <= 0:
            ods[idx] = float(ods[0]) if float(ods[0] or 0) > 0 else float(nominals[idx] or 0)

    # 4. 统一规范化端型 + 处理显式 override（如法兰转换接头 S1=FL, S2=GR/SW）
    ends = [_normalize_end_type(e, "Undefined_ET" if is_support else "BV") for e in ends[:ports]]
    if is_support:
        ends = ["Undefined_ET"] * ports
    end_overrides = override.get("end_types")
    if isinstance(end_overrides, list) and end_overrides:
        for i in range(min(ports, len(end_overrides))):
            ends[i] = _normalize_end_type(end_overrides[i], ends[i])
    elif override.get("end_type"):
        ends = [_normalize_end_type(override["end_type"], ends[0])] * ports

    # 若未指定端型覆盖且是 2 口普通法兰但 S1/S2 均为 FL，修正 S2 为管道连接端型
    s2_pipe_end = override.get("flange_s2_end")
    if pnp_class == "Flange" and ports == 2 and ends[0].upper() == "FL" and ends[1].upper() == "FL" and s2_pipe_end:
        ends[1] = _normalize_end_type(s2_pipe_end, "BV")

    sz["nominals"] = nominals[:ports]
    sz["ods"] = ods[:ports]
    sz["ends"] = ends[:ports]

    # 5. 压力等级覆盖与定长法兰短节处理
    if pressure_override:
        sz["pressure"] = str(pressure_override).strip()
    elif override.get("default_pressure") and not sz.get("pressure"):
        sz["pressure"] = str(override["default_pressure"]).strip()

    if override.get("fixed_length_pipe") and pnp_class == "Pipe":
        sz["use_fixed_length"] = 1
        pipe_len = None
        for k in ("L", "F", "A", "L_FACE", "H_LEN"):
            if k in call:
                try:
                    fv = float(call[k])
                    if fv > 0:
                        pipe_len = fv
                        break
                except (TypeError, ValueError):
                    pass
        if pipe_len is not None:
            sz["pipe_length"] = pipe_len
        # 定长衬塑/法兰直管段若 CSV 未显式填 WallThickness，从参数 T 提取壁厚
        if not sz.get("wall_thickness") and "T" in call:
            try:
                tv = float(call["T"])
                if tv > 0:
                    sz["wall_thickness"] = tv
            except (TypeError, ValueError):
                pass
    elif override.get("variable_length_pipe") and pnp_class == "Pipe":
        sz["use_fixed_length"] = 0
        sz["pipe_length"] = 0.0

    # 确保必填描述字段不为空；仅在 desc_style='cn_gb_hg' 且未从旧库继承人工描述时触发中文模板兜底
    sz["short"] = str(sz.get("short") or job.get("tooltip_short") or stem)[:255]
    if not sz.get("long") and desc_style == "cn_gb_hg":
        cn_long = _format_cn_long_desc(
            {
                "pnp_class": pnp_class,
                "stem": stem,
                "short": sz["short"],
                "material": sz.get("material"),
                "standard": sz.get("standard"),
                "facing": sz.get("facing"),
                "pressure": sz.get("pressure"),
                "schedule": sz.get("schedule"),
                "series": sz.get("series") or override.get("series"),
                "code": sz.get("code") or sz.get("item_code") or preset,
                "nominals": sz.get("nominals"),
                "ods": sz.get("ods"),
                "wall_thickness": sz.get("wall_thickness"),
                "thickness": sz.get("thickness"),
                "length": sz.get("pipe_length") or sz.get("length"),
                "gasket_hg_thick_step_dn": override.get("gasket_hg_thick_step_dn"),
            },
            desc_style=desc_style,
        )
        if cn_long:
            sz["long"] = cn_long[:255]
    sz["long"] = str(sz.get("long") or f"{sz['short']}, {preset}")[:255]
    sz["item_code"] = str(sz.get("item_code") or preset)[:255]
    return sz


_NATIVE_CPP_TAG_RE = re.compile(r"\s*\(Native\s+CPP\)", re.IGNORECASE)
_WT_FROM_CODE_RE = re.compile(r"[xX×](\d+(?:\.\d+)?)\s*$")


def _strip_native_cpp_tag(text: Any) -> str:
    """移除描述文本中多余的 (Native CPP) 标记。"""
    return _NATIVE_CPP_TAG_RE.sub("", str(text or "")).strip()


def _make_cpp_pipe_jobs(
    cpp_cfg: dict[str, Any],
    old_pipe_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """生成 Plant 3D 原生内置 CPP 直管族（支持旧库迁移、显式规格列表与按系列拆分家族）。"""
    end_type = _normalize_end_type(cpp_cfg.get("end_type") or "BV")
    pressure = str(cpp_cfg.get("pressure") or "PN16").strip()
    default_mat = str(cpp_cfg.get("material") or "").strip()
    default_std = str(cpp_cfg.get("standard") or "").strip()
    default_fam_desc = _strip_native_cpp_tag(cpp_cfg.get("family_long_desc") or "Seamless / Standard Pipe")
    explicit_sizes = cpp_cfg.get("explicit_sizes") or []

    # 1. 构造原始记录列表：优先 explicit_sizes，否则从旧库 Pipe 记录按模板筛选
    source_rows: list[dict[str, Any]] = []
    if explicit_sizes:
        prefix = str(cpp_cfg.get("item_code_prefix") or "PIPE").strip()
        for item in explicit_sizes:
            if isinstance(item, dict):
                nd = float(item["nd"])
                od = float(item.get("od", nd))
                wt = float(item["wt"]) if item.get("wt") is not None else None
                pn = str(item.get("item_code") or f"{prefix}_DN{nd:g}").strip()
                sch = str(item.get("schedule") or "").strip()
                pc = str(item.get("pressure") or pressure).strip()
            else:
                nd = float(item[0])
                od = float(item[1]) if len(item) > 1 else nd
                wt = float(item[2]) if len(item) > 2 and item[2] is not None else None
                pn = f"{prefix}_DN{nd:g}"
                sch = ""
                pc = pressure
            source_rows.append({
                "stem": "CPP",
                "part_number": pn,
                "nominal_diameter": nd,
                "matching_pipe_od": od,
                "wall_thickness": wt,
                "pressure_class": pc,
                "schedule": sch,
                "facing": "",
                "material": default_mat,
                "material_code": str(cpp_cfg.get("material_code") or "").strip(),
                "standard": default_std,
                "short_desc": default_fam_desc,
                "long_desc": f"{default_fam_desc} DN{nd:g} OD{od:g}" + (f"x{wt:g}" if wt else ""),
            })
    else:
        templates = set(cpp_cfg.get("from_old_templates") or ())
        source_rows = [
            r for r in old_pipe_rows
            if (not templates or r.get("stem") in templates)
            and float(r.get("matching_pipe_od") or r.get("nominal_diameter") or 0) > 0
        ]

    if not source_rows:
        return []

    # 2. 支持 series_groups 将多壁厚/多系列直管拆为独立 PartFamilyId（消除同族重复 DN）
    series_groups = cpp_cfg.get("series_groups") or []
    grouped: list[tuple[str, str, str, list[dict[str, Any]]]] = []
    if series_groups:
        buckets: list[list[dict[str, Any]]] = [[] for _ in series_groups]
        unmatched: list[dict[str, Any]] = []
        for r in source_rows:
            pn = str(r.get("part_number") or "")
            old_st = str(r.get("stem") or "")
            placed = False
            for idx, sg in enumerate(series_groups):
                token = str(sg.get("match") or "")
                regex = sg.get("match_regex")
                if (regex and re.search(regex, pn)) or (token and (token in pn or token in old_st)):
                    buckets[idx].append(r)
                    placed = True
                    break
            if not placed:
                unmatched.append(r)
        for sg, b_rows in zip(series_groups, buckets):
            if b_rows:
                tag = str(sg.get("schedule") or sg.get("match") or "DEFAULT").strip()
                sch = str(sg.get("schedule") or "").strip()
                fdesc = _strip_native_cpp_tag(sg.get("family_long_desc") or f"{default_fam_desc} {tag}")
                grouped.append((tag, sch, fdesc, b_rows))
        if unmatched:
            grouped.append(("DEFAULT", "", default_fam_desc, unmatched))
    else:
        grouped.append(("", str(cpp_cfg.get("schedule") or "").strip(), default_fam_desc, source_rows))

    jobs: list[dict[str, Any]] = []
    for series_tag, sch, fam_desc, bucket_rows in grouped:
        sizes: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, float, float]] = set()
        for r in bucket_rows:
            pn = str(r.get("part_number") or "").strip()
            nd = float(r.get("nominal_diameter") or r.get("matching_pipe_od") or 0)
            od = float(r.get("matching_pipe_od") or nd)
            wt = float(r["wall_thickness"]) if r.get("wall_thickness") else None
            # 旧库缺少 WallThickness 时，从 ItemCode 末尾 x壁厚（如 PP-R-S2.5-20x3.4）自动提取
            if wt is None and pn:
                m_wt = _WT_FROM_CODE_RE.search(pn)
                if m_wt:
                    wt_val = float(m_wt.group(1))
                    if 0 < wt_val < od * 0.5:
                        wt = wt_val
            key = (pn, round(nd, 3), round(od, 3))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            short_clean = _strip_native_cpp_tag(r.get("short_desc") or fam_desc)
            if not short_clean or short_clean == default_fam_desc:
                short_clean = fam_desc
            long_clean = _strip_native_cpp_tag(r.get("long_desc") or f"{fam_desc} DN{nd:g} OD{od:g}")
            sizes.append({
                "preset": pn or f"PIPE_DN{nd:g}_OD{od:g}",
                "call": {"D": od},
                "param_def": f"D={od:g},L=-1,OF=-1",
                "nominals": [nd, nd],
                "ods": [od, od],
                "ends": [end_type, end_type],
                "short": short_clean[:255],
                "long": long_clean[:255],
                "item_code": (pn or f"CPP_DN{nd:g}")[:255],
                "material": str(r.get("material") or default_mat)[:255],
                "material_code": str(r.get("material_code") or "").strip(),
                "standard": str(r.get("standard") or default_std)[:255],
                "design_std": "",
                "design_pressure_factor": None,
                "flange_std": "",
                "gasket_std": "",
                "manufacturer": "",
                # 直管 IsoSymbol 统一固定为 TYPE=PIPE（禁止误写 SKEY=PL）
                "iso": "TYPE=PIPE",
                "subtype": "",
                "pressure": str(r.get("pressure_class") or pressure).strip(),
                "facing": str(r.get("facing") or "").strip(),
                "schedule": str(r.get("schedule") or sch).strip(),
                "weight": None,
                "weight_unit": "",
                "flange_thickness": None,
                "wall_thickness": wt,
                "engagement_length": 0.0,
                "component_designation": None,
                "pipe_length": 0.0,
                "use_fixed_length": 0,
            })
        if sizes:
            jobs.append({
                "stem": "CPP",
                "family_key": f"CPP:{series_tag}" if series_tag else "CPP",
                "group": "Pipe",
                "pnp_class": "Pipe",
                "chain": ["PipeRunComponent", "Pipe"],
                "category": "Pipe",
                "ports": 2,
                "params": [],
                "tooltip": fam_desc[:255],
                "tooltip_short": fam_desc[:255],
                "tooltip_long": fam_desc[:255],
                "sizes": sizes,
                "is_cpp_pipe": True,
            })
    return jobs


def _load_job_with_overrides(
    py_path: Path,
    script_override: dict[str, Any],
    old_meta_map: dict[tuple[str, str], dict[str, Any]],
    default_pressure: str | None,
    flange_s2_end: str | None,
    desc_style: str | None = None,
) -> dict[str, Any]:
    """解析单个自定义脚本与其 CSV，并应用配置映射与旧库元数据迁移。"""
    job = inspect_script(str(py_path), auto_generate_sizes=False)
    stem = job["stem"]
    # 若脚本最初因未知 Group（如 Special）被 inspect_script 跳过加载 CSV 规格表，则按覆写后的真实 PnP 类重新加载
    if not job.get("sizes") and script_override.get("pnp_class"):
        from plant3d_manifold.catalog import model as _cat_model
        raw_class = str(script_override["pnp_class"])
        raw_group = str(script_override.get("group") or raw_class)
        # 临时映射 Special 类规则并复用 inspect_script 完整解析 CSV
        _orig_group_rules = _cat_model._GROUPS
        try:
            if raw_group not in _orig_group_rules:
                _cat_model._GROUPS[raw_group] = {
                    "domain": str(script_override.get("domain") or "piping"),
                    "pnp_class": raw_class,
                    "image": str(script_override.get("image") or raw_class),
                    "chain": list(script_override.get("chain") or ["PipeRunComponent", raw_class]),
                    "category": str(script_override.get("category") or "Fittings"),
                    "end": str(script_override.get("end_type") or "FL"),
                    "iso": str(script_override.get("iso") or "TYPE=MISC-COMPONENT,SKEY=DRRG"),
                }
            # 构造临时解析文本替换 @activate 中的 Group="..."
            src_text = py_path.read_text(encoding="utf-8-sig")
            patched = re.sub(
                r'(@activate\s*\([^)]*?\bGroup\s*=\s*["\'])([^"\']+)(["\'])',
                rf'\g<1>{raw_group}\g<3>',
                src_text,
                count=1,
            )
            # 通过同目录旁路读取 CSV：直接调用 model 内部逻辑或临时覆写
            import tempfile
            csv_src = py_path.with_suffix(".csv")
            with tempfile.TemporaryDirectory() as td:
                tmp_py = Path(td) / py_path.name
                tmp_py.write_text(patched, encoding="utf-8")
                if csv_src.is_file():
                    shutil.copy2(csv_src, Path(td) / csv_src.name)
                job = inspect_script(str(tmp_py), auto_generate_sizes=False)
                job["path"] = str(py_path)
                job["csv_path"] = str(csv_src)
        finally:
            if raw_group not in _cat_model._GROUPS:
                pass
            elif raw_group in _orig_group_rules and script_override.get("pnp_class") == raw_group:
                # 恢复全局表避免污染其他脚本
                _cat_model._GROUPS.pop(raw_group, None)
    # 处理 Special 等未映射到具体 PnP 类的脚本
    if script_override.get("pnp_class"):
        job["pnp_class"] = str(script_override["pnp_class"])
    if script_override.get("chain"):
        job["chain"] = list(script_override["chain"])
    if script_override.get("category"):
        job["category"] = str(script_override["category"])
    if script_override.get("group"):
        job["group"] = str(script_override["group"])
    if script_override.get("ports"):
        job["ports"] = int(script_override["ports"])
    if not job.get("pnp_class") or not job.get("chain"):
        raise RuntimeError(
            f"脚本 {stem} 未能解析有效的 PnPClassName/chain (group={job.get('group')!r})，"
            "请在配置 script_overrides 中显式指定 pnp_class/chain/category。"
        )
    if job["pnp_class"] == "Support":
        job["category"] = script_override.get("category") or "Supports"

    merged_override = dict(script_override)
    if default_pressure and "default_pressure" not in merged_override:
        merged_override["default_pressure"] = default_pressure
    if flange_s2_end and "flange_s2_end" not in merged_override:
        merged_override["flange_s2_end"] = flange_s2_end

    # 为法兰端脚本补充 S1=FL 后的 S2 端型规则（例如沟槽转换法兰 S1=FL, S2=GR）
    new_sizes = []
    for sz in job.get("sizes") or []:
        pn = str(sz.get("item_code") or sz.get("preset") or "").strip()
        old_m = old_meta_map.get((stem, pn))
        new_sizes.append(_normalize_size_row(job, sz, old_m, merged_override, desc_style=desc_style))
    job["sizes"] = new_sizes
    return job


def _filter_job_for_spec(job: dict[str, Any], spec_cfg: dict[str, Any]) -> dict[str, Any] | None:
    """按等级库配置筛选尺寸行（支持按压力等级匹配与非压力分档件透传）。"""
    rating = str(spec_cfg.get("pressure_filter") or "").strip()
    target_pressure = str(spec_cfg.get("assign_pressure") or rating).strip()
    only_when_matched = set(spec_cfg.get("filter_templates") or ())
    filter_all = bool(spec_cfg.get("filter_all_by_pressure", False))
    force_include = set(spec_cfg.get("include_templates") or ())
    exclude = set(spec_cfg.get("exclude_templates") or ())

    stem = job["stem"]
    if stem in exclude:
        return None
    if force_include and stem not in force_include:
        return None

    new_job = copy.deepcopy(job)
    sizes = list(new_job.get("sizes") or [])
    if rating and (filter_all or stem in only_when_matched):
        r_up = rating.upper()
        matched = [
            s for s in sizes
            if str(s.get("pressure") or "").strip().upper() == r_up
        ]
        if matched:
            sizes = matched
        elif filter_all:
            return None
        # 若某非压力分档模板（如卡箍）未填写任何压力等级，则保留并赋予目标压力等级
        elif any(str(s.get("pressure") or "").strip() for s in sizes):
            return None

    if target_pressure:
        for s in sizes:
            if not str(s.get("pressure") or "").strip() or (stem not in only_when_matched and not filter_all):
                s["pressure"] = target_pressure
    new_job["sizes"] = sizes
    return new_job if sizes else None


def _finalize_db(con: sqlite3.Connection, name: str, description: str, is_spec: bool) -> dict[str, Any]:
    """补齐元数据、阀门执行机构字段、法兰端口/紧固件、全套 _PNP 视图并执行 integrity_check。"""
    con.execute(
        "UPDATE RepositoryDescriptor SET Name=?, Description=?",
        (name, description[:255] if description else f"P3dPyPad {'spec' if is_spec else 'catalog'} {name}"),
    )
    store.clear_custom_designations(con)
    store.backfill_valve_actuator_fields(con)
    store.normalize_flange_ports_and_autoflange(con, name, is_spec=is_spec)
    fastener_info = {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}
    if is_spec:
        fastener_info = store.seed_flange_fasteners(con, name, is_spec=True)

    # 强制补齐所有出现在 PnPBase 的类视图及基础系统视图
    classes = [
        r[0]
        for r in con.execute("SELECT DISTINCT PnPClassName FROM PnPBase WHERE PnPClassName IS NOT NULL").fetchall()
        if r[0] and r[0] != "RepositoryDescriptor"
    ]
    for cls_name in classes + ["Port", "PartPort", "PipeRunComponent", "EngineeringItems"]:
        if store._table_exists(con, cls_name):
            store._ensure_pnp_view(con, cls_name, force_recreate=False)

    # 兼容极少数原厂母本缺 RepositoryDescriptor_PNP / PnPBase_PNP 的情况
    if not store._view_exists(con, "PnPBase_PNP"):
        con.execute('CREATE VIEW "PnPBase_PNP" AS SELECT * FROM "PnPBase"')
    if not store._view_exists(con, "RepositoryDescriptor_PNP"):
        con.execute(
            'CREATE VIEW "RepositoryDescriptor_PNP" AS '
            'SELECT "PnPBase_PNP".*, "RepositoryDescriptor"."Name" "Name", '
            '"RepositoryDescriptor"."RepositoryID" "RepositoryID", '
            '"RepositoryDescriptor"."Description" "Description", '
            '"RepositoryDescriptor"."Type" "Type", '
            '"RepositoryDescriptor"."ContentType" "ContentType", '
            '"RepositoryDescriptor"."Version" "Version" '
            'FROM "RepositoryDescriptor", "PnPBase_PNP" '
            'WHERE "PnPBase_PNP"."PnPID" = "RepositoryDescriptor"."PnPID"'
        )

    con.execute("COMMIT")
    try:
        con.execute("VACUUM")
    except sqlite3.Error:
        pass
    chk = con.execute("PRAGMA integrity_check").fetchone()[0]
    if chk != "ok":
        raise RuntimeError(f"PRAGMA integrity_check 失败 ({name}): {chk}")

    part_rows = con.execute(
        "SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID "
        "WHERE NOT (b.PnPClassName IN ('Gasket', 'BoltSet') AND e.PartCategory = 'Fasteners')"
    ).fetchone()[0]
    fastener_rows = con.execute(
        "SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID "
        "WHERE b.PnPClassName IN ('Gasket', 'BoltSet') AND e.PartCategory = 'Fasteners'"
    ).fetchone()[0]
    total_rows = con.execute("SELECT COUNT(*) FROM EngineeringItems").fetchone()[0]
    fams = con.execute("SELECT COUNT(DISTINCT PartFamilyId) FROM EngineeringItems").fetchone()[0]
    tmpls = con.execute(
        "SELECT COUNT(DISTINCT ContentGeometryTemplate) FROM EngineeringItems "
        "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != ''"
    ).fetchone()[0]
    return {
        "rows": total_rows,
        "part_rows": part_rows,
        "fastener_rows": fastener_rows,
        "families": fams,
        "templates": tmpls,
        "fasteners_seeded": fastener_info,
    }


def _write_db(
    dest: Path,
    donor: str,
    schema_sql: dict[str, str],
    name: str,
    description: str,
    is_spec: bool,
    entries: list[dict[str, Any]],
) -> dict[str, Any]:
    """克隆原厂母本并写入元件库或等级库。"""
    if dest.exists():
        dest.unlink()
    con = store._ensure_database(
        str(dest),
        donor,
        name,
        store.SPEC_TYPE if is_spec else store.CATALOG_TYPE,
        "Standard",
        "spec" if is_spec else "catalog",
        append=False,
    )
    try:
        con.execute("BEGIN IMMEDIATE")
        alloc = store._IdAllocator(con)
        for entry in entries:
            job = entry["job"]
            store._ensure_chain(con, job["chain"], schema_sql)
            fam_uuid = entry["family_uuid"]
            cat_fam_uuid = entry.get("catalog_family_uuid")
            cat_id = entry.get("catalog_id") or name
            ns = entry["id_namespace"]
            for sz in job["sizes"]:
                part_id = alloc.next_base()
                size_uuid = stable_uuid(f"{ns}:size:{job['stem']}:{sz['preset']}")
                store._insert_part(
                    con, job, sz, part_id, fam_uuid, size_uuid, cat_fam_uuid, is_spec, cat_id,
                )
                if job["ports"] <= 1:
                    continue
                for port_idx in range(2, job["ports"] + 1):
                    port_id = alloc.next_base()
                    rel_id = alloc.next_rel()
                    port_uuid = stable_uuid(f"{ns}:port:{job['stem']}:{sz['preset']}:S{port_idx}")
                    store._insert_port(con, job, sz, part_id, port_id, rel_id, port_idx, port_uuid)
        alloc.flush(con)
        return _finalize_db(con, name, description, is_spec=is_spec)
    except Exception:
        try:
            con.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        con.close()


def _generate_thumbnails(
    pcat_path: Path,
    cpak_dir: Path,
    script_path_by_stem: dict[str, Path],
) -> int:
    """按 <CatalogStem>/{32,64,200,640}/<PnPClassName>_<uuid_le>_<size>.png 生成全覆盖缩略图。"""
    thumb_root = cpak_dir / pcat_path.stem
    if thumb_root.exists():
        shutil.rmtree(thumb_root)
    for sz in THUMB_SIZES:
        (thumb_root / str(sz)).mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(str(pcat_path))
    try:
        families = con.execute(
            "SELECT DISTINCT e.PartFamilyId, b.PnPClassName, e.ContentGeometryTemplate "
            "FROM EngineeringItems e JOIN PnPBase b ON e.PnPID = b.PnPID"
        ).fetchall()
    finally:
        con.close()

    # 为原生 CPP 直管准备兜底图标（优先使用仓库主库 Pipe_*_sz.png，其次用本库任一 PNG）
    repo_pipe_dir = REPO_ROOT / "pyscripts" / "_libs" / "P3dPyPad Pipes and Fittings Catalog"
    any_src_dir = next((p.parent for p in script_path_by_stem.values() if p.is_file()), None)

    copied = 0
    for pfid, pnp_class, stem in families:
        guid = str(uuid.UUID(bytes_le=pfid))
        py_path = script_path_by_stem.get(str(stem or ""))
        src_dir = py_path.parent if py_path else None
        for sz in THUMB_SIZES:
            dst = thumb_root / str(sz) / f"{pnp_class}_{guid}_{sz}.png"
            src = None
            if src_dir:
                for cand_sz in (sz, 200, 640, 64, 32):
                    cand = src_dir / f"{stem}_{cand_sz}.png"
                    if cand.is_file():
                        src = cand
                        break
            if src is None and str(stem or "").upper() == "CPP":
                for cand_sz in (sz, 200, 640, 64, 32):
                    cdir = repo_pipe_dir / str(cand_sz)
                    if cdir.is_dir():
                        hits = sorted(cdir.glob(f"Pipe_*_{cand_sz}.png"))
                        if hits:
                            src = hits[0]
                            break
            if src is None and any_src_dir:
                for cand_sz in (sz, 200, 640, 64, 32):
                    hits = sorted(any_src_dir.glob(f"*_{cand_sz}.png"))
                    if hits:
                        src = hits[0]
                        break
            if src is None:
                raise FileNotFoundError(f"缺少缩略图源文件: {pcat_path.stem}/{stem}_{sz}.png")
            shutil.copy2(src, dst)
            copied += 1
    return copied


def _priority_sort_key(
    pnp_class: str,
    dn: float,
    rec: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[Any, ...]:
    """按 15_cn_spec_rules_and_naming.md §5 策略计算 PartUsePriorities 排序键（越小越优先）。"""
    pipe_welded_min_dn = float(policy.get("pipe_welded_min_dn", 250))
    flange_wn_only_min_dn = float(policy.get("flange_wn_only_min_dn", 600))
    elbow_prefer = str(policy.get("elbow_prefer") or "LR").upper()
    prefer_equal = bool(policy.get("prefer_equal_over_reducing", True))
    prefer_conc = bool(policy.get("prefer_concentric_over_eccentric", True))

    text = " ".join(
        str(rec.get(k) or "")
        for k in ("family_name", "short_desc", "standard", "template", "item_code", "end_type")
    )
    text_up = text.upper()
    is_welded = ("3091" in text_up) or ("13401" in text_up) or ("焊" in text and "无缝" not in text) or text_up.startswith("W")
    is_seamless = ("8163" in text_up) or ("12459" in text_up) or ("无缝" in text)

    if pnp_class == "Pipe":
        if dn >= pipe_welded_min_dn:
            tier = 0 if is_welded else (1 if is_seamless else 2)
        else:
            tier = 0 if is_seamless else (1 if is_welded else 2)
        return (tier, str(rec.get("family_name") or ""))

    if pnp_class == "Elbow":
        if dn >= pipe_welded_min_dn:
            weld_tier = 0 if is_welded else (1 if is_seamless else 2)
        else:
            weld_tier = 0 if is_seamless else (1 if is_welded else 2)
        is_45 = ("45" in text_up) or ("45°" in text)
        is_sr = ("90E(S)" in text_up) or ("_SR" in text_up) or ("短半径" in text) or (" SR" in text_up)
        if is_45:
            rad_tier = 2
        elif elbow_prefer == "SR":
            rad_tier = 0 if is_sr else 1
        else:
            rad_tier = 1 if is_sr else 0
        return (weld_tier, rad_tier, str(rec.get("family_name") or ""))

    if pnp_class == "Flange":
        is_bf = ("蝶阀" in text) or ("BUTTERFLY" in text_up)
        is_pl = ("PL" in text_up) or ("板式平焊" in text) or ("平焊" in text and "带颈对焊" not in text)
        is_wn = ("WN" in text_up) or ("带颈对焊" in text) or ("对焊法兰" in text)
        if dn > flange_wn_only_min_dn:
            if is_wn and not is_bf:
                tier = 0
            elif is_wn and is_bf:
                tier = 1
            elif is_pl and not is_bf:
                tier = 2
            else:
                tier = 3
        else:
            if is_pl and not is_bf:
                tier = 0
            elif is_pl and is_bf:
                tier = 1
            elif is_wn and not is_bf:
                tier = 2
            else:
                tier = 3
        return (tier, str(rec.get("family_name") or ""))

    if pnp_class == "Tee":
        if prefer_equal:
            nd2 = rec.get("nd2")
            is_red = (nd2 is not None and float(nd2) > 0 and abs(float(nd2) - dn) > 1e-6) or ("异径" in text) or ("T(R)" in text_up) or ("RED" in text_up)
            tier = 1 if is_red else 0
            return (tier, str(rec.get("family_name") or ""))
        return (0, str(rec.get("family_name") or ""))

    if pnp_class == "Reducer":
        if prefer_conc:
            is_ecc = ("偏心" in text) or ("ECC" in text_up) or ("R(E)" in text_up)
            is_conc = ("同心" in text) or ("CONC" in text_up) or ("R(C)" in text_up)
            tier = 0 if is_conc else (2 if is_ecc else 1)
            return (tier, str(rec.get("family_name") or ""))
        return (0, str(rec.get("family_name") or ""))

    return (0, str(rec.get("family_name") or ""))


def _update_pspx_priorities(pspc_path: Path, pspx_path: Path, policy: dict[str, Any]) -> None:
    """按策略重排 .pspx 内 content/PartUsePriorities.xml（保持原厂 XML 节点结构与其余 OPC 条目不变）。"""
    con = sqlite3.connect(str(pspc_path))
    con.row_factory = sqlite3.Row
    try:
        # 收集每个 (PnPClassName, NominalDiameter) 下参与竞争的零件族
        groups: dict[tuple[str, float], dict[str, dict[str, Any]]] = defaultdict(dict)
        units_by_key: dict[tuple[str, float], str] = {}
        # 尝试读取 S2 端口 ND 以便区分等径/异径三通
        s2_nd_by_part: dict[int, float] = {}
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if {"PartPort", "Port"}.issubset(tables):
            for pr in con.execute(
                "SELECT pp.Part, p.NominalDiameter FROM PartPort pp "
                "JOIN Port p ON p.PnPID = pp.Port WHERE UPPER(p.PortName) IN ('S2','S3')"
            ):
                if pr[0] is not None and pr[1] is not None:
                    s2_nd_by_part[int(pr[0])] = float(pr[1])

        rows = con.execute(
            "SELECT b.PnPClassName, e.PnPID, e.PartFamilyId, e.PartFamilyLongDesc, "
            "e.ShortDescription, e.CompatibleStandard, e.ContentGeometryTemplate, "
            "e.ItemCode, e.EndType, e.NominalDiameter, e.NominalUnit "
            "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID "
            "WHERE e.NominalDiameter IS NOT NULL AND e.NominalDiameter > 0 "
            "AND e.PartFamilyId IS NOT NULL"
        ).fetchall()
        for r in rows:
            pnp_class = str(r["PnPClassName"] or "").strip()
            dn = round(float(r["NominalDiameter"]), 4)
            raw_fid = r["PartFamilyId"]
            fid_str = str(uuid.UUID(bytes_le=raw_fid)) if isinstance(raw_fid, (bytes, bytearray)) and len(raw_fid) == 16 else str(raw_fid)
            fam_name = str(r["PartFamilyLongDesc"] or r["ShortDescription"] or r["ContentGeometryTemplate"] or fid_str).strip()
            key = (pnp_class, dn)
            units_by_key.setdefault(key, str(r["NominalUnit"] or "mm").strip() or "mm")
            if fid_str not in groups[key]:
                groups[key][fid_str] = {
                    "family_id": fid_str,
                    "family_name": fam_name,
                    "short_desc": r["ShortDescription"],
                    "standard": r["CompatibleStandard"],
                    "template": r["ContentGeometryTemplate"],
                    "item_code": r["ItemCode"],
                    "end_type": r["EndType"],
                    "nd2": s2_nd_by_part.get(int(r["PnPID"])),
                }
    finally:
        con.close()

    conflict_keys = sorted(k for k, fams in groups.items() if len(fams) >= 2)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        '  <PartUsePriorites>',
    ]
    for key in conflict_keys:
        pnp_class, dn = key
        unit = units_by_key.get(key, "mm")
        ordered = sorted(
            groups[key].values(),
            key=lambda rec: _priority_sort_key(pnp_class, dn, rec, policy),
        )
        lines.append("    <PartTypeUsePriority>")
        lines.append(f"      <PartType>{_xml_escape(pnp_class)}</PartType>")
        lines.append(f'      <ND Units="{_xml_escape(unit)}" Value="{dn:g}" />')
        lines.append("      <IsResolved>true</IsResolved>")
        lines.append("      <PartFamilyUseOrder>")
        for rec in ordered:
            fname_esc = _xml_escape(rec["family_name"], {'"': "&quot;"})
            fid_esc = _xml_escape(rec["family_id"], {'"': "&quot;"})
            pt_esc = _xml_escape(pnp_class, {'"': "&quot;"})
            lines.append(
                f'        <PartFamilyName PartType="{pt_esc}" PartFamilyName="{fname_esc}" PartFamilyId="{fid_esc}" />'
            )
        lines.append("      </PartFamilyUseOrder>")
        lines.append("    </PartTypeUsePriority>")
    lines.append("  </PartUsePriorites>")
    lines.append("</SpecificationPartUsePriorities>")
    xml_bytes = ("\r\n".join(lines) + "\r\n").encode("utf-8")

    # 仅替换 content/PartUsePriorities.xml，其余 OPC ZIP 条目原样保留
    target_entry = "content/PartUsePriorities.xml"
    tmp_path = pspx_path.with_suffix(pspx_path.suffix + ".tmp")
    with zipfile.ZipFile(pspx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        found = False
        for info in zin.infolist():
            if info.filename == target_entry:
                zout.writestr(info, xml_bytes)
                found = True
            else:
                zout.writestr(info, zin.read(info.filename))
        if not found:
            zout.writestr(target_entry, xml_bytes)
    tmp_path.replace(pspx_path)


def _write_pspx_with_branchtable(
    pspx_path: Path,
    pspx_donor: str,
    pspc_name: str,
    priority_policy: dict[str, Any] | None = None,
) -> None:
    """克隆原厂 .pspx 生成标准 OPC ZIP，并基于实际 .pspc 生成真实支管表 XML（可选写入优先级策略）。"""
    store._write_pspx(str(pspx_path), pspx_donor, pspc_name)
    pspc_path = pspx_path.parent / pspc_name
    if pspc_path.is_file():
        branchtable.update_pspx_branchtable(str(pspc_path), str(pspx_path))
        if priority_policy:
            _update_pspx_priorities(pspc_path, pspx_path, priority_policy)


def _update_manifest_file(
    manifests_dir: Path | None,
    name: str,
    payload: dict[str, Any],
) -> None:
    if not manifests_dir or not manifests_dir.is_dir():
        return
    mf_path = manifests_dir / f"{name}.manifest.json"
    mf_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _rebuild_single_library(
    cpak_dir: Path,
    donors: dict[str, str],
    schema_cat: dict[str, str],
    schema_spec: dict[str, str],
    lib_cfg: dict[str, Any],
    migrate_dir: Path | None,
    manifests_dir: Path | None,
) -> dict[str, Any]:
    """按单个元件库配置重建其 .pcat、缩略图以及全部关联 .pspc/.pspx。"""
    folder_name = lib_cfg["scripts_folder"]
    cat_name = lib_cfg["catalog_name"]
    cat_desc = lib_cfg.get("catalog_description") or f"{cat_name} (元件库)"
    script_dir = cpak_dir / "CustomScripts" / folder_name
    if not script_dir.is_dir():
        raise FileNotFoundError(f"找不到脚本目录: {script_dir}")

    # 只读提取备份旧库元数据（如提供）
    old_meta_map: dict[tuple[str, str], dict[str, Any]] = {}
    old_pipe_rows: list[dict[str, Any]] = []
    if migrate_dir:
        old_pcat = migrate_dir / f"{cat_name}.pcat"
        if old_pcat.is_file():
            old_meta_map, old_pipe_rows = _read_old_db_metadata(old_pcat)

    overrides = lib_cfg.get("script_overrides") or {}
    default_pressure = lib_cfg.get("default_pressure")
    flange_s2_end = lib_cfg.get("flange_s2_end")
    lib_desc_style = lib_cfg.get("desc_style")

    jobs: list[dict[str, Any]] = []
    script_path_by_stem: dict[str, Path] = {}
    for py_path in sorted(script_dir.glob("*.py")):
        if py_path.stem.startswith("_"):
            continue
        ov = overrides.get(py_path.stem) or {}
        job = _load_job_with_overrides(
            py_path, ov, old_meta_map, default_pressure, flange_s2_end, desc_style=lib_desc_style,
        )
        jobs.append(job)
        script_path_by_stem[job["stem"]] = py_path

    # 可选：生成原生 CPP 直管族（支持 cpp_pipe 单字典或 cpp_pipes 列表，支持按系列拆分家族）
    cpp_cfgs: list[dict[str, Any]] = []
    if isinstance(lib_cfg.get("cpp_pipe"), dict):
        cpp_cfgs.append(lib_cfg["cpp_pipe"])
    if isinstance(lib_cfg.get("cpp_pipes"), list):
        cpp_cfgs.extend(c for c in lib_cfg["cpp_pipes"] if isinstance(c, dict))
    for c_cfg in cpp_cfgs:
        jobs.extend(_make_cpp_pipe_jobs(c_cfg, old_pipe_rows))

    if not jobs:
        raise RuntimeError(f"目录 {script_dir} 未发现任何可用脚本")

    # 构建元件库条目并记录家族 UUID 映射（使用 family_key 区分同为 CPP 的多个直管系列）
    cat_entries: list[dict[str, Any]] = []
    cat_fam_by_key: dict[str, uuid.UUID] = {}
    for job in jobs:
        fkey = str(job.get("family_key") or job["stem"])
        fam_uuid = stable_uuid(f"catalog:{cat_name}:{fkey}")
        cat_fam_by_key[fkey] = fam_uuid
        cat_entries.append({
            "job": job,
            "family_uuid": fam_uuid,
            "catalog_family_uuid": None,
            "catalog_id": cat_name,
            "id_namespace": f"cat:{cat_name}:{fkey}" if fkey != job["stem"] else f"cat:{cat_name}",
        })

    pcat_path = cpak_dir / f"{cat_name}.pcat"
    cat_stats = _write_db(
        pcat_path, donors["catalog_donor"], schema_cat, cat_name, cat_desc, False, cat_entries,
    )
    thumb_count = _generate_thumbnails(pcat_path, cpak_dir, script_path_by_stem)
    cat_stats["thumbnails"] = thumb_count
    cat_stats["sha256"] = _sha256(pcat_path)

    _update_manifest_file(
        manifests_dir,
        cat_name,
        {
            "name": cat_name,
            "kind": "catalog",
            "file": pcat_path.name,
            "sha256": cat_stats["sha256"],
            "scripts_count": len(script_path_by_stem),
            "templates_count": cat_stats["templates"],
            "families_count": cat_stats["families"],
            "total_spec_rows": cat_stats["part_rows"],
            "thumbnails_count": thumb_count,
            "schema_donor": Path(donors["catalog_donor"]).name,
            "rebuilt_at": dt.datetime.now().isoformat(timespec="seconds"),
        },
    )

    spec_results: dict[str, Any] = {}
    for spec_cfg in lib_cfg.get("specs") or []:
        spec_name = spec_cfg["spec_name"]
        spec_desc = spec_cfg.get("spec_description") or f"{spec_name} (等级库)"
        spec_entries: list[dict[str, Any]] = []
        for job in jobs:
            fjob = _filter_job_for_spec(job, spec_cfg)
            if not fjob:
                continue
            fkey = str(fjob.get("family_key") or fjob["stem"])
            spec_fam_uuid = stable_uuid(f"spec:{spec_name}:{fkey}")
            spec_entries.append({
                "job": fjob,
                "family_uuid": spec_fam_uuid,
                "catalog_family_uuid": cat_fam_by_key[fkey],
                "catalog_id": cat_name,
                "id_namespace": f"spec:{spec_name}:{fkey}" if fkey != fjob["stem"] else f"spec:{spec_name}",
            })
        if not spec_entries:
            raise RuntimeError(f"等级库 {spec_name} 筛选后为空")

        pspc_path = cpak_dir / f"{spec_name}.pspc"
        pspx_path = cpak_dir / f"{spec_name}.pspx"
        s_stats = _write_db(
            pspc_path, donors["spec_donor"], schema_spec, spec_name, spec_desc, True, spec_entries,
        )
        _write_pspx_with_branchtable(
            pspx_path,
            donors["pspx_donor"],
            pspc_path.name,
            priority_policy=spec_cfg.get("priority_policy"),
        )
        s_stats["pspc_sha256"] = _sha256(pspc_path)
        s_stats["pspx_sha256"] = _sha256(pspx_path)
        s_stats["catalog_id"] = cat_name
        spec_results[spec_name] = s_stats

        _update_manifest_file(
            manifests_dir,
            spec_name,
            {
                "name": spec_name,
                "kind": "spec",
                "catalog_id": cat_name,
                "pspc_file": pspc_path.name,
                "pspc_sha256": s_stats["pspc_sha256"],
                "pspx_file": pspx_path.name,
                "pspx_sha256": s_stats["pspx_sha256"],
                "templates_count": s_stats["templates"],
                "families_count": s_stats["families"],
                "part_rows": s_stats["part_rows"],
                "fastener_rows": s_stats["fastener_rows"],
                "total_rows": s_stats["rows"],
                "fasteners_seeded": s_stats["fasteners_seeded"],
                "schema_donor": Path(donors["spec_donor"]).name,
                "rebuilt_at": dt.datetime.now().isoformat(timespec="seconds"),
            },
        )

    return {"catalog": cat_stats, "specs": spec_results}


def _backup_existing_libs(cpak_dir: Path, backup_dir: Path) -> None:
    """将目标 CPak Common 目录中现有的库文件与缩略图目录完整备份。"""
    backup_dir.mkdir(parents=True, exist_ok=True)
    for item in sorted(cpak_dir.iterdir()):
        if item.is_file() and item.suffix.lower() in {".pcat", ".acat", ".pspc", ".pspx"}:
            shutil.copy2(item, backup_dir / item.name)
        elif item.is_dir() and item.name not in {"CustomScripts", "equipment"}:
            dst = backup_dir / item.name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(item, dst)


def audit_package_scripts_and_layout(
    cpak_dir: Path,
    scripts_dir: Path | None = None,
    *,
    allow_registry: bool = False,
) -> dict[str, Any]:
    """强制检查外部交付包 CPak Common/ 布局卫生 + 全部脚本 6 件套/G0 CSV/G1 AST 门禁。"""
    from PIL import Image

    errors: list[str] = []
    warnings: list[str] = []
    cs_dir = scripts_dir or (cpak_dir / "CustomScripts")

    # 1. CPak Common 根目录卫生检查
    for item in sorted(cpak_dir.iterdir()):
        if item.is_file():
            if item.name in _FORBIDDEN_CPAK_FILES or item.name.endswith(".manifest.json"):
                errors.append(f"CPak Common 根目录混入非部署文件: {item.name}")
            if item.suffix.lower() in {".pyc", ".log"}:
                errors.append(f"CPak Common 根目录残留缓存/日志: {item.name}")
            if not allow_registry and item.name in _REGISTRY_FILES:
                errors.append(f"外部交付包禁止预置注册表文件: {item.name}")
        elif item.is_dir():
            if item.name in _FORBIDDEN_CPAK_DIRS:
                errors.append(f"CPak Common 下存在违规中间目录: {item.name}/")
            if item.name == "__pycache__":
                errors.append("CPak Common 下残留 __pycache__/")

    scripts_checked = 0
    if cs_dir.is_dir():
        # 2. CustomScripts 缓存/注册表/目录命名/重名检查
        for item in sorted(cs_dir.iterdir()):
            if item.is_file() and not allow_registry and item.name in _REGISTRY_FILES:
                errors.append(f"CustomScripts 禁止预置注册表文件: {item.name}")
            if item.is_dir():
                if item.name == "__pycache__":
                    errors.append("CustomScripts 残留 __pycache__/")
                elif not _ASCII_NAME_RE.match(item.name):
                    errors.append(f"CustomScripts 子目录名必须是纯 ASCII 字母/数字/下划线: {item.name}")

        for pycache in sorted(cs_dir.rglob("__pycache__")):
            errors.append(f"CustomScripts 残留缓存目录: {pycache.relative_to(cpak_dir)}")
        for junk in sorted(list(cs_dir.rglob("*.pyc")) + list(cs_dir.rglob("*.log"))):
            errors.append(f"CustomScripts 残留缓存/日志文件: {junk.relative_to(cpak_dir)}")

        seen_stems: dict[str, Path] = {}
        for py_path in sorted(cs_dir.rglob("*.py")):
            if py_path.name.startswith("_"):
                continue
            scripts_checked += 1
            rel = py_path.relative_to(cpak_dir)
            stem = py_path.stem
            if stem in seen_stems:
                errors.append(f"存在重名脚本 {stem}.py: {seen_stems[stem].relative_to(cpak_dir)} 与 {rel}")
            else:
                seen_stems[stem] = py_path

            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", stem):
                errors.append(f"脚本主名不符合规范: {rel}")

            # 6 件套与四档 RGB PNG 校验
            for sz in THUMB_SIZES:
                png = py_path.parent / f"{stem}_{sz}.png"
                if not png.is_file():
                    errors.append(f"缺少缩略图: {rel.parent / png.name}")
                    continue
                try:
                    with Image.open(png) as img:
                        if img.format != "PNG" or img.size != (sz, sz):
                            errors.append(f"缩略图尺寸/格式错误: {png.relative_to(cpak_dir)} ({img.format} {img.size})")
                        if img.mode != "RGB":
                            errors.append(f"缩略图必须为 3 通道 RGB 无透明: {png.relative_to(cpak_dir)} ({img.mode})")
                except Exception as exc:
                    errors.append(f"缩略图损坏: {png.relative_to(cpak_dir)} ({exc})")

            # G1 静态 AST + G0 CSV 强制校验
            for err in deliver_gate.check_static_ast(py_path):
                if "setColor()" in err:
                    warnings.append(f"[G1] {rel}: {err}")
                else:
                    errors.append(f"[G1] {rel}: {err}")
            for err in deliver_gate.check_csv_publish_readiness(py_path):
                errors.append(f"[G0] {rel}: {err}")

    return {
        "ok": len(errors) == 0,
        "scripts_checked": scripts_checked,
        "errors": errors,
        "warnings": warnings,
    }


def _print_pkg_gate_summary(pkg_rep: dict[str, Any]) -> None:
    status = "PASS" if pkg_rep["ok"] else "FAIL"
    print(
        f"=== Package Script/CSV/Layout Gate [{status}] === "
        f"Scripts: {pkg_rep['scripts_checked']} | Errors: {len(pkg_rep['errors'])} "
        f"| Warnings: {len(pkg_rep['warnings'])}"
    )
    for err in pkg_rep["errors"][:30]:
        print(f"  ! {err}")
    if len(pkg_rep["errors"]) > 30:
        print(f"  ... 另有 {len(pkg_rep['errors']) - 30} 条错误")
    for w in pkg_rep["warnings"][:15]:
        print(f"  * {w}")
    if len(pkg_rep["warnings"]) > 15:
        print(f"  ... 另有 {len(pkg_rep['warnings']) - 15} 条警告")


def run_audit(cpak_dir: Path, scripts_dir: Path | None = None, report_path: Path | None = None) -> int:
    """对 CPak Common/ 目录同时执行布局/脚本/CSV 强门禁与原生库 Schema 强门禁。"""
    eff_scripts = scripts_dir or (cpak_dir / "CustomScripts")
    pkg_rep = audit_package_scripts_and_layout(cpak_dir, eff_scripts if eff_scripts.is_dir() else None)
    _print_pkg_gate_summary(pkg_rep)
    report = audit_libraries.audit_libraries(
        repo_root=REPO_ROOT,
        libs_dir=cpak_dir,
        scripts_root=eff_scripts if eff_scripts.is_dir() else None,
        strict_coverage=False,
    )
    audit_libraries._print_console_summary(report)
    combined_ok = bool(pkg_rep["ok"] and report["ok"])
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps({"ok": combined_ok, "package_gate": pkg_rep, "library_audit": report}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Report written to: {report_path}")
    return 0 if combined_ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--audit-only", type=Path, help="仅审计指定 CPak Common/ 目录")
    mode.add_argument("--rebuild-package", type=Path, help="重建指定 CPak Common/ 目录下的库文件")

    parser.add_argument("--scripts-dir", type=Path, default=None, help="自定义脚本根目录（默认 <CPak Common>/CustomScripts）")
    parser.add_argument("--plant", type=Path, default=None, help="AutoCAD Plant 3D Content 目录（用于克隆原厂母本）")
    parser.add_argument("--config", type=Path, default=None, help="多库重建 JSON 配置文件")
    parser.add_argument("--priority-policy", type=Path, default=None, help="单库模式：可选 PartUsePriorities 策略 JSON 路径")
    parser.add_argument("--from-folder", type=str, default=None, help="单库模式：CustomScripts 下的子目录名")
    parser.add_argument("--catalog", type=str, default=None, help="单库模式：元件库名称（不含扩展名）")
    parser.add_argument("--spec", type=str, default=None, help="单库模式：等级库名称（不含扩展名）")
    parser.add_argument("--backup-dir", type=Path, default=None, help="重建前备份现有库文件的目录")
    parser.add_argument("--migrate-from", type=Path, default=None, help="只读迁移元数据的旧库目录（默认与 --backup-dir 相同）")
    parser.add_argument("--manifests-dir", type=Path, default=None, help="同步更新 *.manifest.json 的目录")
    parser.add_argument("--verification-report", type=Path, default=None, help="审计/重建 JSON 报告输出路径")
    parser.add_argument("--report", type=Path, default=None, help="--audit-only 模式 JSON 报告路径")

    args = parser.parse_args(argv)

    if args.audit_only is not None:
        return run_audit(args.audit_only.resolve(), args.scripts_dir, args.report or args.verification_report)

    cpak_dir = args.rebuild_package.resolve()
    if not cpak_dir.is_dir():
        parser.error(f"CPak Common 目录不存在: {cpak_dir}")
    if args.plant is None or not args.plant.is_dir():
        parser.error("重建模式必须指定有效的 --plant <Plant 3D Content 目录>")

    donors = _resolve_donors(args.plant.resolve())
    schema_cat = _load_schema_sql(donors["schema_donor"], is_spec=False)
    schema_spec = _load_schema_sql(donors["schema_donor"], is_spec=True)

    # 先加载配置或构造单库配置
    if args.config is not None:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        libraries = cfg.get("libraries") or []
    elif args.from_folder and args.catalog:
        spec_entry: dict[str, Any] = {"spec_name": args.spec} if args.spec else {}
        if args.spec and args.priority_policy is not None:
            spec_entry["priority_policy"] = json.loads(args.priority_policy.read_text(encoding="utf-8"))
        specs = [spec_entry] if args.spec else []
        libraries = [{
            "scripts_folder": args.from_folder,
            "catalog_name": args.catalog,
            "specs": specs,
        }]
    else:
        parser.error("重建模式请提供 --config <json> 或 --from-folder + --catalog [--spec]")

    # 执行前备份现有库文件
    backup_dir = args.backup_dir.resolve() if args.backup_dir else None
    if backup_dir:
        _backup_existing_libs(cpak_dir, backup_dir)
        print(f"[backup] 已备份现有库文件至: {backup_dir}")

    migrate_dir = (args.migrate_from.resolve() if args.migrate_from else backup_dir)
    manifests_dir = args.manifests_dir.resolve() if args.manifests_dir else None

    print(f"[donors] catalog={donors['catalog_donor']}")
    print(f"[donors] spec={donors['spec_donor']}")
    print(f"[donors] pspx={donors['pspx_donor']}")

    summary: dict[str, Any] = {}
    for lib_cfg in libraries:
        cname = lib_cfg["catalog_name"]
        print(f"\n[rebuild] 开始重建: {cname} ...")
        res = _rebuild_single_library(
            cpak_dir, donors, schema_cat, schema_spec, lib_cfg, migrate_dir, manifests_dir,
        )
        c = res["catalog"]
        print(
            f"  [OK] {cname}.pcat: part_rows={c['part_rows']}, families={c['families']}, "
            f"templates={c['templates']}, thumbs={c['thumbnails']}"
        )
        for sname, s in res["specs"].items():
            print(
                f"  [OK] {sname}.pspc/.pspx: total_rows={s['rows']} "
                f"(parts={s['part_rows']}, fasteners={s['fastener_rows']}), "
                f"families={s['families']}, templates={s['templates']}"
            )
        summary[cname] = res

    # 重建完成后强制执行布局/脚本/CSV + 原生 Schema 双重强门禁
    print("\n[audit] 开始执行重建后整包布局/脚本/CSV 与原生 Schema 强门禁审计 ...")
    pkg_rep = audit_package_scripts_and_layout(cpak_dir, cpak_dir / "CustomScripts")
    _print_pkg_gate_summary(pkg_rep)
    audit_report = audit_libraries.audit_libraries(
        repo_root=REPO_ROOT,
        libs_dir=cpak_dir,
        scripts_root=cpak_dir / "CustomScripts",
        strict_coverage=False,
    )
    audit_libraries._print_console_summary(audit_report)
    combined_ok = bool(pkg_rep["ok"] and audit_report["ok"])

    if args.verification_report:
        vr = args.verification_report.resolve()
        vr.parent.mkdir(parents=True, exist_ok=True)
        vr.write_text(
            json.dumps(
                {
                    "ok": combined_ok,
                    "package": cpak_dir.parent.name,
                    "rebuilt_at": dt.datetime.now().isoformat(timespec="seconds"),
                    "donors": {k: Path(v).name for k, v in donors.items()},
                    "rebuild_summary": summary,
                    "package_gate": pkg_rep,
                    "audit_report": audit_report,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"Verification report written to: {vr}")

    return 0 if combined_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
