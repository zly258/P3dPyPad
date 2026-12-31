#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全量重建并规范化 P3dPyPad 公开仓元件库与等级库（pyscripts/_libs）。

重构后的 9 组清晰库矩阵（拆分臃肿的 P3dPyPadCustom，合并残缺 PE 与分散支吊架，移除 8 个多口分配器）：
  1. P3dPyPadGB.pcat -> P3dPyPadGB_PN16.pspc/.pspx, P3dPyPadGB_PN40.pspc/.pspx
  2. P3dPyPadASME.pcat -> P3dPyPadASME_CL150.pspc/.pspx, P3dPyPadASME_CL300.pspc/.pspx, P3dPyPadForged_CL3000.pspc/.pspx
  3. P3dPyPadSpecialty.pcat -> P3dPyPadInstrument.pspc/.pspx, P3dPyPadSpecial.pspc/.pspx
     + P3dPyPadActuators.acat (独立执行机构元件库，ValveActuator 域)
  4. P3dPyPadPE.pcat -> P3dPyPadPE_SW.pspc/.pspx, P3dPyPadPE_EF.pspc/.pspx (合并原 PESF + PERK)
  5. P3dPyPadYLPVC.pcat -> P3dPyPadYLCPVC.pspc/.pspx, P3dPyPadYLUPVC.pspc/.pspx
  6. P3dPyPadFRP.pcat -> P3dPyPadFRP.pspc/.pspx
  7. P3dPyPadSHXI.pcat -> P3dPyPadSHXI_Metric.pspc/.pspx (mm), P3dPyPadSHXI_Inch.pspc/.pspx (in)
  8. P3dPyPadCableTray.pcat -> P3dPyPadCableTray.pspc/.pspx
  9. P3dPyPadSupports.pcat -> P3dPyPadSupports.pspc/.pspx (合并 05_supports + hgt_21629)
     + P3dPyPadZD2010.pcat -> P3dPyPadZD2010.pspc/.pspx (83 族电力支吊架，无 DN=0)

默认模式为 dry-run（仅输出计划，不修改文件）；传入 --apply 执行备份、全量重建与旧库清理。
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
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from plant3d_manifold.catalog import store
from plant3d_manifold.catalog.model import inspect_script, stable_uuid

THUMB_SIZES = (32, 64, 200, 640)

# 从所有管道元件库与等级库中移除的 8 个多口分配器（按决策 4）
EXCLUDED_PIPELINE_STEMS = frozenset({
    "SPEC_STEAM_HEADER",
    "SPEC_STEAM_HEADER_6BR",
    "SPEC_STEAM_HEADER_8BR",
    "SPEC_TRACING_MANIFOLD",
    "SPEC_TRACING_MANIFOLD_6BR",
    "SPEC_TRACING_MANIFOLD_8BR",
    "SPEC_TRACING_MANIFOLD_10BR",
    "SPEC_TRACING_MANIFOLD_12BR",
})

# 需清理的废弃旧库文件及旧缩略图目录（按决策 2，均先备份至 .tmp/gemini_libs/backup_*）
OBSOLETE_LIB_FILES = (
    "P3dPyPadCustom.pspc",
    "P3dPyPadCustom.pspx",
    "P3dPyPad Pipes and Fittings Catalog.pcat",
    "P3dPyPad Valves Catalog.pcat",
    "P3dPyPad Valves Catalog.pcat.bak",
    "P3dPyPadPESF.pcat",
    "P3dPyPadPESF.pspc",
    "P3dPyPadPESF.pspx",
    "P3dPyPadPERK.pcat",
    "P3dPyPadPERK.pspc",
    "P3dPyPadPERK.pspx",
    "P3dPyPadHGT21629.pcat",
    "P3dPyPadHGT21629.pspc",
    "P3dPyPadHGT21629.pspx",
    "P3dPyPadSHXI.pspc",
    "P3dPyPadSHXI.pspx",
)
OBSOLETE_THUMB_DIRS = (
    "P3dPyPad Pipes and Fittings Catalog",
    "P3dPyPad Valves Catalog",
    "P3dPyPadPESF",
    "P3dPyPadPERK",
    "P3dPyPadHGT21629",
)

STALE_MANIFEST_FILES = (
    "08_shxi_lok.manifest.json",
    "10_PE_socket_fusion.manifest.json",
    "11_PE_pipe_rack.manifest.json",
    "12_FRP_HGT21633.manifest.json",
)

# 兼容旧单元测试使用的最小表结构兜底
_EXTRA_FALLBACK_SQL = {
    "PipeRunComponent": 'CREATE TABLE "PipeRunComponent"("PnPID" integer, Primary key ("PnPID"))',
    "Flange": 'CREATE TABLE "Flange"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Coupling": 'CREATE TABLE "Coupling"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Strainer": 'CREATE TABLE "Strainer"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Gasket": 'CREATE TABLE "Gasket"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Olet": 'CREATE TABLE "Olet"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "BlindFlange": 'CREATE TABLE "BlindFlange"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "ValveActuator": (
        'CREATE TABLE "ValveActuator"("PnPID" integer, "OperatorType" VarChar(255), '
        '"ActuatorType" VarChar(255), "ActuatorHeight" double, "ActuatorWidth" double, '
        '"ControlValve" integer, Primary key ("PnPID"))'
    ),
}

_DN_PAIR_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)\s*[xX×]\s*(?:DN\s*)?(\d+(?:\.\d+)?)", re.IGNORECASE)
_DN_SINGLE_RE = re.compile(r"DN\s*(\d+(?:\.\d+)?)", re.IGNORECASE)

# 标准英制卡套导管外径(mm) -> 英制公称直径(in) 映射
_SHXI_INCH_MAP = {
    3.18: 0.125,
    6.35: 0.25,
    9.52: 0.375,
    12.7: 0.5,
    13.72: 0.25,   # 1/4" NPT/Pipe OD
    15.88: 0.625,
    17.15: 0.375,  # 3/8" Pipe OD
    19.05: 0.75,
    21.34: 0.5,    # 1/2" Pipe OD
    25.4: 1.0,
}

# 标准公制无缝钢管规格表 (ND, OD, WallThickness, Weight)
_STD_STEEL_CPP_PIPES = (
    (10.0, 17.2, 2.3, 4.9),
    (15.0, 21.3, 2.5, 6.95),
    (20.0, 26.9, 2.8, 9.99),
    (25.0, 33.7, 3.2, 14.44),
    (32.0, 42.4, 3.5, 20.15),
    (40.0, 48.3, 3.5, 23.21),
    (50.0, 60.3, 4.0, 33.32),
    (65.0, 76.1, 4.0, 42.67),
    (80.0, 88.9, 4.5, 56.18),
    (90.0, 101.6, 5.0, 71.0),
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
    (550.0, 559.0, 10.0, 812.0),
    (600.0, 610.0, 12.0, 1061.96),
    (650.0, 660.0, 12.0, 1150.0),
    (700.0, 711.0, 12.0, 1240.0),
    (750.0, 762.0, 12.0, 1330.0),
    (800.0, 813.0, 14.0, 1650.0),
    (900.0, 914.0, 14.0, 1860.0),
    (1000.0, 1016.0, 14.0, 2070.0),
    (1200.0, 1220.0, 16.0, 2840.0),
)

_FRP_CPP_ROWS = (
    ("FRP_PIPE_25", 25.0, 25.0, 5.0), ("FRP_PIPE_32", 32.0, 32.0, 5.0),
    ("FRP_PIPE_40", 40.0, 40.0, 5.0), ("FRP_PIPE_50", 50.0, 50.0, 5.0),
    ("FRP_PIPE_65", 65.0, 65.0, 5.0), ("FRP_PIPE_80", 80.0, 80.0, 5.0),
    ("FRP_PIPE_100", 100.0, 100.0, 5.5), ("FRP_PIPE_125", 125.0, 125.0, 6.0),
    ("FRP_PIPE_150", 150.0, 150.0, 6.5), ("FRP_PIPE_200", 200.0, 200.0, 7.5),
    ("FRP_PIPE_250", 250.0, 250.0, 8.5), ("FRP_PIPE_300", 300.0, 300.0, 10.0),
    ("FRP_PIPE_350", 350.0, 350.0, 11.0), ("FRP_PIPE_400", 400.0, 400.0, 12.0),
    ("FRP_PIPE_450", 450.0, 450.0, 13.0), ("FRP_PIPE_500", 500.0, 500.0, 14.5),
    ("FRP_PIPE_600", 600.0, 600.0, 17.0), ("FRP_PIPE_700", 700.0, 700.0, 19.5),
    ("FRP_PIPE_800", 800.0, 800.0, 22.0), ("FRP_PIPE_900", 900.0, 900.0, 24.5),
    ("FRP_PIPE_1000", 1000.0, 1000.0, 27.0), ("FRP_PIPE_1200", 1200.0, 1200.0, 32.0),
    ("FRP_PIPE_1400", 1400.0, 1400.0, 37.0), ("FRP_PIPE_1600", 1600.0, 1600.0, 42.0),
    ("FRP_PIPE_1800", 1800.0, 1800.0, 47.0), ("FRP_PIPE_2000", 2000.0, 2000.0, 52.0),
    ("FRP_PIPE_2200", 2200.0, 2200.0, 57.0), ("FRP_PIPE_2400", 2400.0, 2400.0, 62.0),
)

