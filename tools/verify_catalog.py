#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3dPyPad 自定义脚本与目录质量门禁（Workstream B / Phase 2 增强）。

检查项目（全部 9 项）：
  1. 脚本与 CSV 一一配对（仅检查 pyscripts/custom_scripts/**）
  2. CSV 表头 Schema（要求 PartNumber 首列与 DataSource 列）、无 UTF-8 BOM、无重复列、无空行、单行表显式白名单
  3. 尺寸合理性（D>0、D_FL>=D、L>0、t>0、OD>ID，自动豁免 PL/SO 套焊法兰配合间隙）与同系列 DN 单调性
  4. CATALOG_INDEX.csv 与磁盘脚本完全一致（行数/ScriptFile/CatalogCSV/Plant3DGroup/Ports/SpecRows）
  5. 装饰器连续性（@activate/@group/@param/@enum 与 def 之间不得有空行）
  6. FirstPortEndtypes 端型编码白名单
  7. 端口数与 setPoint 调用数一致（兼容循环注册）；setLinearDimension 必须声明 Ask4Dist=True
  8. CSV 首行规格值与入口函数签名默认值一致（容差 1e-6，--strict-defaults 时升级为阻断错误）
  9. 白名单内单行非标设备 CSV 的 DataSource 必须标注"工程参考（单规格）"

用法：
  python tools/verify_catalog.py [--root pyscripts/custom_scripts] [--strict] [--strict-defaults]
"""
import argparse
import ast
import csv
import glob
import os
import re
import sys

VALID_ENDCODES = {
    "FL", "BV", "SW", "THD", "THDM", "THDF", "WF", "LUG", "EF",
    "PL", "CL", "GRV", "LAP", "FLG", "TC", "NONE", "Undefined_ET", "",
}
VALID_FIRST_COLS = {"PartNumber"}
SLIP_ON_FLANGES = {"FLANGE_PL_HGT20592", "FLANGE_SO_HGT20592", "FLANGE_LOOSE_PL_GBT9121"}

# 显式单行 CSV 白名单：非标设备和只有脚本默认尺寸、未入库的参考模型
SINGLE_ROW_WHITELIST = {
    "13_GF_Hershey/GF_BallValve_Pneumatic_PPA",  # No matching source catalog record.
    "06_equipment/EQUIPMENT_VERTICAL_VESSEL",
    "06_equipment/EQ_AGITATOR",
    "06_equipment/EQ_AIR_COOLER_FIN",
    "06_equipment/EQ_CENTRIFUGE_DECANTER",
    "06_equipment/EQ_CHILLER_SCREW_SKID",
    "06_equipment/EQ_COMPRESSOR_RECIP",
    "06_equipment/EQ_COMPRESSOR_SKID",
    "06_equipment/EQ_CYCLONE_SEPARATOR",
    "06_equipment/EQ_DOUBLE_PIPE_HX",
    "06_equipment/EQ_FILTER_BAG_VESSEL",
    "06_equipment/EQ_FILTER_PRESS_PLATE",
    "06_equipment/EQ_FIRED_HEATER",
    "06_equipment/EQ_HEAD_LIBRARY",
    "06_equipment/EQ_HEAT_EXCHANGER_AES",
    "06_equipment/EQ_HEAT_EXCHANGER_BEM",
    "06_equipment/EQ_HEAT_EXCHANGER_BES",
    "06_equipment/EQ_HEAT_EXCHANGER_BEU",
    "06_equipment/EQ_HORIZONTAL_VESSEL",
    "06_equipment/EQ_KETTLE_REBOILER_BKU",
    "06_equipment/EQ_MANHOLE_HGT21515",
    "06_equipment/EQ_MIST_ELIMINATOR",
    "06_equipment/EQ_MIXING_TANK_OPEN",
    "06_equipment/EQ_PHE_FRAME",
    "06_equipment/EQ_PUMP_CENTRIFUGAL_H",
    "06_equipment/EQ_PUMP_INLINE_V",
    "06_equipment/EQ_PUMP_METERING",
    "06_equipment/EQ_PUMP_MULTISTAGE",
    "06_equipment/EQ_REACTOR_AGITATED",
    "06_equipment/EQ_SPHERICAL_TANK",
    "06_equipment/EQ_SPIRAL_PLATE_HX",
    "06_equipment/EQ_STORAGE_TANK_ATM",
    "06_equipment/EQ_STORAGE_TANK_CONE",
    "06_equipment/EQ_SUPPORT_LEG",
    "06_equipment/EQ_SUPPORT_SADDLE_LUG",
    "06_equipment/EQ_TANK_STAIR_PLATFORM",
    "06_equipment/EQ_TOWER_COLUMN",
    "06_equipment/EQ_TOWER_TRAY",
    "06_equipment/EQ_VERT_EXCHANGER",
    "06_equipment/EQ_VESSEL_JACKETED_V",
    "07_specialty/SPEC_TRACING_MANIFOLD",
    "07_specialty/SPEC_TRACING_MANIFOLD_6BR",
    "07_specialty/SPEC_TRACING_MANIFOLD_10BR",
    "07_specialty/SPEC_TRACING_MANIFOLD_12BR",
    "13_GF_Hershey/GF_Branch_Saddle",
}


def parse_def_defaults(text, func_name):
    tree = ast.parse(text)
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == func_name), None)
    if fn is None:
        fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef)), None)
    if fn is None:
        return {}
    args = fn.args.args
    defs = fn.args.defaults
    offset = len(args) - len(defs)
    out = {}
    for idx, dnode in enumerate(defs):
        pname = args[offset + idx].arg
        try:
            val = ast.literal_eval(dnode)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                out[pname] = float(val)
        except Exception:
            pass
    return out


def _series_key(row_dict):
    pn = (row_dict.get("PartNumber") or "").strip()
    m = re.match(r"^([A-Za-z0-9_-]+?)-DN\d+", pn)
    prefix = m.group(1) if m else ""
    return (
        prefix,
        (row_dict.get("PressureClass") or "").strip(),
        (row_dict.get("Schedule") or "").strip(),
        (row_dict.get("Facing") or "").strip(),
        (row_dict.get("EndType") or "").strip(),
    )


def verify_catalog(root_dir, strict_defaults=False):
    root = os.path.abspath(root_dir)
    errors = []
    warnings = []

    py_files = sorted(glob.glob(os.path.join(root, "*", "*.py")))
    # 子目录中的 CATALOG_INDEX.csv 是各独立库自带的元数据索引，不属于构件规格表，不参与一一配对
    csv_files = sorted(p for p in glob.glob(os.path.join(root, "*", "*.csv"))
                       if os.path.basename(p) != "CATALOG_INDEX.csv")
    py_stems = {os.path.relpath(p, root)[:-3] for p in py_files}
    csv_stems = {os.path.relpath(p, root)[:-4] for p in csv_files}

    # 1. 一一配对
    for only_py in sorted(py_stems - csv_stems):
        errors.append(f"[1-配对] 缺少配套 CSV: {only_py}.py")
    for only_csv in sorted(csv_stems - py_stems):
        errors.append(f"[1-配对] 缺少配套脚本: {only_csv}.csv")

    script_meta = {}
    bom_count = 0
    dec_gap_count = 0
    default_mismatch_count = 0
    single_row_whitelisted_count = 0

    for sp in py_files:
        rel = os.path.relpath(sp, root)[:-3]
        cat, stem = rel.split(os.sep, 1)
        rel_posix = f"{cat}/{stem}"
        with open(sp, "r", encoding="utf-8") as _f:
            text = _f.read()

        # 5. 装饰器链无空行
        if re.search(r'\)\r?\n(?:[ \t]*\r?\n)+(@(?:activate|group|param|enum)\(|def\s+)', text):
            dec_gap_count += 1
            errors.append(f"[5-装饰器断链] {rel_posix}.py 装饰器与 def 之间存在空行")

        # 6. EndCode 白名单
        m_et = re.search(r'FirstPortEndtypes\s*=\s*["\']([^"\']*)["\']', text)
        if m_et:
            et = m_et.group(1).strip()
            if et not in VALID_ENDCODES:
                errors.append(f"[6-EndCode] {rel_posix}.py 使用非白名单端型编码: {et}")

        # 7. 端口数与 setPoint 一致；setLinearDimension 必须有 Ask4Dist=True；类别×端口契约与冗余圆管禁令
        m_grp = re.search(r'Group\s*=\s*["\']([^"\']+)["\']', text)
        m_ports_str = re.search(r'Ports\s*=\s*["\'](\d+)["\']', text)
        m_ports_int = re.search(r'Ports\s*=\s*(\d+)(?=[,\s\)])', text)
        m_ports = m_ports_str or m_ports_int
        ports_decl = int(m_ports.group(1)) if m_ports else 0
        if m_ports_int and not m_ports_str:
            errors.append(f"[7-Ports类型] {rel_posix}.py Ports={ports_decl} 必须为字符串 Ports=\"{ports_decl}\"")
        sp_calls = len(re.findall(r'\.setPoint\s*\(', text))
        has_loop_sp = ("for " in text and ".setPoint(" in text)
        if ports_decl != sp_calls and not has_loop_sp:
            errors.append(f"[7-端口数] {rel_posix}.py 声明 Ports={ports_decl}，实际 setPoint={sp_calls}")
        grp_val = m_grp.group(1) if m_grp else ""
        stem_up = stem.upper()
        if grp_val == "Pipe" and not stem_up.startswith("CT_STRAIGHT") and not any(k in text for k in ("D_FL", "FL_OD", "N_BOLT", "C_FL")):
            errors.append(f'[7-Pipe冗余脚本] {rel_posix}.py 常规圆形直管禁止声明 Group="Pipe"（请改用原生 CPP）')
        elif grp_val == "Valve" and ports_decl < 2:
            errors.append(f'[7-类别契约] {rel_posix}.py 单端口元件禁止声明 Group="Valve"（易触发找不到符号，请改用 Group="Cap"）')
        elif grp_val == "Support" and ports_decl != 1:
            errors.append(f'[7-类别契约] {rel_posix}.py Support 必须声明 Ports="1"（实际 {ports_decl}）')
        elif grp_val == "Cap" and ports_decl != 1 and not stem_up.startswith("STUB_END"):
            errors.append(f'[7-类别契约] {rel_posix}.py Cap 必须声明 Ports="1"（实际 {ports_decl}）')
        elif grp_val == "Blind" and (ports_decl not in (1, 2) or (ports_decl == 2 and not any(k in stem_up for k in ("FIGURE8", "PADDLE", "SPECTACLE")))):
            errors.append(f'[7-类别契约] {rel_posix}.py Blind 端口数不符合契约（实际 {ports_decl}）')
        elif grp_val == "Tee" and ports_decl != 3 and not (ports_decl == 2 and (stem_up.startswith("OLET_") or stem_up.startswith("BOSS_WELD_"))):
            errors.append(f'[7-类别契约] {rel_posix}.py Tee 必须声明 Ports="3"（实际 {ports_decl}）')
        elif grp_val == "Cross" and ports_decl != 4:
            errors.append(f'[7-类别契约] {rel_posix}.py Cross 必须声明 Ports="4"（实际 {ports_decl}）')

        ld_params = sorted(set(re.findall(r'setLinearDimension\s*\(\s*[\'"]([^\'"]+)[\'"]', text)))
        if ld_params and "Ask4Dist=True" not in text:
            errors.append(f"[7-Ask4Dist] {rel_posix}.py 调用 setLinearDimension({ld_params}) 但未声明 Ask4Dist=True")

        # 2 & 3 & 8 & 9: CSV 校验
        cp = sp[:-3] + ".csv"
        spec_rows = 0
        if os.path.isfile(cp):
            with open(cp, "rb") as _f:
                raw_bytes = _f.read()
            if raw_bytes.startswith(b"\xef\xbb\xbf"):
                bom_count += 1
                errors.append(f"[2-BOM] {rel_posix}.csv 包含 UTF-8 BOM")
            lines_raw = raw_bytes.decode("utf-8", errors="replace").splitlines()
            non_empty = [l for l in lines_raw if l.strip()]
            if len(non_empty) != len(lines_raw):
                warnings.append(f"[2-空行] {rel_posix}.csv 存在尾随或中间空行")
            rows = list(csv.reader(non_empty))
            if not rows:
                errors.append(f"[2-空表] {rel_posix}.csv 为空文件")
            else:
                header = [h.strip() for h in rows[0]]
                if not header or header[0] not in VALID_FIRST_COLS:
                    errors.append(f"[2-Schema] {rel_posix}.csv 首列非法(须为 PartNumber): {header[0] if header else '<empty>'}")
                if "DataSource" not in header:
                    errors.append(f"[2-Schema] {rel_posix}.csv 缺少 DataSource 列")
                if len(set(header)) != len(header):
                    errors.append(f"[2-重复列] {rel_posix}.csv 表头存在重复列: {header}")
                data_rows = rows[1:]
                spec_rows = len(data_rows)
                if spec_rows == 0:
                    errors.append(f"[2-无数据] {rel_posix}.csv 无任何规格行")
                elif spec_rows == 1:
                    if rel_posix not in SINGLE_ROW_WHITELIST:
                        errors.append(f"[2-单行表] {rel_posix}.csv 仅有 1 行且不在非标单行白名单中")
                    else:
                        single_row_whitelisted_count += 1
                        if "DataSource" in header:
                            ds_idx = header.index("DataSource")
                            ds_val = data_rows[0][ds_idx].strip() if ds_idx < len(data_rows[0]) else ""
                            if "工程参考（单规格）" not in ds_val:
                                errors.append(f"[9-单行标注] {rel_posix}.csv DataSource 须包含 '工程参考（单规格）'，实际为: {ds_val}")

                # 3. 尺寸合理性与同系列 DN 单调性 + 缺失 DN 阻断检查
                col_idx = {h: i for i, h in enumerate(header)}
                if cat not in ("05_supports", "06_equipment") and grp_val not in ("Support", "Equipment"):
                    dn_hdr = next((c for c in ("NominalDiameter", "DN", "DN1") if c in col_idx), None)
                    if dn_hdr is None:
                        errors.append(f"[3-缺失DN] {rel_posix}.csv 缺少 DN / NominalDiameter 列")
                    else:
                        bad_dn_cnt = 0
                        for r in data_rows:
                            raw_dn = r[col_idx[dn_hdr]].strip() if col_idx[dn_hdr] < len(r) else ""
                            m_num = re.match(r"^[+-]?\d+(?:\.\d+)?", raw_dn)
                            if not m_num or float(m_num.group(0)) <= 0:
                                bad_dn_cnt += 1
                        if bad_dn_cnt:
                            errors.append(f"[3-缺失DN] {rel_posix}.csv 有 {bad_dn_cnt} 行 {dn_hdr} 为空或 <= 0")
                prev_dn_by_series = {}
                for rnum, r in enumerate(data_rows, 2):
                    def get_f(cname):
                        if cname not in col_idx or col_idx[cname] >= len(r):
                            return None
                        v = r[col_idx[cname]].strip()
                        if not v:
                            return None
                        try:
                            return float(v)
                        except ValueError:
                            return None

                    d_val = get_f("D")
                    if d_val is not None and d_val <= 0:
                        errors.append(f"[3-尺寸] {rel_posix}.csv L{rnum} D={d_val} <= 0")
                    d_fl = get_f("D_FL")
                    if d_val is not None and d_fl is not None and d_fl < d_val:
                        errors.append(f"[3-尺寸倒挂] {rel_posix}.csv L{rnum} D_FL({d_fl}) < D({d_val})")
                    b_id = get_f("B_ID")
                    if d_val is not None and b_id is not None and stem not in SLIP_ON_FLANGES and b_id >= d_val:
                        errors.append(f"[3-尺寸倒挂] {rel_posix}.csv L{rnum} B_ID({b_id}) >= D({d_val})")
                    for lcol in ("L_FACE", "L_TOT", "L_SE"):
                        lv = get_f(lcol)
                        if lv is not None and lv <= 0:
                            errors.append(f"[3-尺寸] {rel_posix}.csv L{rnum} {lcol}={lv} <= 0")

                    # 同系列 DN 单调性（忽略首行代表规格，对 rows[1:] 同压力/壁厚/系列内要求 DN 单调不减）
                    if rnum >= 3 and "DN" in col_idx:
                        dn_val = get_f("DN")
                        if dn_val is not None:
                            row_dict = {header[i]: (r[i] if i < len(r) else "") for i in range(len(header))}
                            skey = _series_key(row_dict)
                            if skey in prev_dn_by_series and dn_val < prev_dn_by_series[skey]:
                                errors.append(
                                    f"[3-DN非单调] {rel_posix}.csv L{rnum} 同系列 {skey} DN={dn_val} < 前行 {prev_dn_by_series[skey]}"
                                )
                            prev_dn_by_series[skey] = dn_val

                # 8. 首行与函数签名默认值一致（容差 1e-6）
                if data_rows:
                    defs = parse_def_defaults(text, stem)
                    row1 = data_rows[0]
                    diffs = []
                    for pname, dval in defs.items():
                        if pname in col_idx and col_idx[pname] < len(row1):
                            try:
                                cval = float(row1[col_idx[pname]].strip())
                                if abs(cval - dval) > 1e-6:
                                    diffs.append(f"{pname}:def={dval}/csv={cval}")
                            except ValueError:
                                pass
                    if diffs:
                        default_mismatch_count += 1
                        msg = f"[8-首行默认值] {rel_posix} 不一致: {', '.join(diffs[:4])}"
                        if strict_defaults:
                            errors.append(msg)
                        else:
                            warnings.append(msg)

        script_meta[rel_posix] = {
            "group": m_grp.group(1) if m_grp else "",
            "ports": ports_decl,
            "spec_rows": spec_rows,
        }

    # 4. CATALOG_INDEX.csv 校验
    idx_path = os.path.join(root, "CATALOG_INDEX.csv")
    if not os.path.isfile(idx_path):
        errors.append("[4-索引] 缺少 CATALOG_INDEX.csv")
    else:
        with open(idx_path, "rb") as _f:
            raw_idx = _f.read()
        if raw_idx.startswith(b"\xef\xbb\xbf"):
            errors.append("[4-索引] CATALOG_INDEX.csv 包含 UTF-8 BOM")
        with open(idx_path, "r", encoding="utf-8", newline="") as f:
            idx_rows = list(csv.DictReader(f))
        if len(idx_rows) != len(py_files):
            errors.append(f"[4-索引] CATALOG_INDEX.csv 行数({len(idx_rows)}) != 磁盘脚本数({len(py_files)})")
        seen_codes = set()
        for row in idx_rows:
            sf = row.get("ScriptFile", "").strip()
            cf = row.get("CatalogCSV", "").strip()
            rel_key = sf[:-3] if sf.endswith(".py") else sf
            seen_codes.add(rel_key)
            if not os.path.isfile(os.path.join(root, sf)):
                errors.append(f"[4-索引] ScriptFile 不存在: {sf}")
            if not os.path.isfile(os.path.join(root, cf)):
                errors.append(f"[4-索引] CatalogCSV 不存在: {cf}")
            if rel_key in script_meta:
                meta = script_meta[rel_key]
                if row.get("Plant3DGroup", "").strip() != meta["group"]:
                    errors.append(f"[4-索引Group] {rel_key}: index={row.get('Plant3DGroup')} != @activate={meta['group']}")
                if str(meta["ports"]) != row.get("Ports", "").strip():
                    errors.append(f"[4-索引Ports] {rel_key}: index={row.get('Ports')} != @activate={meta['ports']}")
                if str(meta["spec_rows"]) != row.get("SpecRows", "").strip():
                    errors.append(f"[4-索引SpecRows] {rel_key}: index={row.get('SpecRows')} != csv={meta['spec_rows']}")
        missing_in_idx = sorted(set(script_meta.keys()) - seen_codes)
        for m in missing_in_idx:
            errors.append(f"[4-索引漏登] {m} 未登记至 CATALOG_INDEX.csv")

    return {
        "py_count": len(py_files),
        "csv_count": len(csv_files),
        "bom_count": bom_count,
        "dec_gap_count": dec_gap_count,
        "default_mismatch_count": default_mismatch_count,
        "single_row_whitelisted_count": single_row_whitelisted_count,
        "errors": errors,
        "warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(description="P3dPyPad 自定义脚本目录质量门禁")
    parser.add_argument("--root", default="pyscripts/custom_scripts", help="自定义脚本根目录")
    parser.add_argument("--strict", action="store_true", help="存在任意门禁错误时返回非 0 退出码")
    parser.add_argument("--strict-defaults", action="store_true", help="将第 8 项首行默认值不一致也视为阻断错误")
    args = parser.parse_args()

    res = verify_catalog(args.root, strict_defaults=args.strict_defaults)
    errors = res["errors"]
    warnings = res["warnings"]

    print("=== P3dPyPad verify_catalog.py 门禁结果 ===")
    print(
        f"脚本总数: {res['py_count']} | CSV 总数: {res['csv_count']} | BOM 数: {res['bom_count']} | "
        f"装饰器断链: {res['dec_gap_count']} | 单行白名单命中: {res['single_row_whitelisted_count']}/{len(SINGLE_ROW_WHITELIST)}"
    )
    print(
        f"门禁错误(Errors): {len(errors)} | 告警(Warnings, 含首行默认值差异 {res['default_mismatch_count']} 处): {len(warnings)}"
    )
    for e in errors[:50]:
        print("  ERROR:", e)
    if len(errors) > 50:
        print(f"  ... 共 {len(errors)} 条错误")
    for w in warnings[:10]:
        print("  WARN:", w)
    if len(warnings) > 10:
        print(f"  ... 共 {len(warnings)} 条告警")

    if args.strict and errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
