#!/usr/bin/env python3
"""Strict auditor for ``pyscripts/_libs`` Plant 3D catalogs, specs, and thumbnails.

Validates every ``.pcat`` / ``.acat`` / ``.pspc`` / ``.pspx`` and thumbnail
directory under ``<repo>/pyscripts/_libs`` (or ``--libs-dir``):
1. SQLite ``PRAGMA integrity_check`` == ``ok``
2. Required tables & ``<PnPClassName>_PNP`` views for every distinct class in ``PnPBase``
3. ``RepositoryDescriptor`` valid ``Type`` & ``ContentType`` (rejects legacy ``Catalog/Spec + Piping``)
4. No legacy ``CatalogId`` (``ChemicalPlant170``, ``P3dPyPadCustom``, ``CustomParts Metric Catalog``)
   and no legacy templates (``CPP`` on non-``Pipe`` rows, ``CPMGP`` on non-``Gasket`` rows) in Custom libraries
5. Every ``.pspc`` ``CatalogId`` hits a same-package ``.pcat`` ``RepositoryDescriptor.Name``,
   and every ``CatalogPartFamilyId`` hits that catalog's ``EngineeringItems.PartFamilyId``
6. Non-empty ``ContentGeometryTemplate`` existing in the repository script corpus, plus
   expected per-library template coverage (Custom 223 [Pipes 149 + Valves 74], SHXI 14,
   CableTray 23, PESF 7, PERK 13, FRP 14, YOULI 22, GF 23, Hershey)
7. ``ContentGeometryParamDefinition`` parseable by ``plant3d_manifold.catalog.store.parse_param_definition``
8. ``.pspx`` is a valid OPC ZIP containing ``_rels/.rels`` pointing to the companion ``.pspc``,
   and ``.pspc`` / ``.pspx`` are 1:1 paired
9. Complete 4-size thumbnail directories (``<catalog_stem>/{32,64,200,640}/``) for every
   ``.pcat`` family with zero missing and zero orphan thumbnails
10. ``NominalDiameter <= 0`` allowed ONLY for known no-DN SHXI templates
    (``SHXI_CV``, ``SHXI_FL``, ``SHXI_FLT``)
11. Any remaining ``*.manifest.json`` in ``_libs`` must match file SHA-256 hashes (or is flagged)

Usage::

    python tools/audit_libraries.py
    python tools/audit_libraries.py --repo . --report .tmp/gemini_libs/audit_report.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT_DEFAULT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT_DEFAULT))

from plant3d_manifold.catalog import store as catalog_store

THUMBNAIL_SIZES = ("32", "64", "200", "640")
VALID_PCAT_TYPE = "Autodesk.ProcessPower.PartsRepository.Catalog.PipePartCatalog"
VALID_PSPC_TYPE = "Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification"
VALID_PCAT_CONTENT_TYPES = ("Standard", "Pipe Supports", "Equipment")
VALID_PSPC_CONTENT_TYPES = ("Standard", "Supports")

ALLOWED_CPAK_SUBDIRS = frozenset({"CustomScripts", "equipment"})

REQUIRED_PNP_SYSTEM_TABLES = frozenset({
    "PnPDatabase",
    "PnPTables",
    "PnPProperties",
    "PnPRowRelations",
    "PnPRelationshipTypes",
    "PnPRoleTypes",
    "PnPTableAttributes",
    "PnPColumnAttributes",
    "PnPIndexes",
    "PnPIndexColumns",
    "PnPTombstone",
    "PnPSys_PnPBase_PnPID",
    "PnPSys_RelationshipSystem_PnPID",
})

REQUIRED_PNPBASE_COLS = frozenset({
    "PnPID",
    "PnPClassName",
    "PnPStatus",
    "PnPRevision",
    "PnPGuid",
    "PnPTimestamp",
})

REQUIRED_EI_COLS = frozenset({
    "SizeRecordId",
    "ContentGeometryTemplate",
    "ContentGeometryParamDefinition",
    "ContentIsoSymbolDefinition",
    "ContentDomain",
    "LengthUnit",
})

REQUIRED_PSPX_RELS = {
    "Plant/Specification/BranchTable": "content/branchtable.xml",
    "Plant/Specification/PartPriorities": "content/PartUsePriorities.xml",
    "Plant/Specification/SpecNotes": "content/SpecNotes.xml",
    "Plant/Specification/SpecSheetSettings": "content/SpecSheetSettings.xml",
}

EXPECTED_PSPX_XML_ROOTS = {
    "content/branchtable.xml": frozenset({"SpecificationBranchTable"}),
    "content/PartUsePriorities.xml": frozenset({"SpecificationPartUsePriorities"}),
    "content/SpecNotes.xml": frozenset({"SpecificaitonNotes", "SpecificationNotes"}),
    "content/SpecSheetSettings.xml": frozenset({"SpecSheetSettings"}),
}

LEGACY_CATALOG_IDS = frozenset({
    "ChemicalPlant170",
    "P3dPyPadCustom",
    "CustomParts Metric Catalog",
    "YOULI_GB_PVC",
    "GF_PipingSystems_PROGEF_ecoFIT_Metric",
    "Hershey_CPVC_SCH40_SCH80_CTS_Metric",
    "P3dPyPad_Pipes",
    "P3dPyPad_Valves",
    "P3dPyPad_SHXI",
    "P3dPyPad_CT",
    "P3dPyPad_PESF",
    "P3dPyPad_PERK",
    "P3dPyPad_FRP",
    "P3dPyPad_YL_PVC",
    "P3dPyPad_GF",
    "P3dPyPad_HS_CPVC",
})
LEGACY_TEMPLATES = frozenset({"CPP", "CPMGP"})

# Templates without a DN column where NominalDiameter <= 0 is an accepted exemption
# 全部 SHXI 构件已按真实导管外径补齐 NominalDiameter/MatchingPipeOd，不再豁免零口径
ALLOWED_ZERO_DN_TEMPLATES = frozenset()

# GF whitelist script that has no source GF catalog record (documented exemption)
GF_WHITELIST_EXEMPT_SCRIPTS = frozenset({"GF_BallValve_Pneumatic_PPA"})

# 新重构 9 组清晰库矩阵的门禁清单（不再硬锁旧 P3dPyPadCustom / PESF / PERK / HGT21629 文件名）
EXPECTED_LIBRARY_SPECS: dict[str, dict[str, Any]] = {
    "P3dPyPadGB.pcat": {"min_templates": 50},
    "P3dPyPadGB_PN16.pspc": {"min_templates": 40},
    "P3dPyPadGB_PN40.pspc": {"min_templates": 15},
    "P3dPyPadASME.pcat": {"min_templates": 45},
    "P3dPyPadASME_CL150.pspc": {"min_templates": 15},
    "P3dPyPadASME_CL300.pspc": {"min_templates": 15},
    "P3dPyPadForged_CL3000.pspc": {"min_templates": 15},
    "P3dPyPadSpecialty.pcat": {"min_templates": 55},
    "P3dPyPadInstrument.pspc": {"min_templates": 25},
    "P3dPyPadSpecial.pspc": {"min_templates": 30},
    "P3dPyPadActuators.acat": {"min_templates": 2},
    "P3dPyPadPE.pcat": {"min_templates": 18},
    "P3dPyPadPE_SW.pspc": {"min_templates": 7},
    "P3dPyPadPE_EF.pspc": {"min_templates": 12},
    "P3dPyPadFRP.pcat": {"min_templates": 15},
    "P3dPyPadFRP.pspc": {"min_templates": 15},
    "P3dPyPadYLPVC.pcat": {"min_templates": 24},
    "P3dPyPadYLCPVC.pspc": {"min_templates": 24},
    "P3dPyPadYLUPVC.pspc": {"min_templates": 24},
    "P3dPyPadSHXI.pcat": {"min_templates": 15},
    "P3dPyPadSHXI_Metric.pspc": {"min_templates": 12},
    "P3dPyPadSHXI_Inch.pspc": {"min_templates": 12},
    "P3dPyPadCableTray.pcat": {"min_templates": 23},
    "P3dPyPadCableTray.pspc": {"min_templates": 23},
    "P3dPyPadSupports.pcat": {"min_templates": 170},
    "P3dPyPadSupports.pspc": {"min_templates": 170},
    "P3dPyPadZD2010.pcat": {"min_templates": 83},
    "P3dPyPadZD2010.pspc": {"min_templates": 83},
}

_AUDIT_FACING_ALLOWED_ENDS = frozenset({"FL", "LFL", "WF", "LUG"})
_AUDIT_VALID_FACINGS = frozenset({"RF", "FF", "RTJ", "MFM", "TG", "LENS", "LJ", "FM", "M", "B", "C", "D", "E"})
_AUDIT_EXCLUDED_MANIFOLDS = frozenset({
    "SPEC_STEAM_HEADER", "SPEC_STEAM_HEADER_6BR", "SPEC_STEAM_HEADER_8BR",
    "SPEC_TRACING_MANIFOLD", "SPEC_TRACING_MANIFOLD_6BR", "SPEC_TRACING_MANIFOLD_8BR",
    "SPEC_TRACING_MANIFOLD_10BR", "SPEC_TRACING_MANIFOLD_12BR",
})
_AUDIT_STD_METRIC_DN = frozenset({
    3, 4, 6, 8, 10, 12, 14, 15, 16, 18, 20, 22, 25, 32, 40, 50, 65, 80, 90, 100,
    125, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800,
    850, 900, 950, 1000, 1050, 1100, 1200, 1300, 1400, 1500, 1600, 1800, 2000,
    2200, 2400,
})
_AUDIT_PLASTIC_OR_ENCODED_LIBS = frozenset({
    "P3dPyPadCableTray.pcat", "P3dPyPadCableTray.pspc",
    "P3dPyPadPE.pcat", "P3dPyPadPE_SW.pspc",
    "P3dPyPadYLPVC.pcat", "P3dPyPadYLCPVC.pspc", "P3dPyPadYLUPVC.pspc",
    "P3dPyPadSHXI.pcat", "P3dPyPadSHXI_Inch.pspc",
})
_AUDIT_FRP_EXTRA_DNS = frozenset({2600.0, 2800.0, 3000.0, 3200.0, 3400.0, 3600.0, 3800.0, 4000.0})

UUID_RE = re.compile(
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"
)


def _norm_guid(raw: Any) -> str:
    if raw is None or raw == "" or raw == b"":
        return ""
    if isinstance(raw, (bytes, bytearray, memoryview)):
        b = bytes(raw)
        if len(b) == 16:
            return str(uuid.UUID(bytes_le=b)).lower()
        return b.hex().lower()
    return str(raw).strip().strip("{}").lower()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_known_scripts(repo_root: Path, scripts_root: Path | None = None) -> set[str]:
    """Return all script stems (``ContentGeometryTemplate`` names) available in the repo."""
    names: set[str] = set()
    roots: list[Path] = []
    if scripts_root and scripts_root.is_dir():
        roots.append(scripts_root)
    else:
        for rel in (
            "pyscripts/custom_scripts",
            "pyscripts/supports",
            "pyscripts/varmain",
        ):
            p = repo_root / rel
            if p.is_dir():
                roots.append(p)
    for root in roots:
        for py in root.rglob("*.py"):
            if py.name.startswith("_") or py.name == "__init__.py":
                continue
            names.add(py.stem)
    return names


def _check_sqlite_db(
    db_path: Path,
    kind: str,  # "pcat" or "pspc"
    known_scripts: set[str],
    skip_script_check: bool = False,
) -> dict[str, Any]:
    """Run all database-level checks on a single ``.pcat`` / ``.acat`` / ``.pspc`` file."""
    errors: list[str] = []
    warnings: list[str] = []
    exemptions: list[str] = []

    result: dict[str, Any] = {
        "file": db_path.name,
        "kind": kind,
        "rows": 0,
        "families": 0,
        "templates": 0,
        "template_names": [],
        "repo_name": "",
        "repo_type": "",
        "content_type": "",
        "family_ids": set(),
        "family_classes": {},
        "base_guids": set(),
        "pp_guids": set(),
        "spec_catalog_links": [],  # list of (CatalogId, CatalogPartFamilyId, template)
        "errors": errors,
        "warnings": warnings,
        "exemptions": exemptions,
    }

    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except Exception as exc:
        errors.append(f"Cannot open SQLite database: {exc}")
        return result

    try:
        cur = con.cursor()

        # 1. PRAGMA integrity_check
        ic = cur.execute("PRAGMA integrity_check").fetchall()
        if not ic or ic[0][0].lower() != "ok":
            errors.append(f"PRAGMA integrity_check failed: {ic}")

        # Tables and views
        objs = cur.execute("SELECT type, name FROM sqlite_master").fetchall()
        tables = {name for typ, name in objs if typ == "table"}
        views = {name for typ, name in objs if typ == "view"}
        views_lower = {v.lower() for v in views}

        # 支吊架库原生母本 (SUPPORTS Catalog metric.acat / PipeSupportsSpec.pspc) 无 Port 表
        is_support_lib = False
        if "RepositoryDescriptor" in tables:
            try:
                rd_probe = cur.execute("SELECT ContentType FROM RepositoryDescriptor LIMIT 1").fetchone()
                if rd_probe and str(rd_probe[0] or "") in ("Pipe Supports", "Supports"):
                    is_support_lib = True
            except sqlite3.Error:
                pass
        required_tables = {"PnPBase", "EngineeringItems", "RepositoryDescriptor"}
        # 支吊架库与独立执行机构 .acat 库不要求存在 Port 表
        if not is_support_lib and db_path.suffix.lower() != ".acat":
            required_tables.add("Port")
        missing_tables = sorted(required_tables - tables)
        if missing_tables:
            errors.append(f"Missing required tables: {missing_tables}")
            return result

        # 原生 Plant 3D PnPDatabase 底层系统表校验（封死手写残缺 SQLite 伪库）
        missing_sys_tables = sorted(REQUIRED_PNP_SYSTEM_TABLES - tables)
        if missing_sys_tables:
            errors.append(
                f"Missing native PnP* system tables ({len(missing_sys_tables)}): {missing_sys_tables}"
            )
        if "PnPSystem_RelationshipSystem_PnPID" in tables:
            errors.append(
                "Misspelled system table PnPSystem_RelationshipSystem_PnPID found "
                "(expected PnPSys_RelationshipSystem_PnPID)"
            )
        if "PnPDatabase" in tables:
            pnp_db_rows = cur.execute("SELECT * FROM PnPDatabase").fetchall()
            if not pnp_db_rows:
                errors.append("PnPDatabase table is empty")
            else:
                pnp_db_cols = [r[1] for r in cur.execute("PRAGMA table_info(PnPDatabase)").fetchall()]
                dbid_idx = next((i for i, c in enumerate(pnp_db_cols) if c.lower() == "dbid"), 0)
                ver_idx = next((i for i, c in enumerate(pnp_db_cols) if c.lower() == "version"), -1)
                dbid_val = pnp_db_rows[0][dbid_idx]
                if not isinstance(dbid_val, (bytes, bytearray, memoryview)) or len(bytes(dbid_val)) != 16:
                    errors.append("PnPDatabase.DBID must be a 16-byte BLOB GUID")
                if ver_idx >= 0:
                    try:
                        if int(pnp_db_rows[0][ver_idx] or 0) < 2:
                            errors.append(f"PnPDatabase.Version must be >= 2 (got {pnp_db_rows[0][ver_idx]!r})")
                    except (TypeError, ValueError):
                        errors.append(f"PnPDatabase.Version invalid: {pnp_db_rows[0][ver_idx]!r}")
        if "PnPProperties" in tables:
            pp_cols = {r[1] for r in cur.execute("PRAGMA table_info(PnPProperties)").fetchall()}
            missing_pp_cols = sorted({"TableName", "PropertyName", "PropertyType"} - pp_cols)
            if missing_pp_cols:
                errors.append(f"PnPProperties missing required columns: {missing_pp_cols}")
            pp_count = cur.execute("SELECT COUNT(*) FROM PnPProperties").fetchone()[0]
            if pp_count <= 0:
                errors.append("PnPProperties table is empty (expected native property metadata)")
        if "PnPRowRelations" in tables:
            rr_cols_lower = {r[1].lower() for r in cur.execute("PRAGMA table_info(PnPRowRelations)").fetchall()}
            missing_rr_cols = sorted({"rowid", "relid", "relationshiptypename"} - rr_cols_lower)
            if missing_rr_cols:
                errors.append(
                    f"PnPRowRelations has non-native schema (missing {missing_rr_cols}, "
                    f"got {sorted(rr_cols_lower)})"
                )

        # PnPBase 完整 6 列校验
        pnpbase_cols = {r[1] for r in cur.execute("PRAGMA table_info(PnPBase)").fetchall()}
        missing_base_cols = sorted(REQUIRED_PNPBASE_COLS - pnpbase_cols)
        if missing_base_cols:
            errors.append(f"PnPBase missing native columns: {missing_base_cols}")

        # 2. PnPBase classes -> <Class>_PNP 视图 + 必备基础视图
        pnp_classes = [
            row[0]
            for row in cur.execute(
                "SELECT DISTINCT PnPClassName FROM PnPBase WHERE PnPClassName IS NOT NULL AND TRIM(PnPClassName) != ''"
            ).fetchall()
        ]
        required_base_views = ["EngineeringItems_PNP", "PnPBase_PNP", "RepositoryDescriptor_PNP"]
        if "Port" in tables:
            required_base_views.append("Port_PNP")
        if "PartPort" in tables:
            required_base_views.append("PartPort_PNP")
        missing_views: list[str] = []
        for cls in sorted(set(pnp_classes)):
            expected_view = f"{cls}_PNP"
            if expected_view not in views and expected_view.lower() not in views_lower:
                missing_views.append(expected_view)
        for base_view in required_base_views:
            if base_view not in views and base_view.lower() not in views_lower and base_view not in missing_views:
                missing_views.append(base_view)
        if missing_views:
            errors.append(f"Missing _PNP views: {missing_views}")

        # 3. RepositoryDescriptor
        rd_cols_set = {r[1] for r in cur.execute("PRAGMA table_info(RepositoryDescriptor)").fetchall()}
        has_rd_version = "Version" in rd_cols_set
        rd_ver_sel = "Version" if has_rd_version else "NULL"
        rd_rows = cur.execute(
            f"SELECT Name, Type, ContentType, {rd_ver_sel} FROM RepositoryDescriptor"
        ).fetchall()
        if not rd_rows:
            errors.append("RepositoryDescriptor is empty")
        else:
            r_name, r_type, r_ctype, r_ver = rd_rows[0]
            result["repo_name"] = str(r_name or "")
            result["repo_type"] = str(r_type or "")
            result["content_type"] = str(r_ctype or "")
            expected_type = VALID_PCAT_TYPE if kind == "pcat" else VALID_PSPC_TYPE
            if r_type != expected_type:
                errors.append(
                    f"Invalid RepositoryDescriptor.Type={r_type!r} (expected {expected_type!r})"
                )
            expected_ctypes = VALID_PCAT_CONTENT_TYPES if kind == "pcat" else VALID_PSPC_CONTENT_TYPES
            if r_ctype not in expected_ctypes:
                errors.append(
                    f"Invalid RepositoryDescriptor.ContentType={r_ctype!r} (expected one of {expected_ctypes!r})"
                )
            if not has_rd_version or not str(r_ver or "").strip():
                errors.append("RepositoryDescriptor.Version column is missing or empty")

        # Inspect EngineeringItems columns
        ei_cols = {r[1] for r in cur.execute("PRAGMA table_info(EngineeringItems)").fetchall()}
        missing_ei_cols = sorted(REQUIRED_EI_COLS - ei_cols)
        if missing_ei_cols:
            errors.append(f"EngineeringItems missing native columns: {missing_ei_cols}")
        has_catalog_id = "CatalogId" in ei_cols
        has_cat_family_id = "CatalogPartFamilyId" in ei_cols
        has_nd = "NominalDiameter" in ei_cols

        if kind == "pspc" and not has_catalog_id:
            errors.append("Spec EngineeringItems table is missing required CatalogId column")
        if kind == "pspc" and not has_cat_family_id:
            errors.append("Spec EngineeringItems table is missing required CatalogPartFamilyId column")

        # GUID 16 字节二进制 BLOB 强校验
        for tbl_name, col_name, non_null_only in (
            ("EngineeringItems", "PartFamilyId", False),
            ("EngineeringItems", "SizeRecordId", False),
            ("EngineeringItems", "CatalogPartFamilyId", True),
            ("PnPBase", "PnPGuid", False),
            ("Port", "SizeRecordId", False),
        ):
            if tbl_name not in tables:
                continue
            tbl_cols = {r[1] for r in cur.execute(f'PRAGMA table_info("{tbl_name}")').fetchall()}
            if col_name not in tbl_cols:
                continue
            if kind != "pspc" and col_name == "CatalogPartFamilyId":
                continue
            cond = (
                f'"{col_name}" IS NOT NULL AND NOT (typeof("{col_name}")=\'blob\' AND length("{col_name}")=16)'
                if non_null_only
                else f'"{col_name}" IS NULL OR typeof("{col_name}")!=\'blob\' OR length("{col_name}")!=16'
            )
            bad_guid_cnt = cur.execute(f'SELECT COUNT(*) FROM "{tbl_name}" WHERE {cond}').fetchone()[0]
            if bad_guid_cnt:
                errors.append(
                    f"{tbl_name}.{col_name} has {bad_guid_cnt} non-BLOB(16) GUID value(s) "
                    "(Plant 3D requires 16-byte little-endian binary BLOB)"
                )

        # PartStatus 不允许存储文本（原厂为 NULL 或 INT）
        if "PartStatus" in ei_cols:
            bad_status_cnt = cur.execute(
                "SELECT COUNT(*) FROM EngineeringItems WHERE typeof(PartStatus) = 'text'"
            ).fetchone()[0]
            if bad_status_cnt:
                errors.append(
                    f"EngineeringItems.PartStatus has {bad_status_cnt} text value(s) (expected NULL or INT)"
                )

        select_cols = [
            "ei.PnPID",
            "ei.PartFamilyId",
            "ei.ContentGeometryTemplate" if "ContentGeometryTemplate" in ei_cols else "NULL AS ContentGeometryTemplate",
            "ei.ContentGeometryParamDefinition" if "ContentGeometryParamDefinition" in ei_cols else "NULL AS ContentGeometryParamDefinition",
            "b.PnPClassName",
            "ei.CatalogId" if has_catalog_id else "NULL AS CatalogId",
            "ei.CatalogPartFamilyId" if has_cat_family_id else "NULL AS CatalogPartFamilyId",
            "ei.NominalDiameter" if has_nd else "NULL AS NominalDiameter",
            "ei.PartCategory" if "PartCategory" in ei_cols else "NULL AS PartCategory",
            "ei.ItemCode" if "ItemCode" in ei_cols else "NULL AS ItemCode",
        ]
        rows = cur.execute(
            f"SELECT {', '.join(select_cols)} "
            f"FROM EngineeringItems ei LEFT JOIN PnPBase b ON b.PnPID = ei.PnPID"
        ).fetchall()

        result["rows"] = len(rows)
        if len(rows) == 0:
            errors.append("EngineeringItems has 0 rows")

        empty_templates = 0
        fastener_rows = 0
        part_rows = 0
        part_template_set: set[str] = set()
        legacy_cat_hits: set[str] = set()
        legacy_tpl_hits: set[str] = set()
        unknown_scripts: set[str] = set()
        bad_param_defs = 0
        bad_param_samples: list[str] = []
        zero_dn_bad: dict[str, int] = defaultdict(int)
        zero_dn_exempt: dict[str, int] = defaultdict(int)
        missing_family_id = 0
        template_set: set[str] = set()
        family_ids: set[str] = set()
        family_classes: dict[str, str] = {}
        spec_links: list[tuple[str, str, str]] = []

        is_custom_lib = db_path.name in {
            "P3dPyPad Pipes and Fittings Catalog.pcat",
            "P3dPyPad Valves Catalog.pcat",
            "P3dPyPadCustom.pspc",
        }
        is_gf_or_hershey = (
            db_path.name.startswith("P3dPyPadGF")
            or db_path.name.startswith("P3dPyPadHS")
            or db_path.name.startswith("GF_")
            or db_path.name.startswith("Hershey_")
            or db_path.name.startswith("HERSHEY_")
        )

        for pnp_id, fid, tpl, param_def, pnp_cls, cat_id, cat_fid, nd, part_cat, item_code in rows:
            is_seeded_fastener = (
                str(pnp_cls or "") in ("Gasket", "BoltSet")
                and str(part_cat or "") == "Fasteners"
            )
            is_autoflange_clone = str(item_code or "").startswith("PYPAD_AF_")
            if is_seeded_fastener:
                fastener_rows += 1
            elif not is_autoflange_clone:
                part_rows += 1

            fid_norm = _norm_guid(fid)
            if not fid_norm:
                missing_family_id += 1
            else:
                family_ids.add(fid_norm)
                if pnp_cls and fid_norm not in family_classes:
                    family_classes[fid_norm] = str(pnp_cls)

            tpl_str = str(tpl or "").strip()
            is_cpmgp_gasket = (
                is_seeded_fastener and str(pnp_cls or "") == "Gasket" and tpl_str == "CPMGP"
            )
            # 常规圆形直管（Pipe）统一使用 Plant 3D 原生内置 CPP 模板，无需自定义 Python 脚本
            is_cpp_pipe = (
                str(pnp_cls or "") == "Pipe" and tpl_str == "CPP"
            )
            is_boltset_empty_tpl = (
                is_seeded_fastener and str(pnp_cls or "") == "BoltSet" and not tpl_str
            )
            if not tpl_str:
                if not is_boltset_empty_tpl:
                    empty_templates += 1
            else:
                template_set.add(tpl_str)
                if not is_seeded_fastener:
                    part_template_set.add(tpl_str)
                if (
                    is_custom_lib
                    and tpl_str in LEGACY_TEMPLATES
                    and not is_cpmgp_gasket
                    and not is_cpp_pipe
                ):
                    legacy_tpl_hits.add(tpl_str)
                if (
                    not skip_script_check
                    and known_scripts
                    and not is_gf_or_hershey
                    and not is_cpmgp_gasket
                    and not is_cpp_pipe
                    and tpl_str not in known_scripts
                ):
                    unknown_scripts.add(tpl_str)

            # CatalogId check
            cat_id_str = str(cat_id or "").strip()
            if cat_id_str in LEGACY_CATALOG_IDS:
                legacy_cat_hits.add(cat_id_str)

            # 等级库自动补齐的 Fasteners（Gasket/BoltSet）已填 CatalogId 对齐原厂库，但不强制要求在元件库有对应 CatalogPartFamilyId
            if kind == "pspc" and not is_seeded_fastener:
                spec_links.append((cat_id_str, _norm_guid(cat_fid), tpl_str))

            # Param definition parse check
            if param_def is not None and str(param_def).strip():
                try:
                    parsed = catalog_store.parse_param_definition(str(param_def))
                    if not isinstance(parsed, dict):
                        bad_param_defs += 1
                except Exception as exc:
                    bad_param_defs += 1
                    if len(bad_param_samples) < 3:
                        bad_param_samples.append(f"PnPID={pnp_id}: {exc}")

            # NominalDiameter <= 0 check (EngineeringItems)
            if has_nd and nd is not None:
                try:
                    nd_val = float(nd)
                except (TypeError, ValueError):
                    nd_val = 0.0
                if nd_val <= 0:
                    if tpl_str in ALLOWED_ZERO_DN_TEMPLATES or str(pnp_cls or "") == "Support":
                        zero_dn_exempt[tpl_str] += 1
                    elif not is_gf_or_hershey:
                        zero_dn_bad[tpl_str or "<empty>"] += 1

        # Also check Port.NominalDiameter <= 0
        port_cols = {r[1] for r in cur.execute("PRAGMA table_info(Port)").fetchall()}
        if "NominalDiameter" in port_cols and "PartPort" in tables and not is_gf_or_hershey:
            port_rows = cur.execute(
                "SELECT ei.ContentGeometryTemplate, p.PortName, p.NominalDiameter "
                "FROM Port p "
                "LEFT JOIN PartPort pp ON pp.Port = p.PnPID "
                "LEFT JOIN EngineeringItems ei ON ei.PnPID = pp.Part "
                "WHERE p.NominalDiameter IS NULL OR p.NominalDiameter <= 0"
            ).fetchall()
            for p_tpl, p_name, p_nd in port_rows:
                t_str = str(p_tpl or "").strip()
                if t_str in ALLOWED_ZERO_DN_TEMPLATES:
                    continue
                # Avoid double-counting if already counted via EngineeringItems
                if t_str not in zero_dn_bad:
                    zero_dn_bad[f"{t_str or '<empty>'}(Port:{p_name})"] += 1

        result["families"] = len(family_ids)
        result["templates"] = len(template_set)
        result["part_rows"] = part_rows
        result["part_templates"] = len(part_template_set)
        result["fastener_rows"] = fastener_rows
        result["template_names"] = sorted(template_set)
        result["family_ids"] = family_ids
        result["family_classes"] = family_classes
        result["spec_catalog_links"] = spec_links

        if missing_family_id:
            errors.append(f"{missing_family_id} rows have empty PartFamilyId")
        if empty_templates:
            errors.append(f"{empty_templates} rows have empty ContentGeometryTemplate")
        if legacy_cat_hits:
            errors.append(f"Legacy CatalogId found: {sorted(legacy_cat_hits)}")
        if legacy_tpl_hits:
            errors.append(f"Legacy templates found in custom library: {sorted(legacy_tpl_hits)}")
        if unknown_scripts:
            errors.append(
                f"{len(unknown_scripts)} ContentGeometryTemplate(s) not found in scripts: "
                f"{sorted(unknown_scripts)[:10]}"
            )
        if bad_param_defs:
            errors.append(
                f"{bad_param_defs} rows have unparseable ContentGeometryParamDefinition "
                f"(samples: {bad_param_samples})"
            )
        # Extra strict checks: Valve dimensions, single-port Valve ban, PartPort parity, illegal EndType, and spec fastener coverage
        if "Valve" in tables:
            v_cols = {r[1] for r in cur.execute("PRAGMA table_info(Valve)").fetchall()}
            req_v = [c for c in ("Length", "ActuatorHeight", "ActuatorWidth") if c in v_cols]
            if req_v:
                cond = " OR ".join(f'"{c}" IS NULL OR "{c}" <= 0' for c in req_v)
                bad_v = cur.execute(f'SELECT COUNT(*) FROM "Valve" WHERE {cond}').fetchone()[0]
                if bad_v:
                    errors.append(
                        f"{bad_v} Valve row(s) missing positive {req_v}"
                    )

        # 禁止单端口 Valve（违反 Plant 3D 在线/角型多口阀门契约，易触发「找不到表示指定元件的符号」）
        if "ConnectionPortCount" in ei_cols:
            single_port_valves = cur.execute(
                "SELECT DISTINCT COALESCE(ei.ContentGeometryTemplate,'?') "
                "FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                "WHERE b.PnPClassName = 'Valve' AND COALESCE(ei.ConnectionPortCount, 0) <= 1"
            ).fetchall()
            if single_port_valves:
                errors.append(
                    f"Single-port Valve contract violation (must be >=2 ports or use Cap): "
                    f"{sorted(r[0] for r in single_port_valves)}"
                )

            # 校验多端口非紧固件记录的 PartPort 数量与 ConnectionPortCount - 1 一致（S1 存主表，S2..SN 存 PartPort）
            if not is_support_lib and {"Port", "PartPort"} <= tables:
                cat_filter = "AND COALESCE(ei.PartCategory,'') != 'Fasteners'" if "PartCategory" in ei_cols else ""
                port_mismatch = cur.execute(
                    f"SELECT ei.ContentGeometryTemplate, ei.ConnectionPortCount, COUNT(pp.PnPID) AS pp_cnt "
                    f"FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                    f"LEFT JOIN PartPort pp ON pp.Part = ei.PnPID "
                    f"WHERE COALESCE(ei.ConnectionPortCount, 0) > 1 {cat_filter} "
                    f"GROUP BY ei.PnPID "
                    f"HAVING pp_cnt != ei.ConnectionPortCount - 1"
                ).fetchall()
                if port_mismatch:
                    samples = [(r[0], r[1], r[2]) for r in port_mismatch[:5]]
                    errors.append(
                        f"{len(port_mismatch)} multi-port row(s) have PartPort count != ConnectionPortCount - 1 "
                        f"(samples [template, CPC, PartPort]: {samples})"
                    )

        # 收集 PnPBase.PnPGuid 与 PartPort.PnPGuid 供跨库零冲突校验（防止 Spec Editor 同时打开假死）
        if "PnPBase" in tables and "PnPGuid" in pnpbase_cols:
            result["base_guids"] = {
                bytes(r[0]) for r in cur.execute(
                    "SELECT PnPGuid FROM PnPBase WHERE PnPGuid IS NOT NULL AND PnPClassName != 'RepositoryDescriptor'"
                ).fetchall()
                if r[0]
            }
        if "PartPort" in tables:
            pp_cols_g = {r[1] for r in cur.execute("PRAGMA table_info(PartPort)").fetchall()}
            if "PnPGuid" in pp_cols_g:
                result["pp_guids"] = {
                    bytes(r[0]) for r in cur.execute("SELECT PnPGuid FROM PartPort WHERE PnPGuid IS NOT NULL").fetchall()
                    if r[0]
                }

        illegal_ets = ("BW", "EF", "PE", "THD", "CL", "GR")
        et_marks = ",".join("?" for _ in illegal_ets)
        bad_et_ei = []
        if "EndType" in ei_cols:
            bad_et_ei = cur.execute(
                f"SELECT DISTINCT ei.EndType FROM EngineeringItems ei "
                f"LEFT JOIN PnPBase b ON b.PnPID = ei.PnPID "
                f"WHERE UPPER(COALESCE(ei.EndType,'')) IN ({et_marks}) "
                f"AND COALESCE(b.PnPClassName,'') NOT IN ('Support','BoltSet','Gasket')",
                illegal_ets,
            ).fetchall()
        bad_et_port = []
        if "Port" in tables and "EndType" in port_cols:
            bad_et_port = cur.execute(
                f"SELECT DISTINCT p.EndType FROM Port p "
                f"WHERE UPPER(COALESCE(p.EndType,'')) IN ({et_marks})",
                illegal_ets,
            ).fetchall()
        bad_et_set = sorted({r[0] for r in bad_et_ei + bad_et_port if r[0]})
        if bad_et_set:
            errors.append(
                f"Illegal EndType(s) not in DefaultConnectorsConfig.xml: {bad_et_set}"
            )

        # 禁止描述字段残留多余的 "(Native CPP)" 标记
        desc_cols = [c for c in ("PartFamilyLongDesc", "PartSizeLongDesc", "ShortDescription") if c in ei_cols]
        if desc_cols:
            like_cond = " OR ".join(f"LOWER(COALESCE({c},'')) LIKE '%native cpp%'" for c in desc_cols)
            ncpp_cnt = cur.execute(f"SELECT COUNT(*) FROM EngineeringItems WHERE {like_cond}").fetchone()[0]
            if ncpp_cnt:
                errors.append(f"{ncpp_cnt} row(s) contain unwanted '(Native CPP)' text in description")

        # 直管（Pipe / CPP）严格契约门禁：禁非 CPP 冗余圆管模板、禁 EndType=SW、禁 SKEY=PL、禁变长 CPP 写固定长度或 NULL、禁同族重复规格
        if "PnPBase" in tables and "EngineeringItems" in tables:
            if "ContentGeometryTemplate" in ei_cols:
                p_join = "LEFT JOIN Pipe p ON p.PnPID = ei.PnPID" if "Pipe" in tables else ""
                p_fixed_expr = "0"
                if "Pipe" in tables:
                    p_cols_t = {r[1] for r in cur.execute("PRAGMA table_info(Pipe)").fetchall()}
                    if "UseFixedLength" in p_cols_t:
                        p_fixed_expr = "COALESCE(p.UseFixedLength, 0)"
                et_expr = "UPPER(COALESCE(ei.EndType,''))" if "EndType" in ei_cols else "''"
                bad_pipe_tpls = cur.execute(
                    f"SELECT DISTINCT COALESCE(ei.ContentGeometryTemplate,'<empty>') "
                    f"FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID {p_join} "
                    f"WHERE b.PnPClassName = 'Pipe' "
                    f"AND UPPER(COALESCE(ei.ContentGeometryTemplate,'')) != 'CPP' "
                    f"AND UPPER(COALESCE(ei.ContentGeometryTemplate,'')) NOT LIKE 'CT_STRAIGHT%' "
                    f"AND NOT ({et_expr} = 'FL' AND {p_fixed_expr} = 1)"
                ).fetchall()
                if bad_pipe_tpls:
                    errors.append(
                        f"[PIPE_REDUNDANT_SCRIPT] Pipe row(s) use redundant custom template instead of native CPP: "
                        f"{sorted(r[0] for r in bad_pipe_tpls)}"
                    )
            if "MatchingPipeOd" in ei_cols and not is_gf_or_hershey:
                bad_ei_od = cur.execute(
                    "SELECT COUNT(*) FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                    "WHERE b.PnPClassName NOT IN ('Support','BoltSet','Gasket') "
                    "AND (ei.MatchingPipeOd IS NULL OR ei.MatchingPipeOd <= 0)"
                ).fetchone()[0]
                if bad_ei_od:
                    errors.append(
                        f"[MISSING_OR_INVALID_DN] {bad_ei_od} non-support EngineeringItems row(s) have NULL/<=0 MatchingPipeOd"
                    )
            if "Port" in tables and "PartPort" in tables and "MatchingPipeOd" in port_cols and not is_gf_or_hershey:
                bad_port_od = cur.execute(
                    "SELECT COUNT(*) FROM Port p JOIN PartPort pp ON pp.Port = p.PnPID "
                    "JOIN PnPBase b ON b.PnPID = pp.Part "
                    "WHERE b.PnPClassName NOT IN ('Support','BoltSet','Gasket') "
                    "AND (p.MatchingPipeOd IS NULL OR p.MatchingPipeOd <= 0)"
                ).fetchone()[0]
                if bad_port_od:
                    errors.append(
                        f"[MISSING_OR_INVALID_DN] {bad_port_od} non-support Port row(s) have NULL/<=0 MatchingPipeOd"
                    )
            if "EndType" in ei_cols:
                sw_pipe_cnt = cur.execute(
                    "SELECT COUNT(*) FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                    "WHERE b.PnPClassName = 'Pipe' AND UPPER(COALESCE(ei.EndType,'')) = 'SW'"
                ).fetchone()[0]
                if sw_pipe_cnt:
                    errors.append(
                        f"{sw_pipe_cnt} Pipe row(s) use illegal EndType='SW' (straight pipe must be PL/BV/GRV/FL)"
                    )
            if "ContentIsoSymbolDefinition" in ei_cols:
                bad_pipe_iso = cur.execute(
                    "SELECT COUNT(*) FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                    "WHERE b.PnPClassName = 'Pipe' AND UPPER(COALESCE(ei.ContentIsoSymbolDefinition,'')) LIKE '%SKEY=PL%'"
                ).fetchone()[0]
                if bad_pipe_iso:
                    errors.append(
                        f"{bad_pipe_iso} Pipe row(s) have illegal SKEY=PL (must be TYPE=PIPE)"
                    )
            if "Pipe" in tables and "ContentGeometryTemplate" in ei_cols:
                p_cols_chk = {r[1] for r in cur.execute("PRAGMA table_info(Pipe)").fetchall()}
                if {"Length", "UseFixedLength"} <= p_cols_chk:
                    bad_cpp_len = cur.execute(
                        "SELECT COUNT(*) FROM EngineeringItems ei JOIN Pipe p ON p.PnPID = ei.PnPID "
                        "WHERE UPPER(COALESCE(ei.ContentGeometryTemplate,'')) = 'CPP' "
                        "AND (p.UseFixedLength IS NULL OR p.UseFixedLength != 0 OR COALESCE(p.Length, 0) > 0)"
                    ).fetchone()[0]
                    if bad_cpp_len:
                        errors.append(
                            f"{bad_cpp_len} CPP Pipe row(s) have non-variable Length/UseFixedLength (must be Length=0, UseFixedLength=0)"
                        )
            if {"PartFamilyId", "NominalDiameter"} <= ei_cols:
                pc_expr = "COALESCE(ei.PressureClass,'')" if "PressureClass" in ei_cols else "''"
                sch_expr = "COALESCE(ei.Schedule,'')" if "Schedule" in ei_cols else "''"
                dup_pipe_fam = cur.execute(
                    f"SELECT ei.ContentGeometryTemplate, ei.NominalDiameter, {pc_expr}, {sch_expr}, COUNT(*) AS cnt "
                    f"FROM EngineeringItems ei JOIN PnPBase b ON b.PnPID = ei.PnPID "
                    f"WHERE b.PnPClassName = 'Pipe' "
                    f"GROUP BY ei.PartFamilyId, ei.NominalDiameter, {pc_expr}, {sch_expr} "
                    f"HAVING cnt > 1"
                ).fetchall()
                if dup_pipe_fam:
                    errors.append(
                        f"Duplicate (ND, PressureClass, Schedule) inside same Pipe PartFamilyId: {dup_pipe_fam[:5]}"
                    )

        # 等级库全部行（含 Fasteners）必须具备非空 CatalogId
        if kind == "pspc" and "CatalogId" in ei_cols:
            null_cid_all = cur.execute(
                "SELECT COUNT(*) FROM EngineeringItems WHERE CatalogId IS NULL OR TRIM(CatalogId) = ''"
            ).fetchone()[0]
            if null_cid_all:
                errors.append(f"{null_cid_all} spec row(s) (including Fasteners) have NULL/empty CatalogId")

        if kind == "pspc" and {"Fasteners", "Gasket", "BoltSet"} <= tables:
            fl_combos = set(cur.execute(
                "SELECT DISTINCT ROUND(NominalDiameter,4), PressureClass, Facing "
                "FROM EngineeringItems WHERE EndType IN ('FL','LFL','WF','LUG') "
                "AND NominalDiameter IS NOT NULL AND NominalDiameter > 0"
            ).fetchall())
            if "Port" in tables:
                fl_combos |= set(cur.execute(
                    "SELECT DISTINCT ROUND(NominalDiameter,4), PressureClass, Facing "
                    "FROM Port WHERE EndType IN ('FL','LFL','WF','LUG') "
                    "AND NominalDiameter IS NOT NULL AND NominalDiameter > 0"
                ).fetchall())
            miss_g = miss_b0 = miss_b1 = 0
            for nd_val, pc_val, fc_val in fl_combos:
                if not cur.execute(
                    "SELECT 1 FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "WHERE b.PnPClassName='Gasket' AND e.PartCategory='Fasteners' "
                    "AND ABS(e.NominalDiameter-?)<1e-4 AND e.PressureClass IS ? AND e.Facing IS ? LIMIT 1",
                    (nd_val, pc_val, fc_val),
                ).fetchone():
                    miss_g += 1
                if not cur.execute(
                    "SELECT 1 FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "JOIN BoltSet bs ON bs.PnPID=e.PnPID "
                    "WHERE b.PnPClassName='BoltSet' AND ABS(e.NominalDiameter-?)<1e-4 "
                    "AND e.PressureClass IS ? AND e.Facing IS ? AND COALESCE(bs.IsLugSet,0)=0 LIMIT 1",
                    (nd_val, pc_val, fc_val),
                ).fetchone():
                    miss_b0 += 1
                if not cur.execute(
                    "SELECT 1 FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "JOIN BoltSet bs ON bs.PnPID=e.PnPID "
                    "WHERE b.PnPClassName='BoltSet' AND ABS(e.NominalDiameter-?)<1e-4 "
                    "AND e.PressureClass IS ? AND e.Facing IS ? AND COALESCE(bs.IsLugSet,0)=1 LIMIT 1",
                    (nd_val, pc_val, fc_val),
                ).fetchone():
                    miss_b1 += 1
            if miss_g or miss_b0 or miss_b1:
                errors.append(
                    f"Missing flange fasteners: Gasket={miss_g}, BoltSet(0)={miss_b0}, BoltSet(1)={miss_b1}"
                )

            # AutoFlange 门禁：含 PL/BV 直管的等级库，2 口 Flange 不允许 S1/S2 同为 FL，且每个法兰端 Valve 须有同口径/压力/密封面的配对 Flange
            pipe_ets_af = {
                str(r[0] or "").upper()
                for r in cur.execute(
                    "SELECT DISTINCT e.EndType FROM EngineeringItems e "
                    "JOIN PnPBase b ON b.PnPID=e.PnPID WHERE b.PnPClassName='Pipe'"
                ).fetchall()
            }
            if pipe_ets_af & {"PL", "BV", "UNIVERSAL_ET"} and "Port" in tables and "PartPort" in tables:
                fl_fl_bad = cur.execute(
                    "SELECT DISTINCT e.ContentGeometryTemplate FROM EngineeringItems e "
                    "JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
                    "WHERE b.PnPClassName='Flange' AND e.EndType='FL' AND pr.EndType='FL' "
                    "AND e.ContentGeometryTemplate NOT IN ('FLANGE_EQ_NBT47021_22','GASKET_BOLT_ENVELOPE_EXT','GASKET_CAMPROFILE_20611','GASKET_GRAPHITE_20609','GASKET_NONMETAL_HGT20606','GASKET_PTFE_ENVELOPE_20607','GASKET_PTFE_FLAT','GASKET_RTJ_OCTAGONAL','GASKET_SPIRAL_HGT20610')"
                ).fetchall()
                if fl_fl_bad:
                    errors.append(
                        f"2-port Flange has S1=FL and S2=FL (breaks AutoFlange): {[r[0] for r in fl_fl_bad]}"
                    )
                pipe_nds_af = {
                    round(float(r[0]), 3)
                    for r in cur.execute(
                        "SELECT DISTINCT e.NominalDiameter FROM EngineeringItems e "
                        "JOIN PnPBase b ON b.PnPID=e.PnPID "
                        "WHERE b.PnPClassName='Pipe' AND e.NominalDiameter IS NOT NULL AND e.NominalDiameter > 0"
                    ).fetchall()
                }
                fl_avail = set(cur.execute(
                    "SELECT DISTINCT ROUND(e.NominalDiameter,3), e.PressureClass, e.Facing "
                    "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
                    "WHERE b.PnPClassName='Flange' AND e.EndType='FL' "
                    "AND pr.EndType IN ('PL','BV','SW','SO','THDF','Universal_ET')"
                ).fetchall())
                vl_fl_need = set(cur.execute(
                    "SELECT DISTINCT ROUND(e.NominalDiameter,3), e.PressureClass, e.Facing "
                    "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "WHERE b.PnPClassName='Valve' AND e.EndType IN ('FL','WF','LUG') "
                    "AND e.NominalDiameter IS NOT NULL AND e.NominalDiameter > 0"
                ).fetchall())
                miss_af = sorted(x for x in vl_fl_need if x[0] in pipe_nds_af and x not in fl_avail)
                if miss_af:
                    errors.append(
                        f"Missing AutoFlange(S1=FL,S2=pipe) for {len(miss_af)} Valve (ND,PC,Facing) combo(s): {miss_af[:5]}"
                    )

        if zero_dn_bad:
            errors.append(
                f"Disallowed NominalDiameter<=0 rows: {dict(sorted(zero_dn_bad.items()))}"
            )
        if zero_dn_exempt:
            exemptions.append(
                f"Exempt non-DN templates (Support/no-DN) with NominalDiameter<=0: {len(zero_dn_exempt)} templates / {sum(zero_dn_exempt.values())} rows"
            )

        # === 新增 6 条强门禁（防止回归） ===
        # 1) FACING_POLLUTION：禁止非密封面端口或法兰 S2 接管端写 Facing（Gasket 与 BoltSet 需保留 Facing 参与法兰配对）
        if "Facing" in ei_cols and "EndType" in ei_cols:
            ei_fc_bad = cur.execute("""
                SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID
                WHERE e.Facing IS NOT NULL AND TRIM(e.Facing) != ''
                  AND (
                    UPPER(TRIM(e.Facing)) NOT IN ('RF','FF','RTJ','MFM','TG','LENS','LJ','FM','M','B','C','D','E')
                    OR (b.PnPClassName NOT IN ('Gasket','BoltSet') AND UPPER(COALESCE(e.EndType,'')) NOT IN ('FL','LFL','WF','LUG'))
                  )
            """).fetchone()[0]
            if ei_fc_bad:
                errors.append(f"FACING_POLLUTION: EngineeringItems has {ei_fc_bad} row(s) with invalid or non-flange Facing")
        if "Port" in tables and "PartPort" in tables:
            pt_cols_chk = {r[1] for r in cur.execute("PRAGMA table_info(Port)").fetchall()}
            if "Facing" in pt_cols_chk and "EndType" in pt_cols_chk:
                pt_fc_bad = cur.execute("""
                    SELECT COUNT(*) FROM Port pr
                    JOIN PartPort pp ON pp.Port=pr.PnPID
                    JOIN PnPBase b ON b.PnPID=pp.Part
                    WHERE pr.Facing IS NOT NULL AND TRIM(pr.Facing) != ''
                      AND (
                        UPPER(TRIM(pr.Facing)) NOT IN ('RF','FF','RTJ','MFM','TG','LENS','LJ','FM','M','B','C','D','E')
                        OR (b.PnPClassName NOT IN ('Gasket','BoltSet') AND UPPER(COALESCE(pr.EndType,'')) NOT IN ('FL','LFL','WF','LUG'))
                      )
                """).fetchone()[0]
                if pt_fc_bad:
                    errors.append(f"FACING_POLLUTION: Port table has {pt_fc_bad} row(s) with invalid or non-flange Facing")

        # 2) PRESSURE_CLASS_SCHEDULE_MIX：禁止 SCH*/STD/XS/XXS 写入 PressureClass
        if "PressureClass" in ei_cols:
            sch_mix = cur.execute("""
                SELECT COUNT(*) FROM EngineeringItems
                WHERE UPPER(COALESCE(PressureClass,'')) LIKE 'SCH%'
                   OR UPPER(COALESCE(PressureClass,'')) IN ('STD','XS','XXS')
            """).fetchone()[0]
            if sch_mix:
                errors.append(f"PRESSURE_CLASS_SCHEDULE_MIX: {sch_mix} row(s) put Schedule code in PressureClass")

        # 3) CLASS_MISASSIGNMENT：禁止垫片归法兰、支管台归三通、多口分配器混入管道库、支吊架混入非支吊架主库
        cls_mis = cur.execute("""
            SELECT b.PnPClassName, e.ContentGeometryTemplate, COUNT(*)
            FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID
            WHERE (e.ContentGeometryTemplate LIKE 'GASKET_%' AND b.PnPClassName='Flange')
               OR (e.ContentGeometryTemplate LIKE 'OLET_%' AND b.PnPClassName='Tee')
            GROUP BY b.PnPClassName, e.ContentGeometryTemplate
        """).fetchall()
        if cls_mis:
            errors.append(f"CLASS_MISASSIGNMENT: {cls_mis}")
        excl_hit = cur.execute(
            f"SELECT DISTINCT ContentGeometryTemplate FROM EngineeringItems "
            f"WHERE ContentGeometryTemplate IN ({','.join('?' for _ in _AUDIT_EXCLUDED_MANIFOLDS)})",
            tuple(_AUDIT_EXCLUDED_MANIFOLDS),
        ).fetchall()
        if excl_hit:
            errors.append(f"CLASS_MISASSIGNMENT: excluded manifold(s) still present: {[r[0] for r in excl_hit]}")
        if db_path.name not in ("P3dPyPadSupports.pcat", "P3dPyPadSupports.pspc", "P3dPyPadZD2010.pcat", "P3dPyPadZD2010.pspc", "P3dPyPadYLPVC.pcat", "P3dPyPadYLCPVC.pspc", "P3dPyPadYLUPVC.pspc"):
            sup_hit = cur.execute(
                "SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID WHERE b.PnPClassName='Support'"
            ).fetchone()[0]
            if sup_hit:
                errors.append(f"CLASS_MISASSIGNMENT: {sup_hit} Support row(s) leaked into non-support library")

        # 4) FLANGE_VALVE_MATCH_CONTRACT：FL/WF/LUG/LFL 必须同时具备 PressureClass 与 Facing
        if {"EndType", "PressureClass", "Facing"} <= ei_cols:
            fl_miss = cur.execute("""
                SELECT DISTINCT e.ContentGeometryTemplate, COALESCE(e.PressureClass,''), COALESCE(e.Facing,''), COUNT(*)
                FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID
                WHERE UPPER(COALESCE(e.EndType,'')) IN ('FL','LFL','WF','LUG')
                  AND (e.PressureClass IS NULL OR TRIM(e.PressureClass)='' OR e.Facing IS NULL OR TRIM(e.Facing)='')
                GROUP BY e.ContentGeometryTemplate, e.PressureClass, e.Facing
            """).fetchall()
            if fl_miss:
                errors.append(f"FLANGE_VALVE_MATCH_CONTRACT: FL/WF/LUG missing PressureClass/Facing: {fl_miss[:6]}")

        # 5) NON_STANDARD_METRIC_DN：非塑料De/桥架/英制库出现非标准公制 DN 报 ERROR
        if db_path.name not in _AUDIT_PLASTIC_OR_ENCODED_LIBS and db_path.name != "P3dPyPadActuators.acat":
            allowed_dns = _AUDIT_STD_METRIC_DN | (_AUDIT_FRP_EXTRA_DNS if db_path.name.startswith("P3dPyPadFRP") else frozenset())
            dns_all = cur.execute(
                "SELECT DISTINCT NominalDiameter FROM EngineeringItems WHERE NominalDiameter IS NOT NULL AND NominalDiameter > 0"
            ).fetchall()
            bad_dns = sorted({float(r[0]) for r in dns_all if float(r[0]) not in allowed_dns})
            if bad_dns:
                errors.append(f"NON_STANDARD_METRIC_DN: unexpected non-standard metric DN(s): {bad_dns[:15]}")

        # 6) PIPE_CONNECTOR_REACHABILITY：校验每个管道 .pspc 中各端面可按 DefaultConnectorsConfig.xml 与同库直管连通
        if kind == "pspc" and "EndType" in ei_cols:
            pipe_ets_all = {
                str(r[0] or "").upper()
                for r in cur.execute(
                    "SELECT DISTINCT e.EndType FROM EngineeringItems e "
                    "JOIN PnPBase b ON b.PnPID=e.PnPID WHERE b.PnPClassName='Pipe'"
                ).fetchall()
                if r[0]
            }
            if pipe_ets_all:
                reachable = set(pipe_ets_all) | {"UNDEFINED_ET", "UNIVERSAL_ET"}
                if pipe_ets_all & {"BV", "PL"}:
                    reachable |= {"BV", "PL", "LAP", "SO", "TAP", "FL", "LFL", "WF", "LUG", "TC"}
                if "PL" in pipe_ets_all:
                    reachable |= {"SW", "THDF", "THDM", "GRV", "PFS", "MJM", "MJF", "MJP", "C", "FTG", "FA", "P", "SL"}
                if "GRV" in pipe_ets_all:
                    reachable |= {"GRV"}
                if "TC" in pipe_ets_all:
                    reachable |= {"TC"}
                part_ets = {
                    str(r[0] or "").upper()
                    for r in cur.execute(
                        "SELECT DISTINCT e.EndType FROM EngineeringItems e "
                        "JOIN PnPBase b ON b.PnPID=e.PnPID "
                        "WHERE b.PnPClassName NOT IN ('Pipe','Support','Gasket','BoltSet','ValveActuator')"
                    ).fetchall()
                    if r[0]
                }
                unreachable = sorted(part_ets - reachable)
                if unreachable:
                    errors.append(f"PIPE_CONNECTOR_REACHABILITY: EndType(s) {unreachable} unreachable from Pipe EndType(s) {sorted(pipe_ets_all)}")

    finally:
        con.close()

    return result


def _check_pspx(pspx_path: Path, expected_pspc_name: str) -> list[str]:
    """校验 `.pspx` 为标准原厂 OPC ZIP：外部 `.pspc` 引用、5 条 `.rels` 关系与 4 个规范 XML 根节点。"""
    errors: list[str] = []
    if not pspx_path.is_file():
        return [f"Missing companion .pspx: {pspx_path.name}"]
    if not zipfile.is_zipfile(pspx_path):
        return [f"{pspx_path.name} is not a valid OPC ZIP (likely legacy plain XML)"]

    xml_payloads: dict[str, bytes] = {}
    try:
        with zipfile.ZipFile(pspx_path, "r") as zf:
            names = zf.namelist()
            names_lower = {n.lower(): n for n in names}
            # 禁止把 .pspc 直接打包进 .pspx ZIP 内部
            embedded_pspc = [n for n in names if n.lower().endswith(".pspc")]
            if embedded_pspc:
                errors.append(
                    f"{pspx_path.name} must not embed .pspc inside ZIP: {embedded_pspc}"
                )
            if "_rels/.rels" not in names_lower:
                errors.append(f"{pspx_path.name} missing _rels/.rels")
                return errors
            rels_bytes = zf.read(names_lower["_rels/.rels"])
            for rel_path in EXPECTED_PSPX_XML_ROOTS:
                if rel_path.lower() not in names_lower:
                    errors.append(f"{pspx_path.name} missing required XML part: {rel_path}")
                else:
                    xml_payloads[rel_path] = zf.read(names_lower[rel_path.lower()])
    except Exception as exc:
        return [f"Cannot read OPC ZIP {pspx_path.name}: {exc}"]

    # 解析 _rels/.rels（兼容带 UTF-8 BOM 的原厂文件）
    try:
        rels_xml = rels_bytes.decode("utf-8-sig", errors="replace")
        root = ET.fromstring(rels_xml)
    except ET.ParseError as exc:
        return [f"{pspx_path.name} _rels/.rels XML parse error: {exc}"]

    rels_by_type: dict[str, tuple[str, str]] = {}
    for elem in root.iter():
        if elem.tag.endswith("Relationship"):
            r_type = elem.attrib.get("Type", "")
            r_target = elem.attrib.get("Target", "")
            r_mode = elem.attrib.get("TargetMode", "")
            if r_type:
                rels_by_type[r_type] = (r_target, r_mode)

    # 校验 Plant/Specification/Data 外部指向同名 .pspc
    data_rel = rels_by_type.get("Plant/Specification/Data")
    if data_rel is None:
        errors.append(
            f"{pspx_path.name} _rels/.rels missing Plant/Specification/Data relationship "
            f"(found types={sorted(rels_by_type)})"
        )
    else:
        data_target, data_mode = data_rel
        if Path(data_target.lstrip("/")).name.lower() != expected_pspc_name.lower():
            errors.append(
                f"{pspx_path.name} Plant/Specification/Data Target={data_target!r} "
                f"does not match {expected_pspc_name!r}"
            )
        if data_mode.lower() != "external":
            errors.append(
                f"{pspx_path.name} Plant/Specification/Data must set TargetMode='External' "
                f"(got {data_mode!r})"
            )

    # 校验其余 4 条原厂内容关系
    for rel_type, expected_target in REQUIRED_PSPX_RELS.items():
        found = rels_by_type.get(rel_type)
        if found is None:
            errors.append(f"{pspx_path.name} _rels/.rels missing relationship Type={rel_type!r}")
        elif found[0].lstrip("/").replace("\\", "/").lower() != expected_target.lower():
            errors.append(
                f"{pspx_path.name} relationship {rel_type!r} Target={found[0]!r} "
                f"(expected '/{expected_target}')"
            )

    # 校验 4 个 content/*.xml 根节点是否符合原厂 Schema
    for rel_path, allowed_roots in EXPECTED_PSPX_XML_ROOTS.items():
        raw = xml_payloads.get(rel_path)
        if raw is None:
            continue
        try:
            xml_root = ET.fromstring(raw.decode("utf-8-sig", errors="replace"))
            tag = xml_root.tag.split("}", 1)[-1]
            if tag not in allowed_roots:
                errors.append(
                    f"{pspx_path.name} {rel_path} has non-native root <{tag}> "
                    f"(expected one of {sorted(allowed_roots)})"
                )
        except ET.ParseError as exc:
            errors.append(f"{pspx_path.name} {rel_path} XML parse error: {exc}")

    return errors


def _check_thumbnails(
    libs_dir: Path,
    catalog_stem: str,
    family_ids: set[str],
) -> dict[str, Any]:
    """Verify 4-size thumbnail directory completeness and zero orphan PNGs."""
    thumb_dir = libs_dir / catalog_stem
    errors: list[str] = []
    size_counts: dict[str, int] = {}
    missing_by_size: dict[str, list[str]] = {}
    orphans_by_size: dict[str, list[str]] = {}

    if not thumb_dir.is_dir():
        errors.append(f"Missing thumbnail directory: {catalog_stem}/")
        return {
            "dir_exists": False,
            "size_counts": {},
            "missing_count": len(family_ids) * len(THUMBNAIL_SIZES),
            "orphan_count": 0,
            "errors": errors,
        }

    total_missing = 0
    total_orphans = 0
    for sz in THUMBNAIL_SIZES:
        sub = thumb_dir / sz
        if not sub.is_dir():
            errors.append(f"Missing thumbnail size subdir: {catalog_stem}/{sz}/")
            size_counts[sz] = 0
            total_missing += len(family_ids)
            continue

        pngs = sorted(sub.glob("*.png"))
        size_counts[sz] = len(pngs)
        found_guids: set[str] = set()
        orphans: list[str] = []
        for png in pngs:
            m = UUID_RE.search(png.name)
            if not m:
                orphans.append(png.name)
                continue
            guid = m.group(1).lower()
            if guid not in family_ids:
                orphans.append(png.name)
            else:
                found_guids.add(guid)

        missing = sorted(family_ids - found_guids)
        if missing:
            missing_by_size[sz] = missing[:10]
            total_missing += len(missing)
        if orphans:
            orphans_by_size[sz] = orphans[:10]
            total_orphans += len(orphans)

    if total_missing:
        errors.append(
            f"Thumbnail dir '{catalog_stem}' missing {total_missing} PNG(s) across 4 sizes "
            f"(samples: {missing_by_size})"
        )
    if total_orphans:
        errors.append(
            f"Thumbnail dir '{catalog_stem}' has {total_orphans} orphan PNG(s) "
            f"(samples: {orphans_by_size})"
        )

    return {
        "dir_exists": True,
        "size_counts": size_counts,
        "missing_count": total_missing,
        "orphan_count": total_orphans,
        "errors": errors,
    }


def _check_manifests(libs_dir: Path, repo_root: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Validate any remaining ``*.manifest.json`` in ``_libs``."""
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    for mf in sorted(libs_dir.glob("*.manifest.json")):
        entry: dict[str, Any] = {"file": mf.name, "mismatches": 0, "missing": 0, "checked": 0}
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Manifest {mf.name} invalid JSON: {exc}")
            results.append(entry)
            continue

        # Support both {"files": {"rel/path": "sha256", ...}} and list-of-dicts shapes
        files_map: dict[str, str] = {}
        if isinstance(data, dict):
            raw_files = data.get("files")
            if isinstance(raw_files, dict):
                for k, v in raw_files.items():
                    if isinstance(v, str):
                        files_map[k] = v
                    elif isinstance(v, dict) and isinstance(v.get("sha256"), str):
                        files_map[k] = v["sha256"]
            elif isinstance(raw_files, list):
                for item in raw_files:
                    if isinstance(item, dict) and item.get("path") and item.get("sha256"):
                        files_map[str(item["path"])] = str(item["sha256"])

        for rel_path, expected_hash in files_map.items():
            entry["checked"] += 1
            cand = repo_root / rel_path
            if not cand.is_file():
                cand = libs_dir / rel_path
            if not cand.is_file():
                entry["missing"] += 1
                continue
            if _sha256(cand).lower() != expected_hash.lower():
                entry["mismatches"] += 1

        if entry["missing"] or entry["mismatches"]:
            errors.append(
                f"Stale manifest {mf.name}: missing={entry['missing']}, "
                f"hash_mismatches={entry['mismatches']} (cleanable via rebuild_libraries.py --apply)"
            )
        results.append(entry)

    return results, errors


