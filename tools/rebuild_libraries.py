#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild and repair P3dPyPad project catalog/spec libraries in pyscripts/_libs.

Rebuilds from pyscripts/custom_scripts/** + companion CSVs using plant3d_manifold.catalog.store:
  - Custom: P3dPyPad Pipes and Fittings Catalog.pcat (non-Valve, 148/1700),
            P3dPyPad Valves Catalog.pcat (Valve, 74/582),
            P3dPyPadCustom.pspc/.pspx (union, 222/2282)
  - Standalone: P3dPyPadSHXI (14/358), P3dPyPadCableTray (23/317),
                P3dPyPadPESF (7/95), P3dPyPadPERK (13/177), P3dPyPadFRP (14/401)
  - YOULI: P3dPyPadYLPVC.pcat (519 rows: 248 CPVC + 248 UPVC + 23 shared),
           P3dPyPadYLCPVC.pspc/.pspx (271 rows),
           P3dPyPadYLUPVC.pspc/.pspx (271 rows)
  - GF / Hershey (P3dPyPadGF / P3dPyPadHSCPVC*): NEVER rebuilt from script; left untouched (verified only).

Default mode is dry-run (plan only, no files modified). Pass --apply to backup and write.
"""
import argparse
import copy
import csv
import datetime
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from plant3d_manifold.catalog import store
from plant3d_manifold.catalog.model import inspect_script, stable_uuid

PIPES_CATALOG_NAME = "P3dPyPad Pipes and Fittings Catalog"
VALVES_CATALOG_NAME = "P3dPyPad Valves Catalog"
CUSTOM_SPEC_NAME = "P3dPyPadCustom"

THUMB_SIZES = (32, 64, 200, 640)

# SHXI 全部 CSV 已补齐真实导管外径 NominalDiameter/MatchingPipeOd，不再允许零口径豁免
SHXI_ALLOW_ZERO_DN = frozenset()

# Library definitions for standalone folder-based libraries.
STANDALONE_LIBS = (
    {
        "key": "shxi",
        "folder": "08_shxi_lok",
        "catalog": "P3dPyPadSHXI",
        "spec": "P3dPyPadSHXI",
        "description_cat": "P3dPyPad SHXI-LOK 卡套仪表管件与阀门元件库",
        "description_spec": "P3dPyPad SHXI-LOK 卡套仪表等级库",
        "allow_zero_dn": SHXI_ALLOW_ZERO_DN,
    },
    {
        "key": "cabletray",
        "folder": "09_cable_tray",
        "catalog": "P3dPyPadCableTray",
        "spec": "P3dPyPadCableTray",
        "description_cat": "P3dPyPad 电缆桥架元件库",
        "description_spec": "P3dPyPad 电缆桥架等级库",
        "allow_zero_dn": frozenset(),
    },
    {
        "key": "pesf",
        "folder": "10_PE_socket_fusion",
        "catalog": "P3dPyPadPESF",
        "spec": "P3dPyPadPESF",
        "description_cat": "P3dPyPad PE 承插热熔管件元件库",
        "description_spec": "P3dPyPad PE 承插热熔等级库",
        "allow_zero_dn": frozenset(),
    },
    {
        "key": "perk",
        "folder": "11_PE_pipe_rack",
        "catalog": "P3dPyPadPERK",
        "spec": "P3dPyPadPERK",
        "description_cat": "P3dPyPad PE 管骨架/电熔管件元件库",
        "description_spec": "P3dPyPad PE 管骨架/电熔等级库",
        "allow_zero_dn": frozenset(),
    },
    {
        "key": "frp",
        "folder": "12_FRP_HGT21633",
        "catalog": "P3dPyPadFRP",
        "spec": "P3dPyPadFRP",
        "description_cat": "P3dPyPad FRP 玻璃钢管件元件库 (HG/T 21633)",
        "description_spec": "P3dPyPad FRP 玻璃钢等级库 (HG/T 21633)",
        "allow_zero_dn": frozenset(),
    },
)

CUSTOM_SOURCE_FOLDERS = frozenset({
    "01_flanges",
    "02_pipe_fittings",
    "03_valves",
    "04_instruments",
    "05_supports",
    "07_specialty",
})

STALE_MANIFEST_FILES = (
    "08_shxi_lok.manifest.json",
    "10_PE_socket_fusion.manifest.json",
    "11_PE_pipe_rack.manifest.json",
    "12_FRP_HGT21633.manifest.json",
)

# Extra fallback DDL for minimal mock donors in unit tests.
_EXTRA_FALLBACK_SQL = {
    "PipeRunComponent": 'CREATE TABLE "PipeRunComponent"("PnPID" integer, Primary key ("PnPID"))',
    "Flange": 'CREATE TABLE "Flange"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Coupling": 'CREATE TABLE "Coupling"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Strainer": 'CREATE TABLE "Strainer"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Gasket": 'CREATE TABLE "Gasket"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
}

_DN_PAIR_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)\s*[xX×]\s*(?:DN\s*)?(\d+(?:\.\d+)?)", re.IGNORECASE)
_DN_SINGLE_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)", re.IGNORECASE)


def _write_opc_pspx(dest: Path, pspx_donor: str, spec_file: str) -> None:
    """Write a valid OPC/ZIP .pspx package referencing spec_file, with populated branchtable.xml."""
    if pspx_donor and os.path.isfile(pspx_donor) and zipfile.is_zipfile(pspx_donor):
        store._write_pspx(str(dest), pspx_donor, spec_file)
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        files = {
            "_rels/.rels": (
                '<?xml version="1.0" encoding="utf-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Type="Plant/Specification/BranchTable" Target="/content/branchtable.xml" Id="PlantBranchTable" />'
                '<Relationship Type="Plant/Specification/PartPriorities" Target="/content/PartUsePriorities.xml" Id="PlantPartPriorities" />'
                '<Relationship Type="Plant/Specification/SpecNotes" Target="/content/SpecNotes.xml" Id="PlantSpecNotes" />'
                '<Relationship Type="Plant/Specification/SpecSheetSettings" Target="/content/SpecSheetSettings.xml" Id="PlantSpecSheetSettings" />'
                f'<Relationship Type="Plant/Specification/Data" Target="{spec_file}" TargetMode="External" Id="PlantSpecContent" />'
                "</Relationships>"
            ),
            "[Content_Types].xml": (
                '<?xml version="1.0" encoding="utf-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="xml" ContentType="text/xml" />'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />'
                "</Types>"
            ),
            "content/branchtable.xml": store._EMPTY_BRANCHTABLE_XML,
            "content/PartUsePriorities.xml": store._EMPTY_PRIORITIES_XML,
            "content/SpecNotes.xml": store._EMPTY_NOTES_XML,
            "content/SpecSheetSettings.xml": (
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<SpecSheetSettings xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
                ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
                "  <RangeDelimiter>到</RangeDelimiter>\n"
                "  <DisplayHeaders>false</DisplayHeaders>\n"
                "  <SpecSheetGrouping>0</SpecSheetGrouping>\n"
                "  <SpecSheetUnits>Undefined</SpecSheetUnits>\n"
                "  <ClassOrder />\n  <AliasNames />\n  <HiddenNames />\n"
                "</SpecSheetSettings>"
            ),
        }
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for arcname, content in files.items():
                zf.writestr(arcname, content.encode("utf-8"))

    # 若同目录下存在对应的 .pspc，自动根据实际三通/支管座/异径管生成真实支管表
    pspc_path = dest.parent / spec_file
    if pspc_path.is_file():
        try:
            from plant3d_manifold.catalog.branchtable import update_pspx_branchtable
            update_pspx_branchtable(str(pspc_path), str(dest))
        except Exception as exc:
            print(f"[warn] branchtable generation failed for {dest.name}: {exc}")


def normalize_job_sizes(job: dict, allow_zero_dn: frozenset = frozenset()) -> dict:
    """Normalize port NominalDiameter / MatchingPipeOd without mutating script geometry.

    Ensures:
      - Non-exempt templates get positive S1 NominalDiameter (deriving from PartNumber DNxx
        or positive diameter call parameters when CSV lacks explicit DN/D).
      - Multi-port templates (S2..S4) inherit S1 NominalDiameter/OD when DN2/D2 are omitted,
        or parse DN1xDN2 from PartNumber when available.
    """
    job = copy.deepcopy(job)
    stem = job.get("stem", "")
    exempt = stem in allow_zero_dn

    for size in job.get("sizes") or []:
        preset = str(size.get("preset") or "")
        call = size.get("call") or {}
        nominals = list(size.get("nominals") or [0.0])
        ods = list(size.get("ods") or [0.0])

        m_pair = _DN_PAIR_RE.search(preset)
        m_single = _DN_SINGLE_RE.search(preset)

        if not exempt and (nominals[0] is None or float(nominals[0]) <= 0.0):
            derived = None
            if m_pair:
                derived = float(m_pair.group(1))
            elif m_single:
                derived = float(m_single.group(1))
            else:
                for key in ("D", "D1", "D_BASE", "DO", "DI", "ID1", "OD", "D_OUT", "D_IN", "D_FL", "D_BODY", "B", "W"):
                    val = call.get(key)
                    if val is not None:
                        try:
                            fv = float(val)
                            if fv > 0.0:
                                derived = fv
                                break
                        except (TypeError, ValueError):
                            pass
            if derived is not None and derived > 0.0:
                nominals[0] = derived

        if not exempt and (ods[0] is None or float(ods[0]) <= 0.0) and float(nominals[0] or 0.0) > 0.0:
            ods[0] = float(nominals[0])

        for idx in range(1, len(nominals)):
            if not exempt and (nominals[idx] is None or float(nominals[idx]) <= 0.0):
                if idx == 1 and m_pair:
                    nominals[idx] = float(m_pair.group(2))
                elif float(nominals[0] or 0.0) > 0.0:
                    nominals[idx] = float(nominals[0])
            if not exempt and (ods[idx] is None or float(ods[idx]) <= 0.0):
                if float(nominals[idx] or 0.0) > 0.0:
                    ods[idx] = float(nominals[idx])
                elif float(ods[0] or 0.0) > 0.0:
                    ods[idx] = float(ods[0])

        size["nominals"] = nominals
        size["ods"] = ods

    return job


def _read_csv_rows(csv_path: str) -> list:
    if not csv_path or not os.path.isfile(csv_path):
        return []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def derive_youli_variants(job: dict) -> dict:
    """Derive YOULI catalog/spec variants from a YOULI_* script job and its CSV.

    Returns dict:
      - shared: bool (True for EPDM gasket & GFPP clip; single family shared by both specs)
      - cpvc_job: job dict for CPVC (or shared job when shared=True)
      - upvc_job: job dict for UPVC (None when shared=True)
    """
    base_job = normalize_job_sizes(job)
    csv_rows = _read_csv_rows(base_job.get("csv_path", ""))
    first_mc = (csv_rows[0].get("MaterialCode") or "").strip().upper() if csv_rows else ""
    first_pfld = (csv_rows[0].get("PartFamilyLongDesc") or "").strip() if csv_rows else ""

    if first_mc and first_mc != "CPVC":
        shared_job = copy.deepcopy(base_job)
        if first_pfld:
            shared_job["tooltip"] = first_pfld[:255]
        return {"shared": True, "cpvc_job": shared_job, "upvc_job": None}

    cpvc_job = copy.deepcopy(base_job)
    upvc_job = copy.deepcopy(base_job)
    # 直管统一设为变长（Length=0, UseFixedLength=0），避免弯头连接处按固定 4000mm 截断残留短管
    for _job in (cpvc_job, upvc_job):
        if _job.get("pnp_class") == "Pipe":
            for _sz in _job.get("sizes") or []:
                _sz["pipe_length"] = 0.0
                _sz["use_fixed_length"] = 0

    pfld_base = first_pfld or base_job.get("tooltip") or base_job["stem"]
    if "(GB/T 18998 / GB/T 4219)" in pfld_base:
        cpvc_pfld = pfld_base.replace("(GB/T 18998 / GB/T 4219)", "(CPVC, GB/T 18998)")
        upvc_pfld = pfld_base.replace("(GB/T 18998 / GB/T 4219)", "(UPVC, GB/T 4219)")
    else:
        cpvc_pfld = pfld_base if "CPVC" in pfld_base else f"{pfld_base} (CPVC, GB/T 18998)"
        upvc_pfld = pfld_base.replace("CPVC", "UPVC") if "CPVC" in pfld_base else f"{pfld_base} (UPVC, GB/T 4219)"

    cpvc_job["tooltip"] = cpvc_pfld[:255]
    upvc_job["tooltip"] = upvc_pfld[:255]

    for idx, (c_size, u_size) in enumerate(zip(cpvc_job["sizes"], upvc_job["sizes"])):
        raw_row = csv_rows[idx] if idx < len(csv_rows) else {}
        base_code = (c_size.get("item_code") or c_size["preset"]).strip()
        if base_code.endswith("_CPVC"):
            base_code = base_code[:-5]

        # CPVC
        c_size["material"] = "CPVC 工业级氯化聚氯乙烯"
        c_size["material_code"] = "CPVC"
        c_size["standard"] = "GB/T 18998"
        c_size["item_code"] = f"{base_code}_CPVC"[:255]
        if "CPVC" not in c_size["long"]:
            c_size["long"] = (c_size["long"] + " CPVC")[:255]

        # UPVC
        u_size["material"] = "UPVC 工业级硬聚氯乙烯"
        u_size["material_code"] = "UPVC"
        u_size["standard"] = "GB/T 4219"
        u_size["item_code"] = f"{base_code}_UPVC"[:255]
        u_size["long"] = c_size["long"].replace("CPVC", "UPVC")[:255]
        raw_wu = (raw_row.get("Weight_UPVC") or "").strip()
        if raw_wu:
            try:
                u_size["weight"] = float(raw_wu)
            except ValueError:
                pass

    return {"shared": False, "cpvc_job": cpvc_job, "upvc_job": upvc_job}


def collect_script_groups(scripts_root: Path) -> dict:
    """Scan pyscripts/custom_scripts and partition scripts into target library groups."""
    groups = {
        "custom_pipes": [],
        "custom_valves": [],
        "shxi": [],
        "cabletray": [],
        "pesf": [],
        "perk": [],
        "frp": [],
        "youli": [],
        "equipment": [],
        "gf_hershey": [],
    }
    folder_to_key = {cfg["folder"]: cfg["key"] for cfg in STANDALONE_LIBS}

    for py_path in sorted(scripts_root.glob("*/*.py")):
        folder = py_path.parent.name
        stem = py_path.stem
        if stem.startswith("_") or stem.startswith("P3D_") or folder == "p3d_cad_ext":
            continue
        job = inspect_script(str(py_path))
        if folder == "06_equipment":
            groups["equipment"].append(job)
            continue
        if folder == "13_GF_Hershey":
            groups["gf_hershey"].append(job)
            continue
        if job.get("skip_reason"):
            raise RuntimeError(f"Script skipped unexpectedly: {py_path} ({job['skip_reason']})")
        if folder in folder_to_key:
            groups[folder_to_key[folder]].append(job)
        elif stem.startswith("YOULI_"):
            groups["youli"].append(job)
        elif folder in CUSTOM_SOURCE_FOLDERS:
            if job["pnp_class"] == "Valve":
                groups["custom_valves"].append(job)
            else:
                groups["custom_pipes"].append(job)
    return groups


