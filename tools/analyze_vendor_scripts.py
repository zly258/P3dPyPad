# -*- coding: utf-8 -*-
"""分析 Plant 3D 原厂 variants.zip 里的全部脚本，区分「可放置构件」与「建模辅助模块」，
并给构件生成中文名称。

判定依据（不靠文件名猜）：
  * 构件：模块级使用了 ``@activate`` 装饰器（有 ``activate`` 出现在模块 co_names），
    并且在原厂 metadata 里存在同名参数 XML——即 Plant 3D 能在"规格编辑器"里
    摆放的构件。
  * 辅助模块：没有 ``@activate``，只提供几何基元（primitiv）、参数换算
    （var_util / *_util）、公共函数（var_basic）等，被构件 import。

输出：
  * 构件清单 CSV：构件名 / 中文名 / 分类 / Plant3D 分组 / 脚本路径 / 参数数 / 图片
  * 辅助模块 CSV：模块路径 / 所在目录 / 提供的主要函数名
  * 汇总 Markdown：三类脚本的数量与说明
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from plant3d_manifold.decompiler_py311 import _load_code311  # noqa: E402

# Plant 3D 构件家族前缀 → 中文
FAMILY_CN = {
    "CPV": "阀门",
    "CPB": "弯头",
    "CPT": "三通",
    "CPC": "十字接头",
    "CPM": "多通接头",
    "CPR": "异径管",
    "CPO": "接管",
    "CPL": "短管/套管",
    "CPF": "法兰",
    "CPG": "垫片",
    "CPS": "支吊架",
    "CPSA": "支吊架-A型",
    "CPSO": "支吊架-O型",
    "CPSR": "支吊架-R型",
    "CPSY": "支吊架-Y型",
    "CPSI": "支吊架-I型",
    "CPW": "焊接弯管件",
    "CPP": "直管",
    "CPX": "方形风管",
    "CPD": "设备",
    "CPE": "弯管",
    "CPJ": "仪表",
    "CPZ": "杂项",
}

# ScriptGroup.xml 里的分组英文 → 中文
GROUP_CN = {
    "Valve": "阀门",
    "ValveBody": "阀体",
    "ValveActuator": "阀门执行机构",
    "InlineInstrument": "直连仪表",
    "Elbow": "弯头",
    "BentNozzle": "弯接管",
    "VentNozzle": "放空接管",
    "Nozzle": "接管",
    "StraightNozzle": "直接管",
    "Cross": "十字接头",
    "CrossSideOutlet": "十字侧出口",
    "Tee": "三通",
    "TeeSideOutlet": "三通侧出口",
    "TeeCrossover": "三通交叉",
    "Lateral": "斜三通",
    "Wye": "斜接三通",
    "Trap": "存水弯",
    "Coupling": "管接头",
    "Sleeve": "套管",
    "Adapter": "变径接头",
    "Plug": "堵头",
    "Nipple": "短管螺纹接头",
    "Reducer": "异径管",
    "Swage": "锻制异径管",
    "Olet": "支管接头",
    "MultiPort": "多通接头",
    "Strainer": "过滤器",
    "BasketStrainer": "篮式过滤器",
    "AngleStrainer": "角式过滤器",
    "Flange": "法兰",
    "BlindFlange": "盲板法兰",
    "Endcap": "管帽",
    "Cap": "封盖",
    "Gasket": "垫片",
    "StubEnd": "活接头",
    "BackingRing": "法兰背环",
    "Clamp": "管夹",
    "BleedRing": "放料环",
    "BlindDisk": "盲板",
    "OrificePlate": "孔板",
    "SpacerDisk": "隔板",
    "SpectacleBlind": "spectacle 盲板",
    "Collar": "管箍",
    "PipeBend": "管道弯头",
    "Fasteners": "紧固件",
    "Gland": "填料函",
    "ReinforcementRing": "加强环",
    "Support": "支吊架",
    "SquareConduit": "方形风管",
    "Crossover": "交叉管",
    "ElbowSideOutlet": "三通弯头侧出口",
    "VerticalSupport": "立柱支吊架",
    "TrapezeBar": "横担",
    "DummyLeg": "假腿",
    "Equipment": "设备",
    "Instrument": "仪表",
    "Pipe": "管道",
    "Ignore": "未分类",
}

# 前缀兜底（无分组信息的旧脚本）
PREFIX_FALLBACK = {
    "CSQ": "方形风管支吊架",
    "CSG": "支吊架",
    "CSH": "支吊架",
    "CSR": "支吊架",
    "CSY": "支吊架",
    "CSI": "支吊架",
    "CAP": "设备",
    "CPV": "阀门",
}


def group_cn(group: str) -> str:
    """把 Plant3D 分组串（逗号分隔的英文）翻成中文。"""
    if not group:
        return ""
    parts = []
    for token in group.split(","):
        token = token.strip()
        if not token:
            continue
        parts.append(GROUP_CN.get(token, token))
    return "/".join(parts)


def build_prefix_map(rows, field_prefix="构件名称"):
    """从 A 级构件数据里自动推导「名称前缀 → Plant3D 分组」的主映射。

    Plant3D 的构件家族前缀（CPV/CPB/CPT…）并不与中文类别一一对应，
    例如 ``cpx*`` 是方形风管而 ``cpm*`` 是存水弯/多通接头，所以中文名以
    原厂 ScriptGroup 分组为准，前缀只作为归并依据。
    """
    counts = {}
    for row in rows:
        prefix = row[field_prefix][:4].lower()
        group = row["Plant3D分组"]
        if not group:
            continue
        counts.setdefault(prefix, Counter())[group] += 1
    return {p: c.most_common(1)[0][0] for p, c in counts.items()}


def family_of(stem: str, prefix_map=None) -> str:
    """构件家族中文名：优先按前缀推导的分组，其次用内置前缀表。"""
    if prefix_map:
        group = prefix_map.get(stem[:4].lower())
        if group:
            return group_cn(group)
    upper = stem.upper()
    for length in (4, 3):
        head = upper[:length]
        if head in FAMILY_CN:
            return FAMILY_CN[head]
        if head in PREFIX_FALLBACK:
            return PREFIX_FALLBACK[head]
    return "其他"


def load_script_groups(path: str) -> dict:
    groups = {}
    if not path or not os.path.isfile(path):
        return groups
    root = ET.parse(path).getroot()
    for node in root.iter("ScriptGroup"):
        name = (node.findtext("ScriptName") or "").strip()
        group = (node.findtext("Group") or "").strip()
        if name:
            groups.setdefault(name.lower(), group)
    return groups


def load_metadata_index(metadata_root: str) -> dict:
    """metadata/varmain/**/<name>.xml → 参数清单。"""
    index = {}
    if not metadata_root or not os.path.isdir(metadata_root):
        return index
    for dirpath, _dirs, files in os.walk(metadata_root):
        for name in files:
            if not name.lower().endswith(".xml"):
                continue
            stem = name[:-4]
            path = os.path.join(dirpath, name)
            params = []
            try:
                root = ET.parse(path).getroot()
            except ET.ParseError:
                continue
            for node in root.iter():
                if node.tag.endswith("Parameter") or node.tag == "Parameter":
                    pname = node.get("Name") or node.get("name") or ""
                    if pname:
                        params.append(pname)
            index[stem.lower()] = {
                "xml": path,
                "params": params,
            }
    return index


def scan_zip(variants_zip: str):
    """扫描全部 .pyc，返回构件列表与辅助模块列表。"""
    from plant3d_manifold.decompiler_py311 import _iter_instrs

    components = []
    helpers = []
    with zipfile.ZipFile(variants_zip) as zf:
        for entry in sorted(zf.namelist()):
            if not entry.endswith(".pyc"):
                continue
            try:
                _version, opc, co = _load_code311(zf.read(entry))
            except Exception as exc:  # noqa: BLE001
                helpers.append({"pyc": entry, "error": str(exc), "funcs": []})
                continue
            funcs = [
                const.co_name
                for const in co.co_consts
                if hasattr(const, "co_code")
            ]
            record = {
                "pyc": entry,
                "stem": os.path.basename(entry)[:-4],
                "funcs": funcs,
            }
            if "activate" in co.co_names:
                components.append(record)
            else:
                helpers.append(record)
    return components, helpers


def helper_role(pyc: str) -> str:
    """给辅助模块标注角色。"""
    name = os.path.basename(pyc)[:-4].lower()
    if name.endswith("_util"):
        return "参数换算工具"
    if name in ("primitiv", "primitives"):
        return "几何基元库"
    if name in ("var_basic", "var_util"):
        return "公共定义/换算"
    if name in ("custom", "dummy_var", "eqfactory"):
        return "框架辅助"
    if name in ("arc", "blind", "cap", "coupling", "cross", "crossover", "cylinderstack",
                "div", "filter", "flange", "gasket", "instruments", "miscellaneous",
                "multiport", "offset", "pipe", "pump", "reducer", "squareconduits",
                "supports", "tee", "valve"):
        return "构件族入口"
    return "业务实现模块"


def component_tier(rec: dict, metadata: dict) -> str:
    """构件分级：
    A 目录构件 = 原厂 metadata 有参数 XML，Plant 3D 规格编辑器里能摆放；
    B 内部/遗留构件 = 同样带 @activate，但没进目录（旧代阀门族、设备脚本等）。
    """
    if rec["stem"].lower() in metadata:
        return "A 目录构件"
    return "B 内部/遗留构件"


def main() -> int:
    ap = argparse.ArgumentParser(description="Analyze vendor scripts: components vs helpers")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--out", required=True, help="output directory")
    args = ap.parse_args()

    groups = load_script_groups(args.script_group_xml)
    metadata = load_metadata_index(args.metadata_root)

    components, helpers = scan_zip(args.variants_zip)
    print("scanned: components=%d helpers=%d" % (len(components), len(helpers)))

    os.makedirs(args.out, exist_ok=True)
    # 先跑一遍 A 级构件，拿到「前缀 → 分组」主映射，再回填所有脚本的中文名
    prefix_map = {}
    for rec in components:
        if rec["stem"].lower() in metadata:
            group = groups.get(rec["stem"].lower(), "")
            if group:
                prefix_map.setdefault(rec["stem"][:4].lower(), Counter())[group] += 1
    prefix_map = {p: c.most_common(1)[0][0] for p, c in prefix_map.items()}

    comp_rows = []
    tier_counts = {}
    tier_by_family = {}
    for rec in components:
        stem = rec["stem"]
        meta = metadata.get(stem.lower())
        group = groups.get(stem.lower(), "")
        tier = component_tier(rec, metadata)
        family = family_of(stem, prefix_map)
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
        tier_by_family.setdefault((tier, family), 0)
        tier_by_family[(tier, family)] += 1
        cn = family
        gcn = group_cn(group)
        if gcn and gcn != cn:
            cn = "%s（%s）" % (family, gcn)
        comp_rows.append(
            {
                "构件名称": stem,
                "中文名称": cn,
                "分级": tier,
                "Plant3D分组": group,
                "分组中文": group_cn(group),
                "参数个数": len(meta["params"]) if meta else 0,
                "有参数元数据": "是" if meta else "否",
                "所在目录": rec["pyc"].split("/")[1] if "/" in rec["pyc"] else "",
                "顶层函数": ";".join(rec["funcs"]),
                "原厂字节码": rec["pyc"],
            }
        )
    comp_rows.sort(key=lambda r: (r["中文名称"], r["构件名称"].lower()))

    comp_csv = os.path.join(args.out, "原厂构件分类表.csv")
    with open(comp_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(comp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(comp_rows)

    helper_rows = []
    for rec in helpers:
        parts = rec["pyc"].split("/")
        helper_rows.append(
            {
                "模块路径": rec["pyc"],
                "所属目录": parts[1] if len(parts) > 2 else "(顶层)",
                "角色": helper_role(rec["pyc"]),
                "主要函数": ";".join(rec["funcs"][:8]),
                "错误": rec.get("error", ""),
            }
        )
    helper_rows.sort(key=lambda r: r["模块路径"])
    helper_csv = os.path.join(args.out, "原厂辅助模块表.csv")
    with open(helper_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(helper_rows[0].keys()))
        writer.writeheader()
        writer.writerows(helper_rows)

    print("components -> %s (%d)" % (comp_csv, len(comp_rows)))
    print("helpers    -> %s (%d)" % (helper_csv, len(helper_rows)))

    role_counts = {}
    for row in helper_rows:
        role_counts[row["角色"]] = role_counts.get(row["角色"], 0) + 1

    # 中文名统计表（按中文名 + 分级 + Plant3D 分组聚合）
    cn_counts = {}
    for row in comp_rows:
        key = (row["分级"], row["中文名称"], row["Plant3D分组"])
        cn_counts[key] = cn_counts.get(key, 0) + 1
    cn_csv = os.path.join(args.out, "中文名统计表.csv")
    with open(cn_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["分级", "中文名称", "Plant3D分组", "数量"])
        for (tier, cn, group), count in sorted(cn_counts.items(), key=lambda kv: (-kv[1], kv[0])):
            writer.writerow([tier, cn, group, count])
    print("cn stats  -> %s" % cn_csv)

    summary = os.path.join(args.out, "脚本构成分析.md")
    with open(summary, "w", encoding="utf-8") as fp:
        fp.write("# Plant 3D 原厂脚本构成分析\n\n")
        fp.write("来源：`%s`（%d 个 .pyc）\n\n" % (args.variants_zip, len(components) + len(helpers)))
        fp.write("## 一、三类脚本\n\n")
        fp.write("| 分级 | 含义 | 数量 |\n|---|---|---:|\n")
        fp.write("| A 目录构件 | 原厂 metadata 有参数 XML，Plant 3D 规格编辑器里可直接摆放 | %d |\n"
                 % tier_counts.get("A 目录构件", 0))
        fp.write("| B 内部/遗留构件 | 同样带 `@activate`，但没进目录（旧代阀门族、旧设备脚本等） | %d |\n"
                 % tier_counts.get("B 内部/遗留构件", 0))
        fp.write("| C 建模辅助模块 | 没有 `@activate`，只提供几何基元/参数换算/公共函数 | %d |\n"
                 % len(helper_rows))
        fp.write("| **合计** | | **%d** |\n\n" % (len(components) + len(helper_rows)))
        fp.write("## 二、按家族拆分\n\n")
        fp.write("| 分级 | 家族（中文） | 数量 |\n|---|---|---:|\n")
        for (tier, family), count in sorted(tier_by_family.items(), key=lambda kv: (-kv[1], kv[0])):
            fp.write("| %s | %s | %d |\n" % (tier, family, count))
        fp.write("\n## 三、辅助模块角色\n\n")
        fp.write("| 角色 | 数量 |\n|---|---:|\n")
        for role, count in sorted(role_counts.items(), key=lambda kv: -kv[1]):
            fp.write("| %s | %d |\n" % (role, count))
        fp.write("\n## 四、A 目录构件的分类统计\n\n")
        cat_counts = {}
        for row in comp_rows:
            if row["分级"] != "A 目录构件":
                continue
            key = (row["中文名称"], row["Plant3D分组"])
            cat_counts[key] = cat_counts.get(key, 0) + 1
        fp.write("| 中文名称 | Plant3D 分组 | 数量 |\n|---|---|---:|\n")
        for (cn, group), count in sorted(cat_counts.items(), key=lambda kv: -kv[1]):
            fp.write("| %s | %s | %d |\n" % (cn, group, count))
    print("summary    -> %s" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