def audit_libraries(
    repo_root: Path,
    libs_dir: Path | None = None,
    scripts_root: Path | None = None,
    strict_coverage: bool = True,
    skip_script_check: bool = False,
) -> dict[str, Any]:
    """Run full audit on ``libs_dir`` and return structured report dict."""
    repo_root = repo_root.resolve()
    libs_dir = (libs_dir or (repo_root / "pyscripts" / "_libs")).resolve()

    global_errors: list[str] = []
    global_warnings: list[str] = []
    known_exemptions: list[str] = []

    if not libs_dir.is_dir():
        return {
            "ok": False,
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "libs_dir": str(libs_dir),
            "summary": {"errors": 1, "warnings": 0, "catalogs": 0, "specs": 0},
            "global_errors": [f"Libraries directory does not exist: {libs_dir}"],
            "global_warnings": [],
            "known_exemptions": [],
            "catalogs": {},
            "specs": {},
            "thumbnails": {},
            "manifests": [],
        }

    known_scripts = discover_known_scripts(repo_root, scripts_root=scripts_root)

    pcat_files = sorted(
        p for p in libs_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".pcat", ".acat"}
    )
    pspc_files = sorted(
        p for p in libs_dir.iterdir()
        if p.is_file() and p.suffix.lower() == ".pspc"
    )
    pspx_files = sorted(
        p for p in libs_dir.iterdir()
        if p.is_file() and p.suffix.lower() == ".pspx"
    )

    if not pcat_files:
        global_errors.append("No .pcat/.acat files found in _libs")
    if not pspc_files:
        global_errors.append("No .pspc files found in _libs")

    # 1. Audit all catalogs
    catalog_reports: dict[str, Any] = {}
    catalogs_by_repo_name: dict[str, dict[str, Any]] = {}
    catalog_stems: set[str] = set()

    for pcat in pcat_files:
        rep = _check_sqlite_db(
            pcat, "pcat", known_scripts, skip_script_check=skip_script_check
        )
        catalog_stems.add(pcat.stem)
        if rep["repo_name"]:
            catalogs_by_repo_name[rep["repo_name"]] = rep
        # Also allow lookup by stem in case RepositoryDescriptor.Name == stem
        catalogs_by_repo_name.setdefault(pcat.stem, rep)

        # Coverage check if standard project catalog
        if strict_coverage and pcat.name in EXPECTED_LIBRARY_SPECS:
            exp = EXPECTED_LIBRARY_SPECS[pcat.name]
            if "exact_rows" in exp and rep["rows"] != exp["exact_rows"]:
                rep["errors"].append(
                    f"Row count mismatch: actual={rep['rows']}, expected={exp['exact_rows']}"
                )
            if "exact_templates" in exp and rep["templates"] != exp["exact_templates"]:
                rep["errors"].append(
                    f"Template count mismatch: actual={rep['templates']}, expected={exp['exact_templates']}"
                )
            if "min_templates" in exp and rep["templates"] < exp["min_templates"]:
                rep["errors"].append(
                    f"Template count below minimum: actual={rep['templates']}, min={exp['min_templates']}"
                )
            # 桥架直段功能门禁：必须包含 Sleeve 类且挂有 CT_STRAIGHT 模板，防止回归成 Pipe-only 导致 PYTRAYCONV 失效
            if pcat.name == "P3dPyPadCableTray.pcat":
                _check_cabletray_sleeve(pcat, rep["errors"])

        # Check GF exemption note
        if pcat.name.startswith("P3dPyPadGF") or pcat.name.startswith("GF_"):
            known_exemptions.append(
                f"{pcat.name}: GF_BallValve_Pneumatic_PPA is a single-row whitelist script exempt from source GF catalog"
            )

        known_exemptions.extend(rep["exemptions"])
        catalog_reports[pcat.name] = rep

    # 2. Audit all specs + cross-link to catalogs + OPC ZIP .pspx
    spec_reports: dict[str, Any] = {}
    pspc_stems = {p.stem for p in pspc_files}
    pspx_stems = {p.stem for p in pspx_files}

    for orphan_pspx in sorted(pspx_stems - pspc_stems):
        global_errors.append(f"Orphan .pspx without matching .pspc: {orphan_pspx}.pspx")

    for pspc in pspc_files:
        rep = _check_sqlite_db(
            pspc, "pspc", known_scripts, skip_script_check=skip_script_check
        )

        # Cross-link check: CatalogId -> pcat.RepositoryDescriptor.Name; CatalogPartFamilyId -> pcat.PartFamilyId
        missing_cat_ids: set[str] = set()
        broken_family_links: dict[str, int] = defaultdict(int)
        empty_cat_id = 0
        empty_cat_fid = 0

        for cat_id, cat_fid, tpl_str in rep["spec_catalog_links"]:
            if not cat_id:
                empty_cat_id += 1
                continue
            target_cat = catalogs_by_repo_name.get(cat_id)
            if target_cat is None:
                missing_cat_ids.add(cat_id)
                continue
            if not cat_fid:
                empty_cat_fid += 1
                continue
            if cat_fid not in target_cat["family_ids"]:
                broken_family_links[f"{cat_id}:{tpl_str or cat_fid}"] += 1

        if empty_cat_id:
            rep["errors"].append(f"{empty_cat_id} spec rows have empty CatalogId")
        if missing_cat_ids:
            rep["errors"].append(
                f"Spec CatalogId not found in same-package .pcat RepositoryDescriptor.Name: {sorted(missing_cat_ids)}"
            )
        if empty_cat_fid:
            rep["errors"].append(f"{empty_cat_fid} spec rows have empty CatalogPartFamilyId")
        if broken_family_links:
            rep["errors"].append(
                f"Broken CatalogPartFamilyId links ({sum(broken_family_links.values())} rows): "
                f"{dict(list(sorted(broken_family_links.items()))[:10])}"
            )

        # Check companion .pspx OPC ZIP
        pspx_path = libs_dir / f"{pspc.stem}.pspx"
        pspx_errs = _check_pspx(pspx_path, pspc.name)
        rep["pspx_valid"] = len(pspx_errs) == 0
        rep["errors"].extend(pspx_errs)

        # 跨库 PnPGuid 零冲突校验（防止 Spec Editor 同时打开等级库与关联元件库时假死）
        linked_cat_names = sorted({cat_id for cat_id, _, _ in rep["spec_catalog_links"] if cat_id})
        for cat_id in linked_cat_names:
            target_cat = catalogs_by_repo_name.get(cat_id)
            if target_cat is None:
                continue
            ov_base = len(rep.get("base_guids", set()) & target_cat.get("base_guids", set()))
            ov_pp = len(rep.get("pp_guids", set()) & target_cat.get("pp_guids", set()))
            if ov_base or ov_pp:
                rep["errors"].append(
                    f"Cross-DB PnPGuid collision with '{target_cat['file']}': "
                    f"PnPBase={ov_base}, PartPort={ov_pp} (causes Spec Editor freeze)"
                )

        # Coverage check if standard project spec (按主元件口径核对，排除自动补齐的 Fasteners)
        if strict_coverage and pspc.name in EXPECTED_LIBRARY_SPECS:
            exp = EXPECTED_LIBRARY_SPECS[pspc.name]
            if "exact_rows" in exp and rep["part_rows"] != exp["exact_rows"]:
                rep["errors"].append(
                    f"Row count mismatch: actual={rep['part_rows']}, expected={exp['exact_rows']}"
                )
            if "exact_templates" in exp and rep["part_templates"] != exp["exact_templates"]:
                rep["errors"].append(
                    f"Template count mismatch: actual={rep['part_templates']}, expected={exp['exact_templates']}"
                )
            if "min_templates" in exp and rep["part_templates"] < exp["min_templates"]:
                rep["errors"].append(
                    f"Template count below minimum: actual={rep['part_templates']}, min={exp['min_templates']}"
                )
            # 桥架等级库功能门禁：必须包含 Sleeve 类且挂有 CT_STRAIGHT 模板
            if pspc.name == "P3dPyPadCableTray.pspc":
                _check_cabletray_sleeve(pspc, rep["errors"])

        known_exemptions.extend(rep["exemptions"])
        spec_reports[pspc.name] = rep

    # 3. Audit thumbnail directories
    thumb_reports: dict[str, Any] = {}
    for pcat in pcat_files:
        cat_rep = catalog_reports[pcat.name]
        t_rep = _check_thumbnails(libs_dir, pcat.stem, cat_rep["family_ids"])
        thumb_reports[pcat.stem] = t_rep

    # 检查是否存在无匹配 .pcat 的孤立目录（允许 CPak Common 标准子目录 CustomScripts/equipment）
    for child in sorted(libs_dir.iterdir()):
        if child.is_dir() and not child.name.startswith("."):
            if child.name not in catalog_stems and child.name not in ALLOWED_CPAK_SUBDIRS:
                global_errors.append(
                    f"Orphan directory in _libs with no matching .pcat: {child.name}/"
                )

    # 4. Audit any remaining *.manifest.json
    manifest_reports, manifest_errors = _check_manifests(libs_dir, repo_root)
    global_errors.extend(manifest_errors)

    # Strip non-JSON-serializable internal sets/lists before returning
    total_errors = len(global_errors)
    total_warnings = len(global_warnings)
    for name, rep in catalog_reports.items():
        total_errors += len(rep["errors"])
        total_warnings += len(rep["warnings"])
        rep.pop("family_ids", None)
        rep.pop("family_classes", None)
        rep.pop("base_guids", None)
        rep.pop("pp_guids", None)
        rep.pop("spec_catalog_links", None)
    for name, rep in spec_reports.items():
        total_errors += len(rep["errors"])
        total_warnings += len(rep["warnings"])
        rep.pop("family_ids", None)
        rep.pop("family_classes", None)
        rep.pop("base_guids", None)
        rep.pop("pp_guids", None)
        rep.pop("spec_catalog_links", None)
    for stem, t_rep in thumb_reports.items():
        total_errors += len(t_rep["errors"])

    return {
        "ok": total_errors == 0,
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
        "libs_dir": str(libs_dir),
        "known_scripts_count": len(known_scripts),
        "summary": {
            "errors": total_errors,
            "warnings": total_warnings,
            "catalogs": len(catalog_reports),
            "specs": len(spec_reports),
            "thumbnail_dirs": len(thumb_reports),
            "manifests": len(manifest_reports),
        },
        "global_errors": global_errors,
        "global_warnings": global_warnings,
        "known_exemptions": sorted(set(known_exemptions)),
        "catalogs": catalog_reports,
        "specs": spec_reports,
        "thumbnails": thumb_reports,
        "manifests": manifest_reports,
    }