def _load_schema_sql(schema_donor: str) -> dict:
    schema_sql = {}
    if schema_donor and os.path.isfile(schema_donor):
        donors = [schema_donor]
        donor_dir = os.path.dirname(schema_donor)
        for extra_name in (
            "CustomParts Metric Catalog.pcat",
            "Instrumentation Metric.pcat",
            "SUPPORTS Catalog metric.acat",
        ):
            cand = os.path.join(donor_dir, extra_name)
            if os.path.isfile(cand) and os.path.normcase(cand) != os.path.normcase(schema_donor):
                donors.append(cand)
        for dpath in donors:
            try:
                con = sqlite3.connect(dpath)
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
    schema_sql["Valve"] = store._VALVE_CATALOG_SQL
    return schema_sql


def _resolve_donors(plant_root: Path) -> dict:
    """Resolve Plant 3D metric catalog/spec/pspx donor files from plant_root."""
    info = store.domain_info("piping")
    pr = str(plant_root)
    cat_donor = store.donor_file(pr, info["catalog_donor"])
    spec_donor = store.donor_file(pr, info["spec_donor"])
    pspx_donor = store.donor_file(pr, info["pspx_donor"])
    schema_donor = store.donor_file(pr, info["schema_donor"])

    # Fallback: if plant_root directly contains any standard .pcat/.pspc/.pspx
    if not os.path.isfile(cat_donor):
        for cand in sorted(plant_root.glob("*.pcat")):
            cat_donor = str(cand)
            schema_donor = str(cand)
            break
    if not os.path.isfile(spec_donor):
        for cand in sorted(plant_root.glob("*.pspc")):
            spec_donor = str(cand)
            break
    if not os.path.isfile(pspx_donor):
        for cand in sorted(plant_root.glob("*.pspx")):
            if zipfile.is_zipfile(cand):
                pspx_donor = str(cand)
                break

    if not os.path.isfile(cat_donor):
        raise FileNotFoundError(f"Cannot locate Plant 3D catalog donor under: {plant_root}")
    if not os.path.isfile(spec_donor):
        raise FileNotFoundError(f"Cannot locate Plant 3D spec donor under: {plant_root}")

    return {
        "catalog_donor": cat_donor,
        "spec_donor": spec_donor,
        "pspx_donor": pspx_donor if os.path.isfile(pspx_donor) else "",
        "schema_donor": schema_donor if os.path.isfile(schema_donor) else cat_donor,
    }