# PE 钢骨架/电熔仅保留标准公制 DN（剔除原 96/112/128/152/175/204/253 假 DN）
_PE_EF_CPP_ROWS = (
    ("PE_EF_PIPE_50", 50.0, 50.0, 5.0), ("PE_EF_PIPE_65", 65.0, 65.0, 5.0),
    ("PE_EF_PIPE_80", 80.0, 80.0, 5.4), ("PE_EF_PIPE_100", 100.0, 100.0, 6.8),
    ("PE_EF_PIPE_125", 125.0, 125.0, 8.5), ("PE_EF_PIPE_150", 150.0, 150.0, 10.2),
    ("PE_EF_PIPE_200", 200.0, 200.0, 13.6), ("PE_EF_PIPE_250", 250.0, 250.0, 17.0),
    ("PE_EF_PIPE_300", 300.0, 300.0, 20.4), ("PE_EF_PIPE_350", 350.0, 350.0, 23.8),
    ("PE_EF_PIPE_400", 400.0, 400.0, 27.2), ("PE_EF_PIPE_450", 450.0, 450.0, 30.6),
    ("PE_EF_PIPE_500", 500.0, 500.0, 34.0), ("PE_EF_PIPE_600", 600.0, 600.0, 40.8),
)

_PE_SW_CPP_ROWS = (
    ("PE_SW_PIPE_20", 20.0, 20.0, 2.0), ("PE_SW_PIPE_25", 25.0, 25.0, 2.3),
    ("PE_SW_PIPE_32", 32.0, 32.0, 2.9), ("PE_SW_PIPE_40", 40.0, 40.0, 3.6),
    ("PE_SW_PIPE_50", 50.0, 50.0, 4.5), ("PE_SW_PIPE_63", 63.0, 63.0, 5.7),
    ("PE_SW_PIPE_75", 75.0, 75.0, 6.8), ("PE_SW_PIPE_90", 90.0, 90.0, 8.2),
    ("PE_SW_PIPE_110", 110.0, 110.0, 10.0),
)

_SHXI_METRIC_CPP_ROWS = (
    ("SHXI_TUBE_3", 3.0, 3.0, 0.8), ("SHXI_TUBE_4", 4.0, 4.0, 0.8),
    ("SHXI_TUBE_6", 6.0, 6.0, 0.8), ("SHXI_TUBE_8", 8.0, 8.0, 1.0),
    ("SHXI_TUBE_10", 10.0, 10.0, 1.0), ("SHXI_TUBE_12", 12.0, 12.0, 1.5),
    ("SHXI_TUBE_14", 14.0, 14.0, 1.5), ("SHXI_TUBE_15", 15.0, 15.0, 1.5),
    ("SHXI_TUBE_16", 16.0, 16.0, 1.5), ("SHXI_TUBE_18", 18.0, 18.0, 1.5),
    ("SHXI_TUBE_20", 20.0, 20.0, 2.0), ("SHXI_TUBE_22", 22.0, 22.0, 2.0),
    ("SHXI_TUBE_25", 25.0, 25.0, 2.0),
)

_SHXI_INCH_CPP_ROWS = (
    ("SHXI_TUBE_1_8", 0.125, 3.18, 0.8),
    ("SHXI_TUBE_1_4", 0.25, 6.35, 0.8),
    ("SHXI_TUBE_3_8", 0.375, 9.52, 1.0),
    ("SHXI_TUBE_1_2", 0.5, 12.7, 1.5),
    ("SHXI_TUBE_5_8", 0.625, 15.88, 1.5),
    ("SHXI_TUBE_3_4", 0.75, 19.05, 2.0),
    ("SHXI_TUBE_1", 1.0, 25.4, 2.0),
)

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

# 通用/独立目录分组常量（供 collect_script_groups 与测试复用）
CUSTOM_SOURCE_FOLDERS = frozenset({
    "01_flanges",
    "02_pipe_fittings",
    "03_valves",
    "04_instruments",
    "05_supports",
    "07_specialty",
})


def _write_opc_pspx(dest: Path, pspx_donor: str, spec_file: str) -> None:
    """生成合法的 OPC/ZIP .pspx 文件并依据同目录 .pspc 自动构建真实支管表。"""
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

    pspc_path = dest.parent / spec_file
    if pspc_path.is_file():
        try:
            from plant3d_manifold.catalog.branchtable import update_pspx_branchtable
            update_pspx_branchtable(str(pspc_path), str(dest))
        except Exception as exc:
            print(f"[warn] branchtable generation failed for {dest.name}: {exc}")


def normalize_job_sizes(job: dict, allow_zero_dn: frozenset = frozenset()) -> dict:
    """规范化每个规格行的端口口径（NominalDiameter/MatchingPipeOd）与属性。"""
    job = copy.deepcopy(job)
    stem = job.get("stem", "")
    exempt = stem in allow_zero_dn

    for size in job.get("sizes") or []:
        preset = str(size.get("preset") or "")
        call = size.get("call") or {}
        nominals = list(size.get("nominals") or [0.0])
        ods = list(size.get("ods") or [0.0])

        # SCH* 从 PressureClass 迁入 Schedule
        pc = str(size.get("pressure") or "").strip()
        if pc and (pc.upper().startswith("SCH") or pc.upper() in ("STD", "XS", "XXS")):
            if not size.get("schedule"):
                size["schedule"] = pc
            size["pressure"] = ""

        # 清空非密封面端口的 Facing 污染
        fc = str(size.get("facing") or "").strip()
        if fc:
            et0 = str((size.get("ends") or [""])[0] or "").upper()
            if job.get("pnp_class") != "Gasket" and et0 not in ("FL", "LFL", "WF", "LUG"):
                size["facing"] = ""
            elif fc.upper() not in ("RF", "FF", "RTJ", "MFM", "TG", "LENS", "LJ", "FM", "M", "B", "C", "D", "E"):
                size["facing"] = ""

        m_pair = _DN_PAIR_RE.search(preset)
        m_single = _DN_SINGLE_RE.search(preset)

        if not exempt and (nominals[0] is None or float(nominals[0]) <= 0.0):
            derived = None
            if m_pair:
                derived = float(m_pair.group(1))
            elif m_single:
                derived = float(m_single.group(1))
            else:
                for key in ("DN", "D", "D1", "D_BASE", "DO", "DI", "ID1", "OD", "D_OUT", "D_IN", "D_FL", "D_BODY", "B", "W"):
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


def _filter_job_sizes(job: dict, predicate) -> dict | None:
    """按条件筛选 job['sizes']，无命中时返回 None。"""
    matched = [copy.deepcopy(s) for s in (job.get("sizes") or []) if predicate(s)]
    if not matched:
        return None
    out = copy.deepcopy(job)
    out["sizes"] = matched
    return out