def _check_cabletray_sleeve(db_path: Path, errors: list[str]) -> None:
    """校验桥架库包含 Sleeve(Custom) 直段与 CT_STRAIGHT 模板，避免回归导致 PYTRAYCONV 报未找到直段。"""
    try:
        con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            sleeve_cnt = con.execute(
                "SELECT COUNT(*) FROM PnPBase WHERE PnPClassName='Sleeve'"
            ).fetchone()[0]
            ct_straight_cnt = con.execute(
                "SELECT COUNT(*) FROM EngineeringItems e "
                "JOIN PnPBase b ON e.PnPID = b.PnPID "
                "WHERE b.PnPClassName='Sleeve' AND e.ContentGeometryTemplate='CT_STRAIGHT'"
            ).fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error as exc:
        errors.append(f"CableTray Sleeve gate failed to inspect DB: {exc}")
        return
    if sleeve_cnt <= 0:
        errors.append("CableTray missing Sleeve straight rows (PYTRAYCONV requires Sleeve/Coupling)")
    if ct_straight_cnt <= 0:
        errors.append("CableTray Sleeve missing ContentGeometryTemplate='CT_STRAIGHT'")


def _print_console_summary(report: dict[str, Any]) -> None:
    s = report["summary"]
    status = "PASS" if report["ok"] else "FAIL"
    print(f"=== Library Audit [{status}] ===")
    print(
        f"Dir: {report['libs_dir']} | Catalogs: {s['catalogs']} | Specs: {s['specs']} "
        f"| Errors: {s['errors']} | Warnings: {s['warnings']}"
    )
    if report["global_errors"]:
        print("\n[Global Errors]")
        for e in report["global_errors"]:
            print(f"  - {e}")
    for section, title in (("catalogs", "Catalogs"), ("specs", "Specs")):
        print(f"\n[{title}]")
        for name, rep in report[section].items():
            mark = "OK" if not rep["errors"] else f"ERR({len(rep['errors'])})"
            print(
                f"  {mark:7s} {name}: rows={rep['rows']}, families={rep['families']}, "
                f"templates={rep['templates']}"
            )
            for e in rep["errors"]:
                print(f"          ! {e}")
    print("\n[Thumbnails]")
    for stem, t_rep in report["thumbnails"].items():
        mark = "OK" if not t_rep["errors"] else f"ERR({len(t_rep['errors'])})"
        print(
            f"  {mark:7s} {stem}: counts={t_rep['size_counts']}, "
            f"missing={t_rep['missing_count']}, orphans={t_rep['orphan_count']}"
        )
        for e in t_rep["errors"]:
            print(f"          ! {e}")
    if report["known_exemptions"]:
        print("\n[Known Exemptions]")
        for ex in report["known_exemptions"]:
            print(f"  * {ex}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit pyscripts/_libs Plant 3D catalogs, specs, pspx, and thumbnails."
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=REPO_ROOT_DEFAULT,
        help="Repository root directory (default: repo root)",
    )
    parser.add_argument(
        "--libs-dir",
        type=Path,
        default=None,
        help="Override _libs directory (default: <repo>/pyscripts/_libs)",
    )
    parser.add_argument(
        "--scripts-dir",
        type=Path,
        default=None,
        help="Override custom_scripts directory (default: <repo>/pyscripts/custom_scripts)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        help="Output JSON report path (default: <repo>/.tmp/gemini_libs/audit_report.json)",
    )
    parser.add_argument(
        "--no-strict-coverage",
        action="store_true",
        help="Skip exact row/template count assertions for standard project libraries",
    )
    parser.add_argument(
        "--skip-script-check",
        action="store_true",
        help="Skip verifying ContentGeometryTemplate against repo script files",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo.resolve()
    report_path = args.report or (repo_root / ".tmp" / "gemini_libs" / "audit_report.json")

    report = audit_libraries(
        repo_root=repo_root,
        libs_dir=args.libs_dir,
        scripts_root=args.scripts_dir,
        strict_coverage=not args.no_strict_coverage,
        skip_script_check=args.skip_script_check,
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _print_console_summary(report)
    print(f"\nReport written to: {report_path}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