def _finalize_db(con: sqlite3.Connection, name: str, description: str, is_spec: bool = False) -> dict:
    """Ensure PnP views, valve actuator fields, flange fasteners, description, and integrity_check."""
    if description:
        con.execute(
            "UPDATE RepositoryDescriptor SET Name=?, Description=?",
            (name, f"P3dPyPad {description}" if "P3dPyPad" not in description else description),
        )
    store.clear_custom_designations(con)
    store.backfill_valve_actuator_fields(con)
    store.normalize_flange_ports_and_autoflange(con, name, is_spec=is_spec)
    fastener_info = {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}
    if is_spec:
        fastener_info = store.seed_flange_fasteners(con, name, is_spec=True)
    for (cls_name,) in con.execute("SELECT DISTINCT PnPClassName FROM PnPBase").fetchall():
        if cls_name and cls_name != "RepositoryDescriptor":
            store._ensure_pnp_view(con, cls_name, force_recreate=False)
    con.execute("COMMIT")
    try:
        con.execute("VACUUM")
    except sqlite3.Error:
        pass
    chk = con.execute("PRAGMA integrity_check").fetchone()[0]
    if chk != "ok":
        raise RuntimeError(f"PRAGMA integrity_check failed for {name}: {chk}")
    # 排除自动补齐的 Fasteners（Gasket/BoltSet），保持主元件统计口径稳定
    ei_cols = {r[1] for r in con.execute("PRAGMA table_info(EngineeringItems)").fetchall()}
    if "PartCategory" in ei_cols:
        part_filter = (
            "NOT (b.PnPClassName IN ('Gasket', 'BoltSet') AND e.PartCategory = 'Fasteners')"
        )
        rows = con.execute(
            f"SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID WHERE {part_filter}"
        ).fetchone()[0]
        tmpls = con.execute(
            f"SELECT COUNT(DISTINCT e.ContentGeometryTemplate) FROM EngineeringItems e "
            f"JOIN PnPBase b ON b.PnPID = e.PnPID "
            f"WHERE {part_filter} AND e.ContentGeometryTemplate IS NOT NULL AND TRIM(e.ContentGeometryTemplate) != ''"
        ).fetchone()[0]
        fams = con.execute(
            f"SELECT COUNT(DISTINCT e.PartFamilyId) FROM EngineeringItems e "
            f"JOIN PnPBase b ON b.PnPID = e.PnPID WHERE {part_filter}"
        ).fetchone()[0]
        fastener_rows = con.execute(
            "SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID "
            "WHERE b.PnPClassName IN ('Gasket', 'BoltSet') AND e.PartCategory = 'Fasteners'"
        ).fetchone()[0]
    else:
        rows = con.execute("SELECT COUNT(*) FROM EngineeringItems").fetchone()[0]
        tmpls = con.execute(
            "SELECT COUNT(DISTINCT ContentGeometryTemplate) FROM EngineeringItems "
            "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != ''"
        ).fetchone()[0]
        fams = con.execute("SELECT COUNT(DISTINCT PartFamilyId) FROM EngineeringItems").fetchone()[0]
        fastener_rows = 0
    return {
        "rows": rows,
        "templates": tmpls,
        "families": fams,
        "fastener_rows": fastener_rows,
        "fasteners_seeded": fastener_info,
    }


def _write_entries_to_db(
    dest: Path,
    donor: str,
    schema_sql: dict,
    name: str,
    description: str,
    is_spec: bool,
    entries: list,
) -> dict:
    """Write a list of family entries into a fresh .pcat or .pspc database.

    Each entry is a dict:
      - job: normalized job dict
      - family_uuid: UUID for PartFamilyId in this DB
      - catalog_family_uuid: UUID for CatalogPartFamilyId (spec only)
      - catalog_id: str for CatalogId (spec only)
      - id_namespace: str prefix for deterministic SizeRecordId / port UUIDs
    """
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
            family_uuid = entry["family_uuid"]
            cat_family_uuid = entry.get("catalog_family_uuid")
            cat_id = entry.get("catalog_id") or name
            ns = entry["id_namespace"]
            for size in job["sizes"]:
                part_id = alloc.next_base()
                size_uuid = stable_uuid(f"{ns}:size:{job['stem']}:{size['preset']}")
                store._insert_part(
                    con,
                    job,
                    size,
                    part_id,
                    family_uuid,
                    size_uuid,
                    cat_family_uuid,
                    is_spec,
                    cat_id,
                )
                if job["ports"] <= 1:
                    continue
                for port_idx in range(2, job["ports"] + 1):
                    port_id = alloc.next_base()
                    rel_id = alloc.next_rel()
                    port_uuid = stable_uuid(f"{ns}:port:{job['stem']}:{size['preset']}:S{port_idx}")
                    store._insert_port(con, job, size, part_id, port_id, rel_id, port_idx, port_uuid)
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


def _generate_catalog_thumbnails(
    pcat_path: Path,
    out_root: Path,
    script_path_by_stem: dict,
    missing_sources: list,
) -> int:
    """Generate <out_root>/<catalog_stem>/{32,64,200,640}/<PnPClassName>_<guid>_<size>.png."""
    thumb_root = out_root / pcat_path.stem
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

    copied = 0
    for pfid, pnp_class, stem in families:
        guid = str(uuid.UUID(bytes_le=pfid))
        py_path = script_path_by_stem.get(stem)
        src_dir = Path(py_path).parent if py_path else None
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
                # 原生 CPP 直管无 .py 源文件，回退复用项目主库同尺寸 Pipe_*.png 缩略图
                fallback_root = REPO_ROOT / "pyscripts" / "_libs" / PIPES_CATALOG_NAME
                for cand_sz in (sz, 200, 640, 64, 32):
                    cdir = fallback_root / str(cand_sz)
                    if cdir.is_dir():
                        matches = sorted(cdir.glob(f"Pipe_*_{cand_sz}.png"))
                        if matches:
                            src = matches[0]
                            break
            if src is not None:
                shutil.copy2(src, dst)
                copied += 1
            else:
                missing_sources.append(f"{pcat_path.stem}:{stem}:{sz}")
    return copied


def _snapshot_existing_stats(libs_dir: Path) -> dict:
    stats = {}
    if not libs_dir.is_dir():
        return stats
    for p in sorted(list(libs_dir.glob("*.pcat")) + list(libs_dir.glob("*.pspc"))):
        try:
            con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
            try:
                rows = con.execute("SELECT COUNT(*) FROM EngineeringItems").fetchone()[0]
                tmpls = con.execute(
                    "SELECT COUNT(DISTINCT ContentGeometryTemplate) FROM EngineeringItems "
                    "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != ''"
                ).fetchone()[0]
                fams = con.execute("SELECT COUNT(DISTINCT PartFamilyId) FROM EngineeringItems").fetchone()[0]
            finally:
                con.close()
            thumbs = 0
            if p.suffix == ".pcat":
                tdir = libs_dir / p.stem
                if tdir.is_dir():
                    thumbs = sum(1 for f in tdir.rglob("*.png") if f.is_file())
            stats[p.name] = {"rows": rows, "templates": tmpls, "families": fams, "thumbnails": thumbs}
        except sqlite3.Error:
            stats[p.name] = {"rows": -1, "templates": -1, "families": -1, "thumbnails": 0}
    return stats


def _make_cabletray_pipe_job(straight_job: dict) -> dict:
    """从 CT_STRAIGHT 镜像出 Pipe 类别直管族，供 PLANTPIPEADD 按桥架宽度绘制并避开法兰连接。"""
    pipe_job = copy.deepcopy(straight_job)
    pipe_job["group"] = "Pipe"
    pipe_job["domain"] = "piping"
    pipe_job["pnp_class"] = "Pipe"
    pipe_job["image"] = "Pipe"
    pipe_job["chain"] = ["PipeRunComponent", "Pipe"]
    pipe_job["category"] = "Pipe"
    pipe_job["first_port_endtypes"] = "BV"
    pipe_job["tooltip"] = "槽式电缆桥架布线直管（BV 端型，供 PLANTPIPEADD 绘制后用 PYTRAYCONV 转为 Sleeve 直段）"
    pipe_job["tooltip_short"] = "桥架布线直管"
    pipe_job["tooltip_long"] = pipe_job["tooltip"]
    for size in pipe_job.get("sizes") or []:
        # Pipe 必须使用与全部 CT_* 管件一致的 BV 端型（严禁 FL/WF，避免触发法兰/垫片/螺栓自动匹配）
        size["ends"] = ["BV" for _ in range(pipe_job["ports"])]
        # Pipe 不可标记 Custom，否则 PLANTPIPEADD 下拉列表与自动布管会过滤隐藏
        size["component_designation"] = None
        # 对齐 DIN/ASME/CustomParts 变长直管：Pipe.Length=0, UseFixedLength=0，避免弯头处按 2000mm 截断残留短管
        size["pipe_length"] = 0.0
        size["use_fixed_length"] = 0
        size["iso"] = "TYPE=PIPE"
        size["short"] = "桥架布线直管"
        size["preset"] = "CT_PIPE_" + str(size["preset"])
        size["item_code"] = size["preset"][:255]
        size["long"] = size["long"].replace("直通(C-01)", "布线直管")[:255]
    return pipe_job


_CABLETRAY_ELBOW_PRIORITY_ORDER = (
    "CT_ELBOW_H90",
    "CT_ELBOW_H90_R",
    "CT_ELBOW_V_UP",
    "CT_ELBOW_V_DOWN",
    "CT_ELBOW_VL_UP",
    "CT_ELBOW_VR_UP",
    "CT_ELBOW_VL_DOWN",
    "CT_ELBOW_VR_DOWN",
)