def _read_csv_rows(csv_path: str) -> list:
    if not csv_path or not os.path.isfile(csv_path):
        return []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def derive_youli_variants(job: dict) -> dict:
    """拆分上海佑利 CPVC / UPVC 变体（EPDM 垫片与 GFPP 管卡为共享族）。"""
    base_job = normalize_job_sizes(job)
    csv_rows = _read_csv_rows(base_job.get("csv_path", ""))
    first_mc = (csv_rows[0].get("MaterialCode") or "").strip().upper() if csv_rows else ""
    shared = first_mc in ("EPDM", "GFPP")

    def _clone_variant(variant: str) -> dict:
        vjob = copy.deepcopy(base_job)
        if shared:
            return vjob
        is_cpvc = variant == "CPVC"
        vjob["tooltip"] = (vjob.get("tooltip") or "").replace("CPVC/UPVC", variant).replace("UPVC/CPVC", variant)
        if variant not in vjob["tooltip"]:
            vjob["tooltip"] = f"{vjob['tooltip']} ({variant})"
        new_sizes = []
        for idx, sz in enumerate(vjob.get("sizes") or []):
            s = copy.deepcopy(sz)
            raw_row = csv_rows[idx] if idx < len(csv_rows) else {}
            if is_cpvc:
                s["material_code"] = "CPVC"
                s["material"] = "CPVC 工业级氯化聚氯乙烯"
                s["standard"] = "GB/T 18998"
                if raw_row.get("Weight"):
                    try:
                        s["weight"] = float(raw_row["Weight"])
                    except ValueError:
                        pass
            else:
                s["material_code"] = "UPVC"
                s["material"] = "UPVC 工业级硬聚氯乙烯"
                s["standard"] = "GB/T 4219"
                if raw_row.get("Weight_UPVC"):
                    try:
                        s["weight"] = float(raw_row["Weight_UPVC"])
                    except ValueError:
                        pass
            for k in ("long", "short", "item_code", "preset"):
                if s.get(k):
                    s[k] = str(s[k]).replace("CPVC/UPVC", variant).replace("UPVC/CPVC", variant)
            if variant not in str(s.get("item_code") or ""):
                s["item_code"] = f"{s.get('item_code') or s['preset']}_{variant}"
            s["preset"] = f"{s['preset']}_{variant}"
            new_sizes.append(s)
        vjob["sizes"] = new_sizes
        return vjob

    if shared:
        return {"shared": True, "cpvc_job": _clone_variant("SHARED"), "upvc_job": None}
    return {"shared": False, "cpvc_job": _clone_variant("CPVC"), "upvc_job": _clone_variant("UPVC")}


def _split_shxi_metric_inch(job: dict) -> tuple[dict | None, dict | None]:
    """将 SHXI 卡套脚本拆分为公制(整数 mm)与英制(标准 in)两个独立 job。"""
    base = normalize_job_sizes(job)
    metric_sizes = []
    inch_sizes = []
    for sz in base.get("sizes") or []:
        nd0 = float(sz["nominals"][0] or 0.0)
        if nd0 in _SHXI_INCH_MAP:
            si = copy.deepcopy(sz)
            si["nominal_unit"] = "in"
            si["nominals"] = [_SHXI_INCH_MAP.get(round(float(n), 2), _SHXI_INCH_MAP.get(float(n), float(n) / 25.4)) for n in si["nominals"]]
            si["preset"] = f"{si['preset']}_IN"
            inch_sizes.append(si)
        else:
            sm = copy.deepcopy(sz)
            sm["nominal_unit"] = "mm"
            sm["preset"] = f"{sm['preset']}_MM"
            metric_sizes.append(sm)
    jm = None
    ji = None
    if metric_sizes:
        jm = copy.deepcopy(base)
        jm["nominal_unit"] = "mm"
        jm["sizes"] = metric_sizes
    if inch_sizes:
        ji = copy.deepcopy(base)
        ji["nominal_unit"] = "in"
        ji["sizes"] = inch_sizes
    return jm, ji