def _write_cabletray_pspx_priorities(pspx_path: Path, pspc_path: Path) -> None:
    """在 P3dPyPadCableTray.pspx 中写入弯通优先级，确保自动布管优先选用共面对称弯通，避免偏心弯通产生短管。"""
    import xml.sax.saxutils as saxutils

    con = sqlite3.connect(str(pspc_path))
    try:
        rows = con.execute(
            "SELECT DISTINCT e.NominalDiameter, e.ContentGeometryTemplate, "
            "e.PartFamilyLongDesc, e.PartFamilyId "
            "FROM EngineeringItems e JOIN Elbow el ON el.PnPID = e.PnPID "
            "WHERE e.NominalDiameter IS NOT NULL AND e.PartFamilyId IS NOT NULL"
        ).fetchall()
    finally:
        con.close()

    by_nd = {}
    for nd, tmpl, desc, pfid in rows:
        try:
            nd_key = round(float(nd), 3)
        except (TypeError, ValueError):
            continue
        guid_str = str(uuid.UUID(bytes_le=pfid))
        by_nd.setdefault(nd_key, {})[str(tmpl)] = (str(desc or tmpl), guid_str)

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        '  <PartUsePriorites>',
    ]
    for nd_key in sorted(by_nd):
        nd_txt = f"{nd_key:g}"
        fams = by_nd[nd_key]
        lines.append('    <PartTypeUsePriority>')
        lines.append('      <PartType>Elbow</PartType>')
        lines.append(f'      <ND Units="mm" Value="{nd_txt}" />')
        lines.append('      <IsResolved>true</IsResolved>')
        lines.append('      <PartFamilyUseOrder>')
        ordered = [t for t in _CABLETRAY_ELBOW_PRIORITY_ORDER if t in fams]
        ordered.extend(sorted(t for t in fams if t not in ordered))
        for tmpl in ordered:
            fname, fguid = fams[tmpl]
            lines.append(
                '        <PartFamilyName PartType="Elbow" '
                f'PartFamilyName={saxutils.quoteattr(fname)} '
                f'PartFamilyId="{fguid}" />'
            )
        lines.append('      </PartFamilyUseOrder>')
        lines.append('    </PartTypeUsePriority>')
    lines.append('  </PartUsePriorites>')
    lines.append('</SpecificationPartUsePriorities>')
    xml_bytes = "\n".join(lines).encode("utf-8")

    tmp_zip = pspx_path.with_suffix(".pspx.tmp")
    with zipfile.ZipFile(pspx_path, "r") as zin, zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        replaced = False
        for info in zin.infolist():
            norm = info.filename.replace("\\", "/").lower()
            data = zin.read(info.filename)
            if norm.endswith("partusepriorities.xml"):
                data = xml_bytes
                replaced = True
            elif norm.endswith("specsheetsettings.xml"):
                # 统一中文化范围分隔符，并按路由逻辑排序桥架类别（Pipe -> Sleeve -> Elbow -> Tee -> Cross -> Reducer）
                settings_txt = data.decode("utf-8-sig", errors="replace")
                settings_txt = settings_txt.replace("<RangeDelimiter>to</RangeDelimiter>", "<RangeDelimiter>到</RangeDelimiter>")
                class_order_xml = (
                    "  <ClassOrder>\n"
                    + "".join(
                        f"    <SpecSheetClassOrderItem>\n      <Key>Dummy</Key>\n      <Value>{cls}</Value>\n    </SpecSheetClassOrderItem>\n"
                        for cls in ("Pipe", "Sleeve", "Elbow", "Tee", "Cross", "Reducer")
                    )
                    + "  </ClassOrder>"
                )
                settings_txt = re.sub(
                    r"\s*<ClassOrder\s*/>|\s*<ClassOrder>.*?</ClassOrder>",
                    "\n" + class_order_xml,
                    settings_txt,
                    flags=re.S,
                )
                data = settings_txt.encode("utf-8")
            zout.writestr(info, data)
        if not replaced:
            zout.writestr("content/PartUsePriorities.xml", xml_bytes)
    tmp_zip.replace(pspx_path)


# 独立专业库原生内置 CPP 直管规格表（确保重建后不丢失直管，且统一变长 Length=0, UseFixedLength=0）
_STANDALONE_CPP_PIPES = {
    "frp": {
        "end_type": "BV",
        "pressure": "PN10",
        "material": "纤维缠绕玻璃钢 FRP",
        "standard": "HG/T 21633",
        "family_desc": "玻璃钢直管 (HG/T 21633)",
        "short": "玻璃钢直管",
        "rows": (
            ("FRP_PIPE_25", 25.0, 25.0, 4.0), ("FRP_PIPE_32", 32.0, 32.0, 4.0),
            ("FRP_PIPE_40", 40.0, 40.0, 4.0), ("FRP_PIPE_50", 50.0, 50.0, 4.2),
            ("FRP_PIPE_65", 65.0, 65.0, 4.6), ("FRP_PIPE_80", 80.0, 80.0, 5.0),
            ("FRP_PIPE_100", 100.0, 100.0, 5.5), ("FRP_PIPE_125", 125.0, 125.0, 6.1),
            ("FRP_PIPE_150", 150.0, 150.0, 6.8), ("FRP_PIPE_200", 200.0, 200.0, 8.0),
            ("FRP_PIPE_250", 250.0, 250.0, 9.2), ("FRP_PIPE_300", 300.0, 300.0, 10.5),
            ("FRP_PIPE_350", 350.0, 350.0, 11.8), ("FRP_PIPE_400", 400.0, 400.0, 13.0),
            ("FRP_PIPE_450", 450.0, 450.0, 14.2), ("FRP_PIPE_500", 500.0, 500.0, 15.5),
            ("FRP_PIPE_600", 600.0, 600.0, 18.0), ("FRP_PIPE_700", 700.0, 700.0, 20.5),
            ("FRP_PIPE_800", 800.0, 800.0, 23.0), ("FRP_PIPE_900", 900.0, 900.0, 25.5),
            ("FRP_PIPE_1000", 1000.0, 1000.0, 28.0), ("FRP_PIPE_1200", 1200.0, 1200.0, 33.0),
            ("FRP_PIPE_1400", 1400.0, 1400.0, 38.0), ("FRP_PIPE_1600", 1600.0, 1600.0, 43.0),
            ("FRP_PIPE_1800", 1800.0, 1800.0, 48.0), ("FRP_PIPE_2000", 2000.0, 2000.0, 53.0),
            ("FRP_PIPE_2200", 2200.0, 2200.0, 58.0), ("FRP_PIPE_2400", 2400.0, 2400.0, 63.0),
            ("FRP_PIPE_2600", 2600.0, 2600.0, 68.0), ("FRP_PIPE_2800", 2800.0, 2800.0, 73.0),
            ("FRP_PIPE_3000", 3000.0, 3000.0, 78.0), ("FRP_PIPE_3200", 3200.0, 3200.0, 83.0),
            ("FRP_PIPE_3400", 3400.0, 3400.0, 88.0), ("FRP_PIPE_3600", 3600.0, 3600.0, 93.0),
            ("FRP_PIPE_3800", 3800.0, 3800.0, 98.0), ("FRP_PIPE_4000", 4000.0, 4000.0, 103.0),
        ),
    },
    "perk": {
        "end_type": "BV",
        "pressure": "PN16",
        "material": "钢丝网骨架PE复合管",
        "standard": "CJ/T 189",
        "family_desc": "PE管骨架复合直管",
        "short": "PE复合直管",
        "rows": (
            ("PE_RK_PIPE_50", 50.0, 50.0, 5.0), ("PE_RK_PIPE_65", 65.0, 65.0, 5.0),
            ("PE_RK_PIPE_80", 80.0, 80.0, 5.4), ("PE_RK_PIPE_96", 96.0, 96.0, 6.5),
            ("PE_RK_PIPE_100", 100.0, 100.0, 6.8), ("PE_RK_PIPE_112", 112.0, 112.0, 7.6),
            ("PE_RK_PIPE_125", 125.0, 125.0, 8.5), ("PE_RK_PIPE_128", 128.0, 128.0, 8.7),
            ("PE_RK_PIPE_150", 150.0, 150.0, 10.2), ("PE_RK_PIPE_152", 152.0, 152.0, 10.3),
            ("PE_RK_PIPE_175", 175.0, 175.0, 11.9), ("PE_RK_PIPE_200", 200.0, 200.0, 13.6),
            ("PE_RK_PIPE_204", 204.0, 204.0, 13.9), ("PE_RK_PIPE_250", 250.0, 250.0, 17.0),
            ("PE_RK_PIPE_253", 253.0, 253.0, 17.2), ("PE_RK_PIPE_300", 300.0, 300.0, 20.4),
            ("PE_RK_PIPE_350", 350.0, 350.0, 23.8), ("PE_RK_PIPE_400", 400.0, 400.0, 27.2),
            ("PE_RK_PIPE_450", 450.0, 450.0, 30.6), ("PE_RK_PIPE_500", 500.0, 500.0, 34.0),
            ("PE_RK_PIPE_600", 600.0, 600.0, 40.8),
        ),
    },
    "pesf": {
        "end_type": "PL",
        "pressure": "PN16",
        "material": "PE100 聚乙烯",
        "standard": "GB/T 13663.2",
        "family_desc": "PE承插热熔直管",
        "short": "PE直管",
        "rows": (
            ("PE_SF_PIPE_20", 20.0, 20.0, 2.0), ("PE_SF_PIPE_25", 25.0, 25.0, 2.3),
            ("PE_SF_PIPE_32", 32.0, 32.0, 2.9), ("PE_SF_PIPE_40", 40.0, 40.0, 3.6),
            ("PE_SF_PIPE_50", 50.0, 50.0, 4.5), ("PE_SF_PIPE_63", 63.0, 63.0, 5.7),
            ("PE_SF_PIPE_75", 75.0, 75.0, 6.8), ("PE_SF_PIPE_90", 90.0, 90.0, 8.2),
            ("PE_SF_PIPE_110", 110.0, 110.0, 10.0),
        ),
    },
    "shxi": {
        "end_type": "PL",
        "pressure": "PN40",
        "material": "316L 不锈钢",
        "standard": "ASTM A269 / GB/T 14976",
        "family_desc": "SHXI-LOK 仪表不锈钢导管",
        "short": "仪表导管",
        "rows": (
            ("SHXI_TUBE_3", 3.0, 3.0, 0.8), ("SHXI_TUBE_3.18", 3.18, 3.18, 0.8),
            ("SHXI_TUBE_4", 4.0, 4.0, 0.8), ("SHXI_TUBE_6", 6.0, 6.0, 0.8),
            ("SHXI_TUBE_6.35", 6.35, 6.35, 0.8), ("SHXI_TUBE_8", 8.0, 8.0, 1.0),
            ("SHXI_TUBE_9.52", 9.52, 9.52, 1.0), ("SHXI_TUBE_10", 10.0, 10.0, 1.0),
            ("SHXI_TUBE_12", 12.0, 12.0, 1.5), ("SHXI_TUBE_12.7", 12.7, 12.7, 1.5),
            ("SHXI_TUBE_13.72", 13.72, 13.72, 1.5), ("SHXI_TUBE_14", 14.0, 14.0, 1.5),
            ("SHXI_TUBE_15", 15.0, 15.0, 1.5), ("SHXI_TUBE_15.88", 15.88, 15.88, 1.5),
            ("SHXI_TUBE_16", 16.0, 16.0, 1.5), ("SHXI_TUBE_17.15", 17.15, 17.15, 1.5),
            ("SHXI_TUBE_18", 18.0, 18.0, 1.5), ("SHXI_TUBE_19.05", 19.05, 19.05, 2.0),
            ("SHXI_TUBE_20", 20.0, 20.0, 2.0), ("SHXI_TUBE_21.34", 21.34, 21.34, 2.0),
            ("SHXI_TUBE_22", 22.0, 22.0, 2.0), ("SHXI_TUBE_25", 25.0, 25.0, 2.0),
            ("SHXI_TUBE_25.4", 25.4, 25.4, 2.0),
        ),
    },
}