def _make_cpp_job(stem_label: str, family_desc: str, short: str, end_type: str, material: str, standard: str, rows: tuple, pressure: str = "", schedule: str = "", nominal_unit: str = "mm") -> dict:
    """通用原生内置 CPP 直管构造器（变长 Length=0, UseFixedLength=0）。"""
    sizes = []
    for item_code, nd, od, wt in rows:
        od_txt = f"{od:g}"
        wt_txt = f"{wt:g}"
        dn_txt = f"{nd:g}"
        desc_tail = f" {pressure}" if pressure else (f" {schedule}" if schedule else "")
        sizes.append({
            "preset": item_code,
            "call": {"D": od, "L": -1.0, "OF": -1.0},
            "param_def": f"D={od_txt},L=-1,OF=-1",
            "nominals": [nd, nd],
            "nominal_unit": nominal_unit,
            "ods": [od, od],
            "ends": [end_type, end_type],
            "short": short,
            "long": f"{short} {'DN' if nominal_unit == 'mm' else ''}{dn_txt}{'' if nominal_unit == 'mm' else 'in'} OD{od_txt}x{wt_txt}{desc_tail}".strip(),
            "iso": "TYPE=PIPE",
            "weight": None,
            "weight_unit": "",
            "standard": standard,
            "design_std": standard,
            "design_pressure_factor": None,
            "material": material,
            "material_code": "",
            "manufacturer": "",
            "gasket_std": "",
            "flange_thickness": None,
            "flange_std": "",
            "wall_thickness": wt,
            "pressure": pressure,
            "facing": "",
            "schedule": schedule,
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
        "first_port_endtypes": end_type,
        "nominal_unit": nominal_unit,
        "ports": 2,
        "params": [],
        "tooltip": family_desc,
        "tooltip_short": short,
        "tooltip_long": family_desc,
        "sizes": sizes,
        "warnings": [],
        "_variant_key": stem_label,
    }


def _make_cabletray_pipe_job(straight_job: dict) -> dict:
    """为桥架直段构造 Pipe 类别副本，确保 PLANTPIPEADD 可绘制。"""
    pjob = copy.deepcopy(straight_job)
    pjob["group"] = "Pipe"
    pjob["pnp_class"] = "Pipe"
    pjob["image"] = "Pipe"
    pjob["chain"] = ["PipeRunComponent", "Pipe"]
    pjob["category"] = "Pipe"
    pjob["tooltip"] = f"{pjob.get('tooltip') or '电缆桥架直段'} (直管路由)"
    for sz in pjob["sizes"]:
        sz["iso"] = "TYPE=PIPE"
        sz["pipe_length"] = 0.0
        sz["use_fixed_length"] = 0
        sz["ends"] = ["BV", "BV"]
        sz["facing"] = ""
    return pjob


def _make_youli_cpp_pipe_job(variant: str) -> dict:
    is_cpvc = variant.upper() == "CPVC"
    mat_code = "CPVC" if is_cpvc else "UPVC"
    mat_name = "CPVC 工业级氯化聚氯乙烯" if is_cpvc else "UPVC 工业级硬聚氯乙烯"
    std = "GB/T 18998" if is_cpvc else "GB/T 4219"
    rows = tuple((f"YL_PIPE_DN{nd:g}_{mat_code}", nd, od, wt) for nd, od, wt, _, _ in _YOULI_CPP_PIPES)
    job = _make_cpp_job(
        f"YL_{mat_code}",
        f"上海佑利 工业直管(PN1.6) ({mat_code}, {std})",
        "佑利工业直管(PN1.6)",
        "PL",
        mat_name,
        std,
        rows,
        pressure="PN16",
    )
    for idx, sz in enumerate(job["sizes"]):
        sz["material_code"] = mat_code
        sz["weight"] = _YOULI_CPP_PIPES[idx][3 if is_cpvc else 4]
        sz["weight_unit"] = "kg"
        sz["manufacturer"] = "上海佑利积水管业有限公司"
    return job


def _classify_custom_script(folder: str, job: dict) -> str:
    """将原 01~07 目录脚本归类到新库矩阵。"""
    stem = job["stem"]
    if stem in EXCLUDED_PIPELINE_STEMS:
        return "excluded"
    if stem.startswith("ACTUATOR_") or job.get("pnp_class") == "ValveActuator":
        return "actuator"
    if folder == "05_supports" or job.get("pnp_class") == "Support":
        return "supports"
    if folder == "04_instruments":
        return "instrument"
    if folder == "07_specialty":
        return "special"
    if any(k in stem for k in ("JACKET", "LINED_PTFE", "SANITARY", "TRICLAMP", "GROOVED")):
        return "special"
    ets = {str((s.get("ends") or [""])[0] or "").upper() for s in (job.get("sizes") or []) if (s.get("ends") or [""])[0]}
    if any(k in stem for k in ("_SW_", "_TH_", "GBT14383", "NIPPLE_HEX", "PLUG_HEX", "BUSHING_HEX", "API602", "NEEDLE_ROOT")) or (ets and ets.issubset({"SW", "THDF", "THDM"})):
        return "forged"
    pcs = {str(s.get("pressure") or "").upper() for s in (job.get("sizes") or []) if s.get("pressure")}
    is_asme = any(k in stem for k in ("ASME", "B16", "B1647", "B1648", "API600", "API609", "API594", "API6D", "API526", "HGT21547")) or any(p.startswith("CL") for p in pcs)
    if is_asme:
        return "asme"
    return "gb"


def _collect_folder_jobs(folder_path: Path) -> list:
    if not folder_path.is_dir():
        return []
    jobs = []
    for py_path in sorted(folder_path.rglob("*.py")):
        if "__pycache__" in py_path.parts:
            continue
        job = inspect_script(str(py_path))
        if job.get("skip_reason") or not job.get("sizes"):
            continue
        jobs.append(job)
    return jobs


def collect_script_groups(scripts_root: Path, supports_root: Path | None = None) -> dict:
    """扫描全部源脚本目录并按新库矩阵分组。"""
    scripts_root = Path(scripts_root)
    if supports_root is None:
        supports_root = scripts_root.parent / "supports"
    supports_root = Path(supports_root)

    groups = {
        "gb": [],
        "asme": [],
        "forged": [],
        "instrument": [],
        "special": [],
        "actuator": [],
        "supports_custom": [],
        "hgt21629": [],
        "zd2010": [],
        "shxi": [],
        "cabletray": [],
        "pe_sw": [],
        "pe_ef": [],
        "frp": [],
        "youli": [],
        "excluded": [],
    }

    for folder in sorted(CUSTOM_SOURCE_FOLDERS):
        fp = scripts_root / folder
        if not fp.is_dir():
            continue
        for py_path in sorted(fp.glob("*.py")):
            job = inspect_script(str(py_path))
            if job.get("skip_reason") or not job.get("sizes"):
                continue
            if job["stem"].startswith("YOULI_"):
                groups["youli"].append(job)
                continue
            bucket = _classify_custom_script(folder, job)
            if bucket == "supports":
                groups["supports_custom"].append(job)
            else:
                groups[bucket].append(job)

    folder_map = {
        "08_shxi_lok": "shxi",
        "09_cable_tray": "cabletray",
        "10_PE_socket_fusion": "pe_sw",
        "11_PE_pipe_rack": "pe_ef",
        "12_FRP_HGT21633": "frp",
        "13_YOULI_UPVC_CPVC": "youli",
    }
    for fname, key in folder_map.items():
        fp = scripts_root / fname
        if not fp.is_dir():
            continue
        for py_path in sorted(fp.glob("*.py")):
            job = inspect_script(str(py_path))
            if job.get("skip_reason") or not job.get("sizes"):
                continue
            groups[key].append(job)

    groups["hgt21629"] = _collect_folder_jobs(supports_root / "hgt_21629")
    groups["zd2010"] = _collect_folder_jobs(supports_root / "cd_zd2010")
    return groups


def _load_schema_sql(donor_path: str) -> dict:
    sql_map = dict(store._FALLBACK_TABLE_SQL)
    sql_map.update(_EXTRA_FALLBACK_SQL)
    if donor_path and os.path.isfile(donor_path):
        con = sqlite3.connect(donor_path)
        try:
            for name, sql in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"):
                sql_map[name] = sql
        finally:
            con.close()
    return sql_map


def _resolve_donors(plant_root: Path) -> dict:
    common = plant_root / "CPak Common"
    cands = {
        "schema_donor": [
            plant_root / "CPak DIN" / "DIN Pipes and Fittings Catalog.pcat",
            plant_root / "CPak ASME" / "ASME Pipes and Fittings Catalog.pcat",
            common / "PipeSupports Catalog.pcat",
        ],
        "catalog_donor": [
            plant_root / "CPak DIN" / "DIN Pipes and Fittings Catalog.pcat",
            plant_root / "CPak ASME" / "ASME Pipes and Fittings Catalog.pcat",
        ],
        "actuator_donor": [
            common / "Actuator Catalog.acat",
            plant_root / "CPak Common" / "Actuator Catalog.acat",
        ],
        "spec_donor": [
            plant_root / "CPak DIN" / "DIN_PN16.pspc",
            plant_root / "CPak ASME" / "CS150.pspc",
        ],
        "pspx_donor": [
            plant_root / "CPak DIN" / "DIN_PN16.pspx",
            plant_root / "CPak ASME" / "CS150.pspx",
        ],
    }
    resolved = {}
    for k, paths in cands.items():
        found = next((str(p) for p in paths if p.is_file()), "")
        resolved[k] = found
    if not resolved["catalog_donor"]:
        raise FileNotFoundError(f"未在 {plant_root} 找到原厂元件库 donor")
    if not resolved["spec_donor"]:
        # 从任意 .pspc 兜底
        any_pspc = next(plant_root.rglob("*.pspc"), None)
        if any_pspc:
            resolved["spec_donor"] = str(any_pspc)
    if not resolved["pspx_donor"]:
        any_pspx = next(plant_root.rglob("*.pspx"), None)
        if any_pspx:
            resolved["pspx_donor"] = str(any_pspx)
    if not resolved["actuator_donor"]:
        resolved["actuator_donor"] = resolved["catalog_donor"]
    return resolved


def _finalize_db(con: sqlite3.Connection, name: str, description: str, is_spec: bool, skip_fasteners: bool = False) -> dict:
    """补齐视图、执行机构字段、法兰 S2/AutoFlange、紧固件、描述并校验 SQLite 完整性。"""
    if description:
        con.execute(
            "UPDATE RepositoryDescriptor SET Name=?, Description=?",
            (name, f"P3dPyPad {description}" if "P3dPyPad" not in description else description),
        )
    if not skip_fasteners:
        store.clear_custom_designations(con)
        store.backfill_valve_actuator_fields(con)
        store.normalize_flange_ports_and_autoflange(con, name, is_spec=is_spec)
    fastener_info = {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}
    if is_spec and not skip_fasteners:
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

    if is_spec and not skip_fasteners:
        part_filter = "NOT (b.PnPClassName IN ('Gasket', 'BoltSet') AND e.PartCategory = 'Fasteners')"
        rows = con.execute(
            f"SELECT COUNT(*) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID WHERE {part_filter}"
        ).fetchone()[0]
        tmpls = con.execute(
            f"SELECT COUNT(DISTINCT e.ContentGeometryTemplate) FROM EngineeringItems e "
            f"JOIN PnPBase b ON b.PnPID = e.PnPID "
            f"WHERE {part_filter} AND e.ContentGeometryTemplate IS NOT NULL AND TRIM(e.ContentGeometryTemplate) != ''"
        ).fetchone()[0]
        fams = con.execute(
            f"SELECT COUNT(DISTINCT e.PartFamilyId) FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID WHERE {part_filter}"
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
    db_type_str: str,
    is_spec: bool,
    entries: list,
    skip_fasteners: bool = False,
) -> dict:
    if dest.exists():
        dest.unlink()
    repo_type = store.SPEC_TYPE if is_spec else (store.CATALOG_TYPE)
    con = store._ensure_database(str(dest), donor, name, repo_type, "Standard", db_type_str, append=False)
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
                store._insert_part(con, job, size, part_id, family_uuid, size_uuid, cat_family_uuid, is_spec, cat_id)
                if job["ports"] <= 1:
                    continue
                for port_idx in range(2, job["ports"] + 1):
                    port_id = alloc.next_base()
                    rel_id = alloc.next_rel()
                    port_uuid = stable_uuid(f"{ns}:port:{job['stem']}:{size['preset']}:S{port_idx}")
                    store._insert_port(con, job, size, part_id, port_id, rel_id, port_idx, port_uuid)
        alloc.flush(con)
        return _finalize_db(con, name, description, is_spec=is_spec, skip_fasteners=skip_fasteners)
    except Exception:
        try:
            con.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        con.close()


def _generate_catalog_thumbnails(pcat_path: Path, stage_dir: Path, script_path_by_stem: dict, missing_thumbs: list) -> int:
    cat_stem = pcat_path.stem
    out_root = stage_dir / cat_stem
    con = sqlite3.connect(str(pcat_path))
    copied = 0
    try:
        rows = con.execute("""
            SELECT DISTINCT b.PnPClassName, e.PartFamilyId, e.ContentGeometryTemplate
            FROM EngineeringItems e JOIN PnPBase b ON b.PnPID = e.PnPID
            WHERE e.ContentGeometryTemplate IS NOT NULL AND TRIM(e.ContentGeometryTemplate) != ''
        """).fetchall()
        for cls_name, fid_blob, tpl in rows:
            import uuid
            fid_str = str(uuid.UUID(bytes_le=fid_blob))
            if tpl == "CPP":
                # 为原生内置 CPP 直管生成干净的 3 通道 RGB 等轴测圆管缩略图（避免缺图）
                from PIL import Image, ImageDraw
                for sz in THUMB_SIZES:
                    dst_dir = out_root / str(sz)
                    dst_dir.mkdir(parents=True, exist_ok=True)
                    img = Image.new("RGB", (sz, sz), (255, 255, 255))
                    drw = ImageDraw.Draw(img)
                    m = max(2, sz // 8)
                    r = max(2, sz // 10)
                    p1 = (m + r, sz - m - r)
                    p2 = (sz - m - r, m + r)
                    drw.line([p1, p2], fill=(100, 116, 139), width=max(3, sz // 8))
                    drw.line([(p1[0] - 1, p1[1] - 1), (p2[0] - 1, p2[1] - 1)], fill=(180, 190, 204), width=max(1, sz // 24))
                    drw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=(71, 85, 105), outline=(30, 41, 59))
                    drw.ellipse([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r], fill=(148, 163, 184), outline=(30, 41, 59))
                    img.save(dst_dir / f"{cls_name}_{fid_str}_{sz}.png", "PNG")
                    copied += 1
                continue
            sp = script_path_by_stem.get(tpl)
            if not sp:
                continue
            src_dir = os.path.dirname(sp)
            for sz in THUMB_SIZES:
                src_png = os.path.join(src_dir, f"{tpl}_{sz}.png")
                if not os.path.isfile(src_png):
                    missing_thumbs.append(src_png)
                    continue
                dst_dir = out_root / str(sz)
                dst_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_png, dst_dir / f"{cls_name}_{fid_str}_{sz}.png")
                copied += 1
    finally:
        con.close()
    return copied


def _snapshot_existing_stats(libs_dir: Path) -> dict:
    stats = {}
    if not libs_dir.is_dir():
        return stats
    for p in sorted(libs_dir.iterdir()):
        if p.suffix.lower() not in (".pcat", ".acat", ".pspc"):
            continue
        try:
            con = sqlite3.connect(str(p))
            rows = con.execute("SELECT COUNT(*) FROM EngineeringItems").fetchone()[0]
            fams = con.execute("SELECT COUNT(DISTINCT PartFamilyId) FROM EngineeringItems").fetchone()[0]
            con.close()
            stats[p.name] = {"rows": rows, "families": fams}
        except Exception:
            stats[p.name] = {"rows": -1, "families": -1}
    return stats


def _write_cabletray_pspx_priorities(pspx_path: Path, pspc_path: Path) -> None:
    """刷新桥架等级库的 PartUsePriorities.xml。"""
    try:
        from plant3d_manifold.catalog.branchtable import update_pspx_branchtable
        update_pspx_branchtable(str(pspc_path), str(pspx_path))
    except Exception:
        pass


def _build_entry(job: dict, cat_name: str, spec_name: str | None, tag: str = "") -> dict:
    key = f"{tag}:{job['stem']}" if tag else job["stem"]
    cat_fam = stable_uuid(f"catalog:{cat_name}:{key}")
    if spec_name is None:
        return {"job": job, "family_uuid": cat_fam, "id_namespace": f"cat:{cat_name}:{tag}" if tag else f"cat:{cat_name}"}
    return {
        "job": job,
        "family_uuid": stable_uuid(f"spec:{spec_name}:{key}"),
        "catalog_family_uuid": cat_fam,
        "catalog_id": cat_name,
        "id_namespace": f"spec:{spec_name}:{tag}" if tag else f"spec:{spec_name}",
    }


def _collect_flange_donors(spec_jobs: list, pcls_filter: set | None = None) -> list:
    """收集用于匹配仪表/特种件法兰端口的标准对焊法兰。"""
    donors = []
    for raw_job in spec_jobs:
        if raw_job["stem"] in ("FLANGE_WN_HGT20592", "FLANGE_SO_HGT20592", "FLANGE_WN_B165", "FLANGE_SO_B165", "FLANGE_WN_B1647"):
            j = normalize_job_sizes(raw_job)
            if pcls_filter:
                j = _filter_job_sizes(j, lambda s: str(s.get("pressure") or "").upper() in pcls_filter)
            if j:
                donors.append(j)
    return donors


def build_plan(groups: dict, only: set | None = None) -> dict:
    plan = {}
    def want(k): return not only or k in only

    if want("gb"):
        plan["P3dPyPadGB.pcat"] = {"group": "gb", "families": len(groups["gb"]), "rows": sum(len(j["sizes"]) for j in groups["gb"])}
        plan["P3dPyPadGB_PN16.pspc"] = {"group": "gb", "families": len(groups["gb"]), "rows": -1}
        plan["P3dPyPadGB_PN40.pspc"] = {"group": "gb", "families": len(groups["gb"]), "rows": -1}
    if want("asme"):
        plan["P3dPyPadASME.pcat"] = {"group": "asme", "families": len(groups["asme"]) + len(groups["forged"]), "rows": sum(len(j["sizes"]) for j in groups["asme"] + groups["forged"])}
        plan["P3dPyPadASME_CL150.pspc"] = {"group": "asme", "families": -1, "rows": -1}
        plan["P3dPyPadASME_CL300.pspc"] = {"group": "asme", "families": -1, "rows": -1}
        plan["P3dPyPadForged_CL3000.pspc"] = {"group": "asme", "families": len(groups["forged"]), "rows": -1}
    if want("specialty"):
        plan["P3dPyPadSpecialty.pcat"] = {"group": "specialty", "families": len(groups["instrument"]) + len(groups["special"]), "rows": -1}
        plan["P3dPyPadInstrument.pspc"] = {"group": "specialty", "families": len(groups["instrument"]), "rows": -1}
        plan["P3dPyPadSpecial.pspc"] = {"group": "specialty", "families": len(groups["special"]), "rows": -1}
        plan["P3dPyPadActuators.acat"] = {"group": "specialty", "families": len(groups["actuator"]), "rows": sum(len(j["sizes"]) for j in groups["actuator"])}
    if want("pe"):
        plan["P3dPyPadPE.pcat"] = {"group": "pe", "families": len(groups["pe_sw"]) + len(groups["pe_ef"]), "rows": -1}
        plan["P3dPyPadPE_SW.pspc"] = {"group": "pe", "families": len(groups["pe_sw"]), "rows": -1}
        plan["P3dPyPadPE_EF.pspc"] = {"group": "pe", "families": len(groups["pe_ef"]), "rows": -1}
    if want("youli"):
        plan["P3dPyPadYLPVC.pcat"] = {"group": "youli", "families": -1, "rows": -1}
        plan["P3dPyPadYLCPVC.pspc"] = {"group": "youli", "families": len(groups["youli"]) + 1, "rows": -1}
        plan["P3dPyPadYLUPVC.pspc"] = {"group": "youli", "families": len(groups["youli"]) + 1, "rows": -1}
    if want("frp"):
        plan["P3dPyPadFRP.pcat"] = {"group": "frp", "families": len(groups["frp"]) + 1, "rows": -1}
        plan["P3dPyPadFRP.pspc"] = {"group": "frp", "families": len(groups["frp"]) + 1, "rows": -1}
    if want("shxi"):
        plan["P3dPyPadSHXI.pcat"] = {"group": "shxi", "families": -1, "rows": -1}
        plan["P3dPyPadSHXI_Metric.pspc"] = {"group": "shxi", "families": -1, "rows": -1}
        plan["P3dPyPadSHXI_Inch.pspc"] = {"group": "shxi", "families": -1, "rows": -1}
    if want("cabletray"):
        plan["P3dPyPadCableTray.pcat"] = {"group": "cabletray", "families": len(groups["cabletray"]), "rows": -1}
        plan["P3dPyPadCableTray.pspc"] = {"group": "cabletray", "families": len(groups["cabletray"]), "rows": -1}
    if want("supports"):
        plan["P3dPyPadSupports.pcat"] = {"group": "supports", "families": len(groups["supports_custom"]) + len(groups["hgt21629"]), "rows": -1}
        plan["P3dPyPadSupports.pspc"] = {"group": "supports", "families": len(groups["supports_custom"]) + len(groups["hgt21629"]), "rows": -1}
        plan["P3dPyPadZD2010.pcat"] = {"group": "supports", "families": len(groups["zd2010"]), "rows": -1}
        plan["P3dPyPadZD2010.pspc"] = {"group": "supports", "families": len(groups["zd2010"]), "rows": -1}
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
    repo_root = Path(repo_root).resolve()
    libs_dir = Path(libs_dir).resolve() if libs_dir else (repo_root / "pyscripts" / "_libs")
    scripts_root = Path(scripts_root).resolve() if scripts_root else (repo_root / "pyscripts" / "custom_scripts")
    supports_root = repo_root / "pyscripts" / "supports"
    tmp_root = repo_root / ".tmp" / "gemini_libs"
    report_path = Path(report_path).resolve() if report_path else (tmp_root / "rebuild_report.json")

    groups = collect_script_groups(scripts_root, supports_root=supports_root)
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
        "excluded_stems": sorted(EXCLUDED_PIPELINE_STEMS),
        "obsolete_removed": [],
        "stale_manifests_removed": [],
        "missing_thumbnail_sources": [],
        "libraries": {},
        "status": "planned",
    }

    if not apply_changes:
        for fname, exp in plan.items():
            report["libraries"][fname] = {"group": exp["group"], "before": before_stats.get(fname), "planned": exp}
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report

    donors = _resolve_donors(Path(plant_root))
    schema_sql = _load_schema_sql(donors["schema_donor"])

    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = tmp_root / f"backup_{ts}"
    if libs_dir.is_dir():
        backup_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(libs_dir, backup_dir)
        report["backup_dir"] = str(backup_dir)

    script_path_by_stem = {}
    for jlist in groups.values():
        for j in jlist:
            if j.get("path"):
                script_path_by_stem[j["stem"]] = j["path"]

    def want(k): return not only or k in only

    staged_files = []
    staged_thumb_dirs = []
    missing_thumbs = []

    def _record(fname, grp, st):
        prev = before_stats.get(fname)
        report["libraries"][fname] = {
            "group": grp,
            "before": prev,
            "after": st,
            "delta_rows": (st["rows"] - prev["rows"]) if prev and prev["rows"] >= 0 else st["rows"],
        }

    with tempfile.TemporaryDirectory(prefix="p3d_rebuild_") as stage_str:
        stage = Path(stage_str)

        # 标准钢质直管模板（Schedule='SCH40'，PressureClass=''，杜绝壁厚混入压力等级）
        bv_pipe_job = _make_cpp_job("BV", "无缝钢管 (GB/T 8163 对焊)", "无缝钢管", "BV", "20# 优质碳素结构钢", "GB/T 8163-2018",
                                    tuple((f"PIPE_BV_DN{nd:g}", nd, od, wt) for nd, od, wt, _ in _STD_STEEL_CPP_PIPES), schedule="SCH40")
        pl_pipe_job = _make_cpp_job("PL", "无缝钢管 (ASME/GB 平端承插/螺纹)", "平端钢管", "PL", "20#/A105", "GB/T 8163 / B36.10",
                                    tuple((f"PIPE_PL_DN{nd:g}", nd, od, wt) for nd, od, wt, _ in _STD_STEEL_CPP_PIPES if nd <= 100), schedule="SCH80")
        grv_pipe_job = _make_cpp_job("GRV", "沟槽连接碳钢管 (CJ/T 156)", "沟槽钢管", "GRV", "Q235B/20#", "CJ/T 156",
                                     tuple((f"PIPE_GRV_DN{nd:g}", nd, od, wt) for nd, od, wt, _ in _STD_STEEL_CPP_PIPES if 50 <= nd <= 300), pressure="PN16")
        tc_pipe_job = _make_cpp_job("TC", "卫生级卡箍不锈钢管 (ISO 2037)", "卫生级管", "TC", "316L", "ISO 2037 / ASME BPE",
                                    tuple((f"PIPE_TC_DN{nd:g}", nd, od, wt) for nd, od, wt, _ in _STD_STEEL_CPP_PIPES if nd <= 100))

        # 收集标准国标/美标共享对焊管件（无 PressureClass 的 GB/T 12459 / B16.9 对焊件）
        gb_shared_bw = [
            normalize_job_sizes(j) for j in groups["gb"]
            if all((s.get("pressure") or "") == "" for s in j["sizes"])
            and all((s.get("ends") or [""])[0] in ("BV", "Universal_ET", "THDF", "SW") for s in j["sizes"])
        ]

        # === 1. P3dPyPadGB (PN16 + PN40) ===
        if want("gb"):
            cat_name = "P3dPyPadGB"
            cat_entries = [_build_entry(bv_pipe_job, cat_name, None, "CPP_BV")]
            pn16_entries = [_build_entry(bv_pipe_job, cat_name, "P3dPyPadGB_PN16", "CPP_BV")]
            pn40_entries = [_build_entry(bv_pipe_job, cat_name, "P3dPyPadGB_PN40", "CPP_BV")]

            for raw_job in groups["gb"]:
                job = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(job, cat_name, None))
                j16 = _filter_job_sizes(job, lambda s: str(s.get("pressure") or "").upper() in ("", "PN6", "PN10", "PN16", "PN20"))
                if j16:
                    pn16_entries.append(_build_entry(j16, cat_name, "P3dPyPadGB_PN16"))
                j40 = _filter_job_sizes(job, lambda s: str(s.get("pressure") or "").upper() in ("", "PN25", "PN40", "PN63", "PN100", "PN160", "PN250", "PN320", "PN420"))
                if j40:
                    pn40_entries.append(_build_entry(j40, cat_name, "P3dPyPadGB_PN40"))

            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "国标工业管道与阀门元件库 (GB/HG)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "gb", st_cat)

            for sname, sdesc, entries in (
                ("P3dPyPadGB_PN16", "国标工业管道等级库 PN16 (GB/T 12459 + HG/T 20592)", pn16_entries),
                ("P3dPyPadGB_PN40", "国标中高压管道等级库 PN40+ (GB/T 12459 + HG/T 20592)", pn40_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "gb", st)

        # === 2. P3dPyPadASME (CL150 + CL300+ + Forged_CL3000) ===
        if want("asme"):
            cat_name = "P3dPyPadASME"
            cat_entries = [
                _build_entry(bv_pipe_job, cat_name, None, "CPP_BV"),
                _build_entry(pl_pipe_job, cat_name, None, "CPP_PL"),
            ]
            cl150_entries = [_build_entry(bv_pipe_job, cat_name, "P3dPyPadASME_CL150", "CPP_BV")]
            cl300_entries = [_build_entry(bv_pipe_job, cat_name, "P3dPyPadASME_CL300", "CPP_BV")]
            forged_entries = [_build_entry(pl_pipe_job, cat_name, "P3dPyPadForged_CL3000", "CPP_PL")]

            # 共享对焊管件同步入美标元件库及 CL150/CL300 等级库，确保 CatalogPartFamilyId 100% 闭合
            for bwj in gb_shared_bw:
                if bwj["pnp_class"] in ("Elbow", "Tee", "Reducer", "Cross", "Cap", "Olet"):
                    cat_entries.append(_build_entry(bwj, cat_name, None, "SHARED_BW"))
                    cl150_entries.append(_build_entry(bwj, cat_name, "P3dPyPadASME_CL150", "SHARED_BW"))
                    cl300_entries.append(_build_entry(bwj, cat_name, "P3dPyPadASME_CL300", "SHARED_BW"))

            for raw_job in groups["asme"]:
                job = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(job, cat_name, None))
                j150 = _filter_job_sizes(job, lambda s: str(s.get("pressure") or "").upper() in ("", "CL150"))
                if j150:
                    cl150_entries.append(_build_entry(j150, cat_name, "P3dPyPadASME_CL150"))
                j300 = _filter_job_sizes(job, lambda s: str(s.get("pressure") or "").upper() in ("", "CL300", "CL600", "CL900", "CL1500", "CL2500"))
                if j300:
                    cl300_entries.append(_build_entry(j300, cat_name, "P3dPyPadASME_CL300"))

            for raw_job in groups["forged"]:
                job = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(job, cat_name, None, "FORGED"))
                forged_entries.append(_build_entry(job, cat_name, "P3dPyPadForged_CL3000", "FORGED"))

            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "美标及锻钢工业管道阀门元件库 (ASME/API/B16.11)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "asme", st_cat)

            for sname, sdesc, entries in (
                ("P3dPyPadASME_CL150", "美标工业管道等级库 CL150 (ASME B16.5/B16.9/API)", cl150_entries),
                ("P3dPyPadASME_CL300", "美标中高压管道等级库 CL300+ (ASME B16.5/API)", cl300_entries),
                ("P3dPyPadForged_CL3000", "锻钢承插/螺纹高压小管件等级库 (GB/T 14383 / ASME B16.11)", forged_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "asme", st)

        # === 3. P3dPyPadSpecialty (Instrument + Special) + P3dPyPadActuators.acat ===
        if want("specialty"):
            cat_name = "P3dPyPadSpecialty"
            cat_entries = [
                _build_entry(bv_pipe_job, cat_name, None, "CPP_BV"),
                _build_entry(pl_pipe_job, cat_name, None, "CPP_PL"),
                _build_entry(grv_pipe_job, cat_name, None, "CPP_GRV"),
                _build_entry(tc_pipe_job, cat_name, None, "CPP_TC"),
            ]
            inst_entries = [
                _build_entry(bv_pipe_job, cat_name, "P3dPyPadInstrument", "CPP_BV"),
                _build_entry(pl_pipe_job, cat_name, "P3dPyPadInstrument", "CPP_PL"),
            ]
            spec_entries = [
                _build_entry(bv_pipe_job, cat_name, "P3dPyPadSpecial", "CPP_BV"),
                _build_entry(pl_pipe_job, cat_name, "P3dPyPadSpecial", "CPP_PL"),
                _build_entry(grv_pipe_job, cat_name, "P3dPyPadSpecial", "CPP_GRV"),
                _build_entry(tc_pipe_job, cat_name, "P3dPyPadSpecial", "CPP_TC"),
            ]
            for raw_job in groups["instrument"]:
                job = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(job, cat_name, None, "INST"))
                inst_entries.append(_build_entry(job, cat_name, "P3dPyPadInstrument", "INST"))
            for raw_job in groups["special"]:
                job = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(job, cat_name, None, "SPEC"))
                spec_entries.append(_build_entry(job, cat_name, "P3dPyPadSpecial", "SPEC"))

            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "仪表与特种工艺管道元件库 (已排除多口分配器)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "specialty", st_cat)

            for sname, sdesc, entries in (
                ("P3dPyPadInstrument", "在线工业仪表等级库 (04_instruments)", inst_entries),
                ("P3dPyPadSpecial", "特种工艺与衬氟/卫生/沟槽管件等级库", spec_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "specialty", st)

            # 独立执行机构元件库 P3dPyPadActuators.acat
            act_name = "P3dPyPadActuators"
            act_entries = [_build_entry(normalize_job_sizes(j), act_name, None, "ACT") for j in groups["actuator"]]
            if act_entries:
                acat = stage / f"{act_name}.acat"
                st_act = _write_entries_to_db(acat, donors["actuator_donor"], schema_sql, act_name, "独立阀门执行机构元件库 (ValveActuator)", "catalog", False, act_entries, skip_fasteners=True)
                st_act["thumbnails"] = _generate_catalog_thumbnails(acat, stage, script_path_by_stem, missing_thumbs)
                staged_files.append(acat); staged_thumb_dirs.append(stage / act_name); _record(acat.name, "specialty", st_act)

        # === 4. P3dPyPadPE (合并原 PESF + PERK) ===
        if want("pe"):
            cat_name = "P3dPyPadPE"
            pe_sw_pipe = _make_cpp_job("PE_SW", "PE承插热熔直管 (PN16)", "PE承插直管", "PL", "PE100 聚乙烯", "GB/T 13663.2", _PE_SW_CPP_ROWS, pressure="PN16")
            pe_ef_pipe = _make_cpp_job("PE_EF", "PE钢骨架复合直管 (PN16 对焊)", "PE复合直管", "BV", "钢丝网骨架PE复合管", "CJ/T 189", _PE_EF_CPP_ROWS, pressure="PN16")
            pe_ef_pl_pipe = _make_cpp_job("PE_EF_PL", "PE钢骨架复合直管 (PN16 电熔/承插)", "PE电熔直管", "PL", "钢丝网骨架PE复合管", "CJ/T 189", _PE_EF_CPP_ROWS, pressure="PN16")
            cat_entries = [
                _build_entry(pe_sw_pipe, cat_name, None, "CPP_SW"),
                _build_entry(pe_ef_pipe, cat_name, None, "CPP_EF"),
                _build_entry(pe_ef_pl_pipe, cat_name, None, "CPP_EF_PL"),
            ]
            sw_entries = [_build_entry(pe_sw_pipe, cat_name, "P3dPyPadPE_SW", "CPP_SW")]
            ef_entries = [
                _build_entry(pe_ef_pipe, cat_name, "P3dPyPadPE_EF", "CPP_EF"),
                _build_entry(pe_ef_pl_pipe, cat_name, "P3dPyPadPE_EF", "CPP_EF_PL"),
            ]
            for raw_job in groups["pe_sw"]:
                j = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(j, cat_name, None, "SW"))
                sw_entries.append(_build_entry(j, cat_name, "P3dPyPadPE_SW", "SW"))
            for raw_job in groups["pe_ef"]:
                j = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(j, cat_name, None, "EF"))
                ef_entries.append(_build_entry(j, cat_name, "P3dPyPadPE_EF", "EF"))

            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "PE 聚乙烯管道元件库 (承插热熔 + 钢骨架电熔)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "pe", st_cat)

            for sname, sdesc, entries in (
                ("P3dPyPadPE_SW", "PE 承插热熔管道等级库 (PN16, GB/T 13663)", sw_entries),
                ("P3dPyPadPE_EF", "PE 钢骨架/电熔复合管道等级库 (PN16, CJ/T 189)", ef_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "pe", st)

        # === 5. P3dPyPadYLPVC (CPVC + UPVC) ===
        if want("youli"):
            cat_name = "P3dPyPadYLPVC"
            cpvc_name, upvc_name = "P3dPyPadYLCPVC", "P3dPyPadYLUPVC"
            cat_entries, cpvc_entries, upvc_entries = [], [], []
            for raw_job in groups["youli"]:
                v = derive_youli_variants(raw_job)
                if v["shared"]:
                    sj = v["cpvc_job"]
                    cat_entries.append(_build_entry(sj, cat_name, None, "SHARED"))
                    cpvc_entries.append(_build_entry(sj, cat_name, cpvc_name, "SHARED"))
                    upvc_entries.append(_build_entry(sj, cat_name, upvc_name, "SHARED"))
                else:
                    cj, uj = v["cpvc_job"], v["upvc_job"]
                    cat_entries.append(_build_entry(cj, cat_name, None, "CPVC"))
                    cat_entries.append(_build_entry(uj, cat_name, None, "UPVC"))
                    cpvc_entries.append(_build_entry(cj, cat_name, cpvc_name, "CPVC"))
                    upvc_entries.append(_build_entry(uj, cat_name, upvc_name, "UPVC"))
            cp = _make_youli_cpp_pipe_job("CPVC"); up = _make_youli_cpp_pipe_job("UPVC")
            cat_entries.append(_build_entry(cp, cat_name, None, "CPVC_CPP"))
            cat_entries.append(_build_entry(up, cat_name, None, "UPVC_CPP"))
            cpvc_entries.append(_build_entry(cp, cat_name, cpvc_name, "CPVC_CPP"))
            upvc_entries.append(_build_entry(up, cat_name, upvc_name, "UPVC_CPP"))

            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "上海佑利 GB 工业用 CPVC/UPVC 共享元件库", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "youli", st_cat)

            for sname, sdesc, entries in (
                (cpvc_name, "上海佑利 GB 工业用 CPVC 管道等级库 (GB/T 18998)", cpvc_entries),
                (upvc_name, "上海佑利 GB 工业用 UPVC 管道等级库 (GB/T 4219)", upvc_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "youli", st)

        # === 6. P3dPyPadFRP (PN10 + FF) ===
        if want("frp"):
            cat_name = "P3dPyPadFRP"
            frp_pipe = _make_cpp_job("FRP", "FRP 玻璃钢直管 (HG/T 21633 PN10)", "FRP直管", "BV", "FRP (HG/T 21633)", "HG/T 21633-2024", _FRP_CPP_ROWS, pressure="PN10")
            cat_entries = [_build_entry(frp_pipe, cat_name, None, "CPP")]
            spec_entries = [_build_entry(frp_pipe, cat_name, cat_name, "CPP")]
            for raw_job in groups["frp"]:
                j = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(j, cat_name, None))
                spec_entries.append(_build_entry(j, cat_name, cat_name))
            pcat = stage / f"{cat_name}.pcat"; sp = stage / f"{cat_name}.pspc"; sx = stage / f"{cat_name}.pspx"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "FRP 玻璃钢管件元件库 (HG/T 21633 PN10)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            st_sp = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, cat_name, "FRP 玻璃钢等级库 (HG/T 21633 PN10)", "spec", True, spec_entries)
            _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st_sp["thumbnails"] = 0
            staged_files.extend([pcat, sp, sx]); staged_thumb_dirs.append(stage / cat_name)
            _record(pcat.name, "frp", st_cat); _record(sp.name, "frp", st_sp)

        # === 7. P3dPyPadSHXI (Metric mm + Inch in, SW + PL, PN40) ===
        if want("shxi"):
            cat_name = "P3dPyPadSHXI"
            m_pipe = _make_cpp_job("SHXI_M", "SHXI-LOK 公制不锈钢仪表导管 (PN40)", "公制仪表导管", "PL", "316L 不锈钢", "ASTM A269 / GB/T 14976", _SHXI_METRIC_CPP_ROWS, pressure="PN40", nominal_unit="mm")
            i_pipe = _make_cpp_job("SHXI_I", "SHXI-LOK 英制不锈钢仪表导管 (PN40)", "英制仪表导管", "PL", "316L 不锈钢", "ASTM A269", _SHXI_INCH_CPP_ROWS, pressure="PN40", nominal_unit="in")
            cat_entries = [_build_entry(m_pipe, cat_name, None, "CPP_M"), _build_entry(i_pipe, cat_name, None, "CPP_I")]
            m_entries = [_build_entry(m_pipe, cat_name, "P3dPyPadSHXI_Metric", "CPP_M")]
            i_entries = [_build_entry(i_pipe, cat_name, "P3dPyPadSHXI_Inch", "CPP_I")]
            for raw_job in groups["shxi"]:
                jm, ji = _split_shxi_metric_inch(raw_job)
                if jm:
                    cat_entries.append(_build_entry(jm, cat_name, None, "M"))
                    m_entries.append(_build_entry(jm, cat_name, "P3dPyPadSHXI_Metric", "M"))
                if ji:
                    cat_entries.append(_build_entry(ji, cat_name, None, "I"))
                    i_entries.append(_build_entry(ji, cat_name, "P3dPyPadSHXI_Inch", "I"))
            pcat = stage / f"{cat_name}.pcat"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "SHXI-LOK 双卡套仪表管件元件库 (公制+英制)", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            staged_files.append(pcat); staged_thumb_dirs.append(stage / cat_name); _record(pcat.name, "shxi", st_cat)

            for sname, sdesc, entries in (
                ("P3dPyPadSHXI_Metric", "SHXI-LOK 卡套仪表等级库 (公制 mm, PN40)", m_entries),
                ("P3dPyPadSHXI_Inch", "SHXI-LOK 卡套仪表等级库 (英制 in, PN40)", i_entries),
            ):
                sp = stage / f"{sname}.pspc"; sx = stage / f"{sname}.pspx"
                st = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sname, sdesc, "spec", True, entries)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st["thumbnails"] = 0
                staged_files.extend([sp, sx]); _record(sp.name, "shxi", st)

        # === 8. P3dPyPadCableTray ===
        if want("cabletray"):
            cat_name = "P3dPyPadCableTray"
            cat_entries, spec_entries = [], []
            for raw_job in groups["cabletray"]:
                j = normalize_job_sizes(raw_job)
                cat_entries.append(_build_entry(j, cat_name, None))
                spec_entries.append(_build_entry(j, cat_name, cat_name))
                if j["stem"] == "CT_STRAIGHT":
                    pj = _make_cabletray_pipe_job(j)
                    cat_entries.append(_build_entry(pj, cat_name, None, "PIPE"))
                    spec_entries.append(_build_entry(pj, cat_name, cat_name, "PIPE"))
            pcat = stage / f"{cat_name}.pcat"; sp = stage / f"{cat_name}.pspc"; sx = stage / f"{cat_name}.pspx"
            st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, cat_name, "P3dPyPad 电缆桥架元件库", "catalog", False, cat_entries)
            st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
            st_sp = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, cat_name, "P3dPyPad 电缆桥架等级库", "spec", True, spec_entries)
            _write_opc_pspx(sx, donors["pspx_donor"], sp.name)
            _write_cabletray_pspx_priorities(sx, sp); st_sp["thumbnails"] = 0
            staged_files.extend([pcat, sp, sx]); staged_thumb_dirs.append(stage / cat_name)
            _record(pcat.name, "cabletray", st_cat); _record(sp.name, "cabletray", st_sp)

        # === 9. P3dPyPadSupports (05_supports + hgt_21629) & P3dPyPadZD2010 ===
        if want("supports"):
            sup_name = "P3dPyPadSupports"
            sup_cat_e, sup_spec_e = [], []
            for raw_job in groups["supports_custom"] + groups["hgt21629"]:
                j = normalize_job_sizes(raw_job)
                sup_cat_e.append(_build_entry(j, sup_name, None, "SUP"))
                sup_spec_e.append(_build_entry(j, sup_name, sup_name, "SUP"))
            if sup_cat_e:
                pcat = stage / f"{sup_name}.pcat"; sp = stage / f"{sup_name}.pspc"; sx = stage / f"{sup_name}.pspx"
                st_cat = _write_entries_to_db(pcat, donors["catalog_donor"], schema_sql, sup_name, "通用与化工支吊架元件库 (05_supports + HG/T 21629)", "catalog", False, sup_cat_e, skip_fasteners=True)
                st_cat["thumbnails"] = _generate_catalog_thumbnails(pcat, stage, script_path_by_stem, missing_thumbs)
                st_sp = _write_entries_to_db(sp, donors["spec_donor"], schema_sql, sup_name, "通用与化工支吊架等级库 (05_supports + HG/T 21629)", "spec", True, sup_spec_e, skip_fasteners=True)
                _write_opc_pspx(sx, donors["pspx_donor"], sp.name); st_sp["thumbnails"] = 0
                staged_files.extend([pcat, sp, sx]); staged_thumb_dirs.append(stage / sup_name)
                _record(pcat.name, "supports", st_cat); _record(sp.name, "supports", st_sp)

            zd_name = "P3dPyPadZD2010"
            zd_cat_e, zd_spec_e = [], []
            for raw_job in groups["zd2010"]:
                j = normalize_job_sizes(raw_job)
                zd_cat_e.append(_build_entry(j, zd_name, None, "ZD"))
                zd_spec_e.append(_build_entry(j, zd_name, zd_name, "ZD"))
            if zd_cat_e:
                zpcat = stage / f"{zd_name}.pcat"; zsp = stage / f"{zd_name}.pspc"; zsx = stage / f"{zd_name}.pspx"
                zst_cat = _write_entries_to_db(zpcat, donors["catalog_donor"], schema_sql, zd_name, "CD-ZD2010 电力支吊架元件库 (83 族，标准公制 DN)", "catalog", False, zd_cat_e, skip_fasteners=True)
                zst_cat["thumbnails"] = _generate_catalog_thumbnails(zpcat, stage, script_path_by_stem, missing_thumbs)
                zst_sp = _write_entries_to_db(zsp, donors["spec_donor"], schema_sql, zd_name, "CD-ZD2010 电力支吊架等级库 (83 族，标准公制 DN)", "spec", True, zd_spec_e, skip_fasteners=True)
                _write_opc_pspx(zsx, donors["pspx_donor"], zsp.name); zst_sp["thumbnails"] = 0
                staged_files.extend([zpcat, zsp, zsx]); staged_thumb_dirs.append(stage / zd_name)
                _record(zpcat.name, "supports", zst_cat); _record(zsp.name, "supports", zst_sp)

        # 安装新库文件与缩略图目录
        libs_dir.mkdir(parents=True, exist_ok=True)
        for sf in staged_files:
            shutil.copy2(sf, libs_dir / sf.name)
        for tdir in staged_thumb_dirs:
            if not tdir.is_dir():
                continue
            dst_tdir = libs_dir / tdir.name
            if dst_tdir.exists():
                shutil.rmtree(dst_tdir)
            shutil.copytree(tdir, dst_tdir)

        # 全量重建时清理已废弃的旧库文件与缩略图目录（均已备份至 backup_dir）
        if not only:
            for old_f in OBSOLETE_LIB_FILES:
                p = libs_dir / old_f
                if p.is_file():
                    p.unlink()
                    report["obsolete_removed"].append(old_f)
            for old_d in OBSOLETE_THUMB_DIRS:
                d = libs_dir / old_d
                if d.is_dir():
                    shutil.rmtree(d)
                    report["obsolete_removed"].append(old_d + "/")

        for mname in STALE_MANIFEST_FILES:
            mp = libs_dir / mname
            if mp.is_file():
                mp.unlink()
                report["stale_manifests_removed"].append(mname)

    report["missing_thumbnail_sources"] = missing_thumbs
    report["status"] = "applied"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild P3dPyPad catalog/spec libraries in pyscripts/_libs.")
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    parser.add_argument("--plant", type=Path, default=Path("C:/AutoCAD Plant 3D 2026 Content"))
    parser.add_argument("--libs", type=Path, default=None)
    parser.add_argument("--scripts", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None)
    parser.add_argument(
        "--only",
        nargs="+",
        choices=["gb", "asme", "specialty", "pe", "youli", "frp", "shxi", "cabletray", "supports"],
        default=None,
    )
    parser.add_argument("--apply", action="store_true")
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
            f"  {fname:36s} rows={target.get('rows', 0):5d}  "
            f"families={target.get('families', 0):3d}  "
            f"fasteners={target.get('fastener_rows', 0):4d}  "
            f"thumbs={target.get('thumbnails', 0):4d}"
        )
    if report["obsolete_removed"]:
        print("Removed obsolete (backed up):", ", ".join(report["obsolete_removed"]))
    if report["missing_thumbnail_sources"]:
        print(f"Warnings: {len(report['missing_thumbnail_sources'])} missing source PNG(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