def _make_standalone_cpp_pipe_job(key: str) -> dict | None:
    """构造独立专业库的原生内置 CPP 直管族（变长 Length=0, UseFixedLength=0）。"""
    cfg = _STANDALONE_CPP_PIPES.get(key)
    if not cfg:
        return None
    sizes = []
    for item_code, nd, od, wt in cfg["rows"]:
        od_txt = f"{od:g}"
        wt_txt = f"{wt:g}"
        sizes.append({
            "preset": item_code,
            "call": {"D": od, "L": -1.0, "OF": -1.0},
            "param_def": f"D={od_txt},L=-1,OF=-1",
            "nominals": [nd, nd],
            "ods": [od, od],
            "ends": [cfg["end_type"], cfg["end_type"]],
            "short": cfg["short"],
            "long": f"{cfg['short']} OD{od_txt}x{wt_txt} {cfg['pressure']}",
            "iso": "TYPE=PIPE",
            "weight": None,
            "weight_unit": "",
            "standard": cfg["standard"],
            "design_std": cfg["standard"],
            "design_pressure_factor": None,
            "material": cfg["material"],
            "material_code": "",
            "manufacturer": "",
            "gasket_std": "",
            "flange_thickness": None,
            "flange_std": "",
            "wall_thickness": wt,
            "pressure": cfg["pressure"],
            "facing": "",
            "schedule": "",
            "item_code": item_code,
            "subtype": None,
            "engagement_length": 0.0,
            "component_designation": None,
            "pipe_length": 0.0,
            "use_fixed_length": 0,
        })
    return {
        "stem": "CPP",
        "path": "",
        "csv_path": "",
        "group": "Pipe",
        "domain": "piping",
        "pnp_class": "Pipe",
        "image": "Pipe",
        "chain": ["PipeRunComponent", "Pipe"],
        "category": "Pipe",
        "first_port_endtypes": cfg["end_type"],
        "ports": 2,
        "params": [],
        "tooltip": cfg["family_desc"],
        "tooltip_short": cfg["short"],
        "tooltip_long": cfg["family_desc"],
        "sizes": sizes,
        "warnings": [],
    }


# 通用项目库原生内置 CPP 无缝钢管规格表（ND, OD, WallThickness, Weight）
_CUSTOM_CPP_PIPES = (
    (15.0, 21.3, 2.5, 6.95),
    (20.0, 26.9, 2.8, 9.99),
    (25.0, 33.7, 3.2, 14.44),
    (32.0, 42.4, 3.5, 20.15),
    (40.0, 48.3, 3.5, 23.21),
    (50.0, 60.3, 4.0, 33.32),
    (65.0, 76.1, 4.0, 42.67),
    (80.0, 88.9, 4.5, 56.18),
    (100.0, 114.3, 6.0, 96.15),
    (125.0, 139.7, 6.0, 118.7),
    (150.0, 168.3, 7.0, 167.01),
    (200.0, 219.1, 8.0, 249.88),
    (250.0, 273.0, 9.0, 351.49),
    (300.0, 323.9, 10.0, 464.51),
    (350.0, 355.6, 10.0, 511.42),
    (400.0, 406.4, 10.0, 586.58),
    (450.0, 457.0, 10.0, 661.45),
    (500.0, 508.0, 10.0, 736.91),
    (600.0, 610.0, 12.0, 1061.96),
)


def _make_custom_cpp_pipe_job() -> dict:
    """构造通用项目库原生内置 CPP 无缝钢管族（GB/T 8163-2018，变长 Length=0, UseFixedLength=0），确保重建后直管与 AutoFlange 不丢失。"""
    pfld = "无缝钢管 (GB/T 8163)"
    sizes = []
    for nd, od, wt, weight in _CUSTOM_CPP_PIPES:
        dn_txt = f"{nd:g}"
        od_txt = f"{od:g}"
        wt_txt = f"{wt:g}"
        preset = f"PIPE_GBT8163_DN{dn_txt}"
        sizes.append({
            "preset": preset,
            "call": {"D": od, "L": -1.0, "OF": -1.0},
            "param_def": f"D={od_txt},L=-1,OF=-1",
            "nominals": [nd, nd],
            "ods": [od, od],
            "ends": ["BV", "BV"],
            "short": "无缝钢管",
            "long": f"无缝钢管 DN{dn_txt} {od_txt}x{wt_txt} 20# GB/T 8163",
            "iso": "TYPE=PIPE",
            "weight": weight,
            "weight_unit": "kg",
            "standard": "GB/T 8163-2018",
            "design_std": "GB/T 8163-2018",
            "design_pressure_factor": None,
            "material": "20# 优质碳素结构钢",
            "material_code": "20#",
            "manufacturer": "通用标准件",
            "gasket_std": "",
            "flange_thickness": None,
            "flange_std": "",
            "wall_thickness": wt,
            "pressure": "SCH40",
            "facing": "",
            "schedule": "",
            "item_code": preset,
            "subtype": None,
            "engagement_length": 0.0,
            "component_designation": None,
            "pipe_length": 0.0,
            "use_fixed_length": 0,
        })
    return {
        "stem": "CPP",
        "path": "",
        "csv_path": "",
        "group": "Pipe",
        "domain": "piping",
        "pnp_class": "Pipe",
        "image": "Pipe",
        "chain": ["PipeRunComponent", "Pipe"],
        "category": "Pipe",
        "first_port_endtypes": "BV",
        "ports": 2,
        "params": [],
        "tooltip": pfld,
        "tooltip_short": "无缝钢管",
        "tooltip_long": pfld,
        "sizes": sizes,
        "warnings": [],
    }


# 上海佑利 CPVC / UPVC 原生内置 CPP 直管规格表（ND, OD, WallThickness, Weight_CPVC, Weight_UPVC）
_YOULI_CPP_PIPES = (
    (15.0, 20.0, 2.0, 0.701, 0.633),
    (20.0, 25.0, 2.2, 0.977, 0.882),
    (25.0, 32.0, 2.4, 1.384, 1.25),
    (32.0, 40.0, 3.0, 2.162, 1.953),
    (40.0, 50.0, 3.7, 3.336, 3.013),
    (50.0, 63.0, 4.7, 5.336, 4.82),
    (65.0, 75.0, 5.6, 7.569, 6.836),
    (80.0, 90.0, 6.7, 10.869, 9.817),
    (100.0, 110.0, 8.1, 16.075, 14.519),
    (125.0, 140.0, 10.3, 26.018, 23.5),
    (150.0, 160.0, 11.8, 34.059, 30.763),
    (200.0, 225.0, 16.6, 67.378, 60.858),
    (250.0, 280.0, 20.6, 104.078, 94.006),
    (300.0, 315.0, 23.2, 131.855, 119.095),
)


def _make_youli_cpp_pipe_job(variant: str) -> dict:
    """构造上海佑利原生内置 CPP 直管族（变长 Length=0, UseFixedLength=0），确保重建后直管不丢失。"""
    is_cpvc = variant.upper() == "CPVC"
    mat_code = "CPVC" if is_cpvc else "UPVC"
    mat_name = "CPVC 工业级氯化聚氯乙烯" if is_cpvc else "UPVC 工业级硬聚氯乙烯"
    std = "GB/T 18998" if is_cpvc else "GB/T 4219"
    pfld = f"上海佑利 工业直管(PN1.6) ({mat_code}, {std})"
    sizes = []
    for nd, od, wt, w_cpvc, w_upvc in _YOULI_CPP_PIPES:
        dn_txt = f"{nd:g}"
        od_txt = f"{od:g}"
        preset = f"YL_PIPE_DN{dn_txt}_{mat_code}"
        sizes.append({
            "preset": preset,
            "call": {"D": od, "L": -1.0, "OF": -1.0},
            "param_def": f"D={od_txt},L=-1,OF=-1",
            "nominals": [nd, nd],
            "ods": [od, od],
            "ends": ["PL", "PL"],
            "short": "佑利工业直管(PN1.6)",
            "long": f"上海佑利 工业直管(PN1.6) DN{dn_txt} PN16 {mat_code}",
            "iso": "TYPE=PIPE",
            "weight": w_cpvc if is_cpvc else w_upvc,
            "weight_unit": "kg",
            "standard": std,
            "design_std": "上海佑利2024样册",
            "design_pressure_factor": None,
            "material": mat_name,
            "material_code": mat_code,
            "manufacturer": "上海佑利积水管业有限公司",
            "gasket_std": "",
            "flange_thickness": None,
            "flange_std": "",
            "wall_thickness": wt,
            "pressure": "PN16",
            "facing": "",
            "schedule": "",
            "item_code": preset,
            "subtype": None,
            "engagement_length": 0.0,
            "component_designation": None,
            "pipe_length": 0.0,
            "use_fixed_length": 0,
        })
    return {
        "stem": "CPP",
        "path": "",
        "csv_path": "",
        "group": "Pipe",
        "domain": "piping",
        "pnp_class": "Pipe",
        "image": "Pipe",
        "chain": ["PipeRunComponent", "Pipe"],
        "category": "Pipe",
        "first_port_endtypes": "PL",
        "ports": 2,
        "params": [],
        "tooltip": pfld,
        "tooltip_short": "佑利工业直管(PN1.6)",
        "tooltip_long": pfld,
        "sizes": sizes,
        "warnings": [],
    }


def build_plan(groups: dict, only: set | None = None) -> dict:
    """Compute expected target counts for all managed libraries."""
    plan = {}

    def want(key: str) -> bool:
        return not only or key in only

    if want("custom"):
        cpp_n = len(_CUSTOM_CPP_PIPES)
        pipes_rows = sum(len(j["sizes"]) for j in groups["custom_pipes"]) + cpp_n
        valves_rows = sum(len(j["sizes"]) for j in groups["custom_valves"])
        pipes_tmpls = len(groups["custom_pipes"]) + 1
        plan[f"{PIPES_CATALOG_NAME}.pcat"] = {
            "group": "custom",
            "templates": pipes_tmpls,
            "families": pipes_tmpls,
            "rows": pipes_rows,
        }
        plan[f"{VALVES_CATALOG_NAME}.pcat"] = {
            "group": "custom",
            "templates": len(groups["custom_valves"]),
            "families": len(groups["custom_valves"]),
            "rows": valves_rows,
        }
        plan[f"{CUSTOM_SPEC_NAME}.pspc"] = {
            "group": "custom",
            "templates": pipes_tmpls + len(groups["custom_valves"]),
            "families": pipes_tmpls + len(groups["custom_valves"]),
            "rows": pipes_rows + valves_rows,
        }

    for cfg in STANDALONE_LIBS:
        if not want(cfg["key"]):
            continue
        jobs = groups[cfg["key"]]
        rows = sum(len(j["sizes"]) for j in jobs)
        fams = len(jobs)
        tmpls = len(jobs)
        if cfg["key"] == "cabletray":
            straight = next((j for j in jobs if j["stem"] == "CT_STRAIGHT"), None)
            if straight is not None:
                rows += len(straight["sizes"])
                fams += 1
        elif cfg["key"] in _STANDALONE_CPP_PIPES:
            rows += len(_STANDALONE_CPP_PIPES[cfg["key"]]["rows"])
            fams += 1
            tmpls += 1
        plan[f"{cfg['catalog']}.pcat"] = {
            "group": cfg["key"],
            "templates": tmpls,
            "families": fams,
            "rows": rows,
        }
        plan[f"{cfg['spec']}.pspc"] = {
            "group": cfg["key"],
            "templates": tmpls,
            "families": fams,
            "rows": rows,
        }

    if want("youli"):
        cat_rows = 0
        cat_fams = 0
        spec_rows = 0
        for job in groups["youli"]:
            v = derive_youli_variants(job)
            n = len(v["cpvc_job"]["sizes"])
            spec_rows += n
            if v["shared"]:
                cat_rows += n
                cat_fams += 1
            else:
                cat_rows += n * 2
                cat_fams += 2
        # 包含原生 CPP 直管（CPVC/UPVC 各 14 条，共享元件库合计 28 条）
        cpp_n = len(_YOULI_CPP_PIPES)
        cat_rows += cpp_n * 2
        cat_fams += 2
        spec_rows += cpp_n
        plan["P3dPyPadYLPVC.pcat"] = {
            "group": "youli",
            "templates": len(groups["youli"]) + 1,
            "families": cat_fams,
            "rows": cat_rows,
        }
        plan["P3dPyPadYLCPVC.pspc"] = {
            "group": "youli",
            "templates": len(groups["youli"]) + 1,
            "families": len(groups["youli"]) + 1,
            "rows": spec_rows,
        }
        plan["P3dPyPadYLUPVC.pspc"] = {
            "group": "youli",
            "templates": len(groups["youli"]) + 1,
            "families": len(groups["youli"]) + 1,
            "rows": spec_rows,
        }

    return plan


def rebuild_libraries(
    repo_root: Path,
    plant_root: Path,
    libs_dir: Path | None = None,
    scripts_root: Path | None = None,
    apply_changes: bool = False,
    only: set | None = None,
    report_path: Path | None = None,
) -> dict:
    """Plan or execute full rebuild of project libraries into pyscripts/_libs."""
    repo_root = Path(repo_root).resolve()
    libs_dir = Path(libs_dir).resolve() if libs_dir else (repo_root / "pyscripts" / "_libs")
    scripts_root = Path(scripts_root).resolve() if scripts_root else (repo_root / "pyscripts" / "custom_scripts")
    tmp_root = repo_root / ".tmp" / "gemini_libs"
    report_path = Path(report_path).resolve() if report_path else (tmp_root / "rebuild_report.json")

    groups = collect_script_groups(scripts_root)
    plan = build_plan(groups, only=only)
    before_stats = _snapshot_existing_stats(libs_dir)

    report = {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "mode": "apply" if apply_changes else "dry_run",
        "repo_root": str(repo_root),
        "libs_dir": str(libs_dir),
        "scripts_root": str(scripts_root),
        "plant_root": str(plant_root),
        "backup_dir": None,
        "stale_manifests_removed": [],
        "missing_thumbnail_sources": [],
        "libraries": {},
        "status": "planned",
    }

    if not apply_changes:
        for fname, exp in plan.items():
            prev = before_stats.get(fname)
            report["libraries"][fname] = {
                "group": exp["group"],
                "before": prev,
                "planned": exp,
                "delta_rows": (exp["rows"] - prev["rows"]) if prev and prev["rows"] >= 0 else exp["rows"],
            }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report

    donors = _resolve_donors(Path(plant_root))
    schema_sql = _load_schema_sql(donors["schema_donor"])

    # Backup existing _libs before any mutation
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = tmp_root / f"backup_{ts}"
    if libs_dir.is_dir():
        backup_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(libs_dir, backup_dir)
        report["backup_dir"] = str(backup_dir)

    script_path_by_stem = {}
    for job_list in groups.values():
        for j in job_list:
            script_path_by_stem[j["stem"]] = j["path"]

    def want(key: str) -> bool:
        return not only or key in only

    staged_files = []
    staged_thumb_dirs = []
    missing_thumbs = []

    with tempfile.TemporaryDirectory(prefix="p3d_rebuild_") as stage_str:
        stage = Path(stage_str)

        # 1. Custom: Pipes + Valves catalogs & P3dPyPadCustom spec
        if want("custom"):
            pipe_entries_cat = []
            valve_entries_cat = []
            custom_entries_spec = []

            for raw_job in groups["custom_pipes"]:
                job = normalize_job_sizes(raw_job)
                cat_fam = stable_uuid(f"catalog:{PIPES_CATALOG_NAME}:{job['stem']}")
                spec_fam = stable_uuid(f"spec:{CUSTOM_SPEC_NAME}:{job['stem']}")
                pipe_entries_cat.append({
                    "job": job,
                    "family_uuid": cat_fam,
                    "id_namespace": f"cat:{PIPES_CATALOG_NAME}",
                })
                custom_entries_spec.append({
                    "job": job,
                    "family_uuid": spec_fam,
                    "catalog_family_uuid": cat_fam,
                    "catalog_id": PIPES_CATALOG_NAME,
                    "id_namespace": f"spec:{CUSTOM_SPEC_NAME}",
                })

            for raw_job in groups["custom_valves"]:
                job = normalize_job_sizes(raw_job)
                cat_fam = stable_uuid(f"catalog:{VALVES_CATALOG_NAME}:{job['stem']}")
                spec_fam = stable_uuid(f"spec:{CUSTOM_SPEC_NAME}:{job['stem']}")
                valve_entries_cat.append({
                    "job": job,
                    "family_uuid": cat_fam,
                    "id_namespace": f"cat:{VALVES_CATALOG_NAME}",
                })
                custom_entries_spec.append({
                    "job": job,
                    "family_uuid": spec_fam,
                    "catalog_family_uuid": cat_fam,
                    "catalog_id": VALVES_CATALOG_NAME,
                    "id_namespace": f"spec:{CUSTOM_SPEC_NAME}",
                })

            # 注入通用项目库原生内置 CPP 无缝钢管（GB/T 8163-2018，19 条规格），确保重建后直管与 AutoFlange 不丢失
            custom_cpp_job = _make_custom_cpp_pipe_job()
            cpp_cat_fam = stable_uuid(f"catalog:{PIPES_CATALOG_NAME}:CPP")
            cpp_spec_fam = stable_uuid(f"spec:{CUSTOM_SPEC_NAME}:CPP")
            pipe_entries_cat.append({
                "job": custom_cpp_job,
                "family_uuid": cpp_cat_fam,
                "id_namespace": f"cat:{PIPES_CATALOG_NAME}:CPP",
            })
            custom_entries_spec.append({
                "job": custom_cpp_job,
                "family_uuid": cpp_spec_fam,
                "catalog_family_uuid": cpp_cat_fam,
                "catalog_id": PIPES_CATALOG_NAME,
                "id_namespace": f"spec:{CUSTOM_SPEC_NAME}:CPP",
            })

            pipes_pcat = stage / f"{PIPES_CATALOG_NAME}.pcat"
            valves_pcat = stage / f"{VALVES_CATALOG_NAME}.pcat"
            custom_pspc = stage / f"{CUSTOM_SPEC_NAME}.pspc"
            custom_pspx = stage / f"{CUSTOM_SPEC_NAME}.pspx"

            pipes_stat = _write_entries_to_db(
                pipes_pcat, donors["catalog_donor"], schema_sql,
                PIPES_CATALOG_NAME, "通用管道管件与法兰元件库", False, pipe_entries_cat,
            )
            pipes_stat["thumbnails"] = _generate_catalog_thumbnails(pipes_pcat, stage, script_path_by_stem, missing_thumbs)

            valves_stat = _write_entries_to_db(
                valves_pcat, donors["catalog_donor"], schema_sql,
                VALVES_CATALOG_NAME, "通用阀门与执行机构元件库", False, valve_entries_cat,
            )
            valves_stat["thumbnails"] = _generate_catalog_thumbnails(valves_pcat, stage, script_path_by_stem, missing_thumbs)

            custom_stat = _write_entries_to_db(
                custom_pspc, donors["spec_donor"], schema_sql,
                CUSTOM_SPEC_NAME, "通用自定义扩展等级库", True, custom_entries_spec,
            )
            _write_opc_pspx(custom_pspx, donors["pspx_donor"], custom_pspc.name)
            custom_stat["thumbnails"] = 0

            staged_files.extend([pipes_pcat, valves_pcat, custom_pspc, custom_pspx])
            staged_thumb_dirs.extend([stage / PIPES_CATALOG_NAME, stage / VALVES_CATALOG_NAME])
            for fname, st in (
                (pipes_pcat.name, pipes_stat),
                (valves_pcat.name, valves_stat),
                (custom_pspc.name, custom_stat),
            ):
                prev = before_stats.get(fname)
                report["libraries"][fname] = {
                    "group": "custom",
                    "before": prev,
                    "after": st,
                    "delta_rows": (st["rows"] - prev["rows"]) if prev and prev["rows"] >= 0 else st["rows"],
                }

        # 2. Standalone libraries: SHXI, CableTray, PESF, PERK, FRP
        for cfg in STANDALONE_LIBS:
            if not want(cfg["key"]):
                continue
            cat_name = cfg["catalog"]
            spec_name = cfg["spec"]
            cat_entries = []
            spec_entries = []
            for raw_job in groups[cfg["key"]]:
                job = normalize_job_sizes(raw_job, allow_zero_dn=cfg["allow_zero_dn"])
                cat_fam = stable_uuid(f"catalog:{cat_name}:{job['stem']}")
                spec_fam = stable_uuid(f"spec:{spec_name}:{job['stem']}")
                cat_entries.append({
                    "job": job,
                    "family_uuid": cat_fam,
                    "id_namespace": f"cat:{cat_name}",
                })
                spec_entries.append({
                    "job": job,
                    "family_uuid": spec_fam,
                    "catalog_family_uuid": cat_fam,
                    "catalog_id": cat_name,
                    "id_namespace": f"spec:{spec_name}",
                })
                # 桥架库补回 Pipe 类别直管行（BV 端型、非 Custom），保证 PLANTPIPEADD 可绘制且不匹配法兰
                if cfg["key"] == "cabletray" and job["stem"] == "CT_STRAIGHT":
                    pipe_job = _make_cabletray_pipe_job(job)
                    p_cat_fam = stable_uuid(f"catalog:{cat_name}:PIPE:{job['stem']}")
                    p_spec_fam = stable_uuid(f"spec:{spec_name}:PIPE:{job['stem']}")
                    cat_entries.append({
                        "job": pipe_job,
                        "family_uuid": p_cat_fam,
                        "id_namespace": f"cat:{cat_name}:PIPE",
                    })
                    spec_entries.append({
                        "job": pipe_job,
                        "family_uuid": p_spec_fam,
                        "catalog_family_uuid": p_cat_fam,
                        "catalog_id": cat_name,
                        "id_namespace": f"spec:{spec_name}:PIPE",
                    })

            # 注入独立专业库原生内置 CPP 直管（变长 Length=0, UseFixedLength=0），确保重建后直管不丢失
            cpp_job = _make_standalone_cpp_pipe_job(cfg["key"])
            if cpp_job is not None:
                cpp_cat_fam = stable_uuid(f"catalog:{cat_name}:CPP")
                cpp_spec_fam = stable_uuid(f"spec:{spec_name}:CPP")
                cat_entries.append({
                    "job": cpp_job,
                    "family_uuid": cpp_cat_fam,
                    "id_namespace": f"cat:{cat_name}:CPP",
                })
                spec_entries.append({
                    "job": cpp_job,
                    "family_uuid": cpp_spec_fam,
                    "catalog_family_uuid": cpp_cat_fam,
                    "catalog_id": cat_name,
                    "id_namespace": f"spec:{spec_name}:CPP",
                })

            pcat_path = stage / f"{cat_name}.pcat"
            pspc_path = stage / f"{spec_name}.pspc"
            pspx_path = stage / f"{spec_name}.pspx"

            cat_stat = _write_entries_to_db(
                pcat_path, donors["catalog_donor"], schema_sql,
                cat_name, cfg["description_cat"], False, cat_entries,
            )
            cat_stat["thumbnails"] = _generate_catalog_thumbnails(pcat_path, stage, script_path_by_stem, missing_thumbs)

            spec_stat = _write_entries_to_db(
                pspc_path, donors["spec_donor"], schema_sql,
                spec_name, cfg["description_spec"], True, spec_entries,
            )
            _write_opc_pspx(pspx_path, donors["pspx_donor"], pspc_path.name)
            if cfg["key"] == "cabletray":
                _write_cabletray_pspx_priorities(pspx_path, pspc_path)
            spec_stat["thumbnails"] = 0

            staged_files.extend([pcat_path, pspc_path, pspx_path])
            staged_thumb_dirs.append(stage / cat_name)
            for fname, st in ((pcat_path.name, cat_stat), (pspc_path.name, spec_stat)):
                prev = before_stats.get(fname)
                report["libraries"][fname] = {
                    "group": cfg["key"],
                    "before": prev,
                    "after": st,
                    "delta_rows": (st["rows"] - prev["rows"]) if prev and prev["rows"] >= 0 else st["rows"],
                }

        # 3. YOULI: shared catalog P3dPyPadYLPVC.pcat + P3dPyPadYLCPVC / P3dPyPadYLUPVC specs
        if want("youli"):
            youli_cat_name = "P3dPyPadYLPVC"
            cpvc_spec_name = "P3dPyPadYLCPVC"
            upvc_spec_name = "P3dPyPadYLUPVC"
            cat_entries = []
            cpvc_entries = []
            upvc_entries = []

            for raw_job in groups["youli"]:
                v = derive_youli_variants(raw_job)
                stem = raw_job["stem"]
                if v["shared"]:
                    sjob = v["cpvc_job"]
                    cat_fam = stable_uuid(f"catalog:{youli_cat_name}:SHARED:{stem}")
                    cat_entries.append({
                        "job": sjob,
                        "family_uuid": cat_fam,
                        "id_namespace": f"cat:{youli_cat_name}:SHARED",
                    })
                    cpvc_entries.append({
                        "job": sjob,
                        "family_uuid": stable_uuid(f"spec:{cpvc_spec_name}:SHARED:{stem}"),
                        "catalog_family_uuid": cat_fam,
                        "catalog_id": youli_cat_name,
                        "id_namespace": f"spec:{cpvc_spec_name}:SHARED",
                    })
                    upvc_entries.append({
                        "job": sjob,
                        "family_uuid": stable_uuid(f"spec:{upvc_spec_name}:SHARED:{stem}"),
                        "catalog_family_uuid": cat_fam,
                        "catalog_id": youli_cat_name,
                        "id_namespace": f"spec:{upvc_spec_name}:SHARED",
                    })
                else:
                    cjob = v["cpvc_job"]
                    ujob = v["upvc_job"]
                    cat_fam_c = stable_uuid(f"catalog:{youli_cat_name}:CPVC:{stem}")
                    cat_fam_u = stable_uuid(f"catalog:{youli_cat_name}:UPVC:{stem}")
                    cat_entries.append({
                        "job": cjob,
                        "family_uuid": cat_fam_c,
                        "id_namespace": f"cat:{youli_cat_name}:CPVC",
                    })
                    cat_entries.append({
                        "job": ujob,
                        "family_uuid": cat_fam_u,
                        "id_namespace": f"cat:{youli_cat_name}:UPVC",
                    })
                    cpvc_entries.append({
                        "job": cjob,
                        "family_uuid": stable_uuid(f"spec:{cpvc_spec_name}:CPVC:{stem}"),
                        "catalog_family_uuid": cat_fam_c,
                        "catalog_id": youli_cat_name,
                        "id_namespace": f"spec:{cpvc_spec_name}:CPVC",
                    })
                    upvc_entries.append({
                        "job": ujob,
                        "family_uuid": stable_uuid(f"spec:{upvc_spec_name}:UPVC:{stem}"),
                        "catalog_family_uuid": cat_fam_u,
                        "catalog_id": youli_cat_name,
                        "id_namespace": f"spec:{upvc_spec_name}:UPVC",
                    })

            # 注入上海佑利原生内置 CPP 直管（CPVC/UPVC 各 14 条，确保重建后 PLANTPIPEADD 可用）
            c_pipe_job = _make_youli_cpp_pipe_job("CPVC")
            u_pipe_job = _make_youli_cpp_pipe_job("UPVC")
            cat_fam_cp = stable_uuid(f"catalog:{youli_cat_name}:CPVC:CPP")
            cat_fam_up = stable_uuid(f"catalog:{youli_cat_name}:UPVC:CPP")
            cat_entries.append({
                "job": c_pipe_job,
                "family_uuid": cat_fam_cp,
                "id_namespace": f"cat:{youli_cat_name}:CPVC:CPP",
            })
            cat_entries.append({
                "job": u_pipe_job,
                "family_uuid": cat_fam_up,
                "id_namespace": f"cat:{youli_cat_name}:UPVC:CPP",
            })
            cpvc_entries.append({
                "job": c_pipe_job,
                "family_uuid": stable_uuid(f"spec:{cpvc_spec_name}:CPVC:CPP"),
                "catalog_family_uuid": cat_fam_cp,
                "catalog_id": youli_cat_name,
                "id_namespace": f"spec:{cpvc_spec_name}:CPVC:CPP",
            })
            upvc_entries.append({
                "job": u_pipe_job,
                "family_uuid": stable_uuid(f"spec:{upvc_spec_name}:UPVC:CPP"),
                "catalog_family_uuid": cat_fam_up,
                "catalog_id": youli_cat_name,
                "id_namespace": f"spec:{upvc_spec_name}:UPVC:CPP",
            })

            youli_pcat = stage / f"{youli_cat_name}.pcat"
            cpvc_pspc = stage / f"{cpvc_spec_name}.pspc"
            cpvc_pspx = stage / f"{cpvc_spec_name}.pspx"
            upvc_pspc = stage / f"{upvc_spec_name}.pspc"
            upvc_pspx = stage / f"{upvc_spec_name}.pspx"

            youli_cat_stat = _write_entries_to_db(
                youli_pcat, donors["catalog_donor"], schema_sql,
                youli_cat_name, "上海佑利 GB 工业用 CPVC / UPVC 管道阀门管件共享元件库", False, cat_entries,
            )
            youli_cat_stat["thumbnails"] = _generate_catalog_thumbnails(youli_pcat, stage, script_path_by_stem, missing_thumbs)

            cpvc_stat = _write_entries_to_db(
                cpvc_pspc, donors["spec_donor"], schema_sql,
                cpvc_spec_name, "上海佑利 GB 工业用 CPVC 管道等级库 (GB/T 18998, PN16/PN10)", True, cpvc_entries,
            )
            _write_opc_pspx(cpvc_pspx, donors["pspx_donor"], cpvc_pspc.name)
            from plant3d_manifold.catalog.branchtable import update_pspx_branchtable
            update_pspx_branchtable(str(cpvc_pspc), str(cpvc_pspx))
            cpvc_stat["thumbnails"] = 0

            upvc_stat = _write_entries_to_db(
                upvc_pspc, donors["spec_donor"], schema_sql,
                upvc_spec_name, "上海佑利 GB 工业用 UPVC 管道等级库 (GB/T 4219, PN16/PN10)", True, upvc_entries,
            )
            _write_opc_pspx(upvc_pspx, donors["pspx_donor"], upvc_pspc.name)
            update_pspx_branchtable(str(upvc_pspc), str(upvc_pspx))
            upvc_stat["thumbnails"] = 0

            staged_files.extend([youli_pcat, cpvc_pspc, cpvc_pspx, upvc_pspc, upvc_pspx])
            staged_thumb_dirs.append(stage / youli_cat_name)
            for fname, st in (
                (youli_pcat.name, youli_cat_stat),
                (cpvc_pspc.name, cpvc_stat),
                (upvc_pspc.name, upvc_stat),
            ):
                prev = before_stats.get(fname)
                report["libraries"][fname] = {
                    "group": "youli",
                    "before": prev,
                    "after": st,
                    "delta_rows": (st["rows"] - prev["rows"]) if prev and prev["rows"] >= 0 else st["rows"],
                }

        # Install staged files & thumbnail directories into libs_dir
        libs_dir.mkdir(parents=True, exist_ok=True)
        for sf in staged_files:
            shutil.copy2(sf, libs_dir / sf.name)

        for tdir in staged_thumb_dirs:
            dst_tdir = libs_dir / tdir.name
            if dst_tdir.exists():
                shutil.rmtree(dst_tdir)
            shutil.copytree(tdir, dst_tdir)

        # Clean up stale unreferenced manifest files (already backed up to backup_dir)
        for mname in STALE_MANIFEST_FILES:
            mpath = libs_dir / mname
            if mpath.is_file():
                mpath.unlink()
                report["stale_manifests_removed"].append(mname)

    report["missing_thumbnail_sources"] = missing_thumbs
    report["status"] = "applied"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild P3dPyPad catalog/spec libraries in pyscripts/_libs.")
    parser.add_argument("--repo", type=Path, default=REPO_ROOT, help="Repository root directory")
    parser.add_argument("--plant", type=Path, default=Path("C:/AutoCAD Plant 3D 2026 Content"), help="Plant 3D content root")
    parser.add_argument("--libs", type=Path, default=None, help="Override pyscripts/_libs directory")
    parser.add_argument("--scripts", type=Path, default=None, help="Override pyscripts/custom_scripts directory")
    parser.add_argument("--report", type=Path, default=None, help="Output rebuild_report.json path")
    parser.add_argument(
        "--only",
        nargs="+",
        choices=["custom", "shxi", "cabletray", "pesf", "perk", "frp", "youli"],
        default=None,
        help="Rebuild only specified library groups",
    )
    parser.add_argument("--apply", action="store_true", help="Backup _libs and write rebuilt libraries (default: dry-run)")
    args = parser.parse_args(argv)

    try:
        report = rebuild_libraries(
            repo_root=args.repo,
            plant_root=args.plant,
            libs_dir=args.libs,
            scripts_root=args.scripts,
            apply_changes=args.apply,
            only=set(args.only) if args.only else None,
            report_path=args.report,
        )
    except Exception as exc:
        print(f"[ERROR] Rebuild failed: {exc}", file=sys.stderr)
        return 1

    print(f"=== rebuild_libraries ({report['mode']}) ===")
    if report["backup_dir"]:
        print(f"Backup: {report['backup_dir']}")
    for fname, info in sorted(report["libraries"].items()):
        target = info.get("after") or info.get("planned") or {}
        print(
            f"  {fname:42s} rows={target.get('rows', 0):4d}  "
            f"templates={target.get('templates', 0):3d}  "
            f"families={target.get('families', 0):3d}  "
            f"thumbs={target.get('thumbnails', 0):4d}  "
            f"delta_rows={info.get('delta_rows', 0):+d}"
        )
    if report["stale_manifests_removed"]:
        print("Removed stale manifests (backed up):", ", ".join(report["stale_manifests_removed"]))
    if report["missing_thumbnail_sources"]:
        print(f"Warnings: {len(report['missing_thumbnail_sources'])} missing source PNG(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
