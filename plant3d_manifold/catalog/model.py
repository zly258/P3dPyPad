# -*- coding: utf-8 -*-
"""从脚本和同名 CSV 整理出一条可写入元件库的族。

同时支持：
- 从同名 `.csv` 读取多规格尺寸表
- 当指定 `auto_generate_sizes=True`（或调用 `ensure_script_csv`）时，自动根据脚本
  `def` 函数签名默认值与标准管径系列生成预设规格行与 `.csv` 文件。
"""
import io
import os
import re
import uuid

_NS = uuid.UUID("8f3e2a1c-6b4d-4e7f-9a0b-1c2d3e4f5061")

_OD_TO_DN = (
    (10.2, 6), (13.5, 8), (17.2, 10), (21.3, 15), (26.9, 20), (33.7, 25),
    (42.4, 32), (48.3, 40), (60.3, 50), (76.1, 65), (76.2, 65), (88.9, 80),
    (108.0, 100), (114.3, 100), (133.0, 125), (139.7, 125), (159.0, 150), (168.3, 150),
    (219.1, 200), (273.0, 250), (323.9, 300), (355.6, 350), (406.4, 400),
    (457.0, 450), (508.0, 500), (610.0, 600), (711.0, 700),
    (813.0, 800), (914.0, 900), (1016.0, 1000),
)

_META_COLUMNS = {
    "预设名", "名称", "规格名", "PartNumber", "DN", "NominalDiameter", "公称直径",
    "DN2", "DN3", "DN4",
    "EndType", "EndType2", "EndType3", "EndType4",
    "LongDesc", "PartFamilyLongDesc", "PartSizeLongDesc",
    "ShortDesc", "ShortDescription", "ItemCode",
    "Material", "MATL", "MaterialCode",
    "Standard", "CompatibleStandard", "DesignStd", "DesignPressureFactor",
    "FlangeStd", "GasketStd",
    "Manufacturer", "SKEY", "IsoSymbol", "PartSubType", "PressureClass", "Facing",
    "Schedule", "Weight", "WeightUnit", "FlangeThickness", "WallThickness", "WT",
    "EngagementLength", "ComponentDesignation",
}

# 与真实 Plant 3D .pcat / .pspc 的 EngineeringItems 表列名严格对齐（单一真源，供右侧发布面板与 CSV 补列共用）
PLANT3D_META_FIELD_DEFS = (
    # (override_key, group, p3d_column, label_cn, placeholder, choices)
    ("manufacturer", "family", "Manufacturer", "制造商", "例如：纽威 / 吴忠 / Emerson", None),
    ("material", "family", "Material", "材质", "例如：CS / SS304 / SS316L / UPVC / WCB",
     ("CS", "SS304", "SS316L", "WCB", "CF8", "CF8M", "UPVC", "CPVC")),
    ("material_code", "family", "MaterialCode", "材质代码", "例如：ASTM A105 / 20# / 06Cr19Ni10", None),
    ("standard", "family", "CompatibleStandard", "兼容的标准", "例如：HG/T 20592-2009 / ASME B16.5", None),
    ("design_std", "family", "DesignStd", "设计标准", "留空自动同兼容标准，例如：GB/T 12238", None),
    ("design_pressure_factor", "family", "DesignPressureFactor", "设计压力系数", "数值，例如：1.0", None),
    ("weight_unit", "family", "WeightUnit", "重量单位", "例如：kg / LB / g", ("kg", "LB", "g")),
    ("short", "family", "ShortDescription", "简短描述", "留空保留脚本默认名称", None),
    ("flange_std", "port", "FlangeStd", "法兰标准", "例如：HG/T 20592 / ASME B16.5", None),
    ("gasket_std", "port", "GasketStd", "垫片标准", "例如：HG/T 20606 / ASME B16.20", None),
    ("pressure", "port", "PressureClass", "压力等级", "例如：PN16 / PN25 / CL150 / CL300",
     ("PN10", "PN16", "PN25", "PN40", "CL150", "CL300", "CL600")),
    ("facing", "port", "Facing", "密封面", "例如：RF / FF / MFM / RTJ",
     ("RF", "FF", "MFM", "TG", "RTJ")),
    ("schedule", "port", "Schedule", "壁厚等级", "例如：SCH40 / SCH80 / STD / XS",
     ("SCH20", "SCH40", "SCH80", "STD", "XS", "XXS")),
    ("flange_thickness", "port", "FlangeThickness", "法兰厚度 (mm)", "留空自动从几何推导，例如：22", None),
)

_CSV_COLUMN_ALIASES = {
    "standard": "CompatibleStandard",
    "shortdesc": "ShortDescription",
    "longdesc": "PartSizeLongDesc",
    "matl": "Material",
    "wt": "WallThickness",
}

_CSV_EXTRA_ALLOWED_COLS = {
    "预设名", "名称", "规格名", "partnumber", "datasource", "dn", "dn2", "dn3", "dn4",
    "nominaldiameter", "公称直径", "endtype", "endtype2", "endtype3", "endtype4",
    "skey", "isosymbol", "partsubtype", "itemcode", "weight", "wallthickness",
    "engagementlength", "partfamilylongdesc", "partsizelongdesc", "shortdescription",
    "compatiblestandard", "componentdesignation",
}


def audit_and_complete_csv(py_path, write=True):
    """检查脚本同名 CSV 的列名异常，并自动无损补齐 14 个真实 Plant 3D EngineeringItems 列。

    返回 dict:
      - csv_path: CSV 文件路径
      - added_cols: 自动补齐的列名列表
      - alias_warnings: 命中的旧别名列 [(old_col, canonical_col), ...]
      - duplicate_cols: 重复列名列表
      - blank_cols: 空白列下标列表（1-based）
      - unknown_cols: 既非脚本参数也非已知 Plant 3D 字段的列列表
      - wrote: 是否实际写回文件
    """
    import csv as _csv

    csv_path = os.path.splitext(py_path)[0] + ".csv"
    meta_cols = [d[2] for d in PLANT3D_META_FIELD_DEFS]
    result = {
        "csv_path": csv_path,
        "added_cols": [],
        "alias_warnings": [],
        "duplicate_cols": [],
        "blank_cols": [],
        "unknown_cols": [],
        "wrote": False,
    }

    # 提取脚本参数名（仅用于判断未知列，失败时不阻断）
    script_params = set()
    if py_path and os.path.isfile(py_path):
        try:
            with open(py_path, "r", encoding="utf-8", errors="ignore") as fp:
                text = fp.read()
            for m in re.finditer(r"def\s+[A-Za-z_]\w*\s*\(([^)]*)\)", text):
                for part in m.group(1).split(","):
                    name = part.split("=", 1)[0].strip().lstrip("*")
                    if name and name != "s":
                        script_params.add(name.lower())
        except OSError:
            pass

    known_lower = (
        {c.lower() for c in _META_COLUMNS}
        | {c.lower() for c in meta_cols}
        | _CSV_EXTRA_ALLOWED_COLS
        | script_params
    )

    rows = []
    fieldnames = []
    if os.path.isfile(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace", newline="") as fp:
            reader = _csv.DictReader(fp)
            fieldnames = list(reader.fieldnames or [])
            for r in reader:
                rows.append(dict(r))
    elif write:
        fieldnames = ["预设名"]
        rows = [{"预设名": os.path.splitext(os.path.basename(py_path))[0]}]
    else:
        return result

    # 1. 检测空白 / 重复 / 旧别名 / 未知列名
    seen_lower = set()
    cleaned_headers = []
    for idx, col in enumerate(fieldnames, 1):
        raw_col = "" if col is None else str(col)
        c = raw_col.strip()
        if not c:
            result["blank_cols"].append(idx)
            cleaned_headers.append(raw_col)
            continue
        low = c.lower()
        if low in seen_lower:
            result["duplicate_cols"].append(c)
        else:
            seen_lower.add(low)
        if low in _CSV_COLUMN_ALIASES:
            result["alias_warnings"].append((c, _CSV_COLUMN_ALIASES[low]))
        elif low not in known_lower:
            result["unknown_cols"].append(c)
        cleaned_headers.append(c)

    # 2. 自动无损补齐缺失的 14 个真实 Plant 3D 列名（若存在旧别名列，把原值复制到标准列，保留旧列不动）
    alias_to_old = {}
    for old_col, canon in result["alias_warnings"]:
        alias_to_old.setdefault(canon, old_col)

    existing_lower = {h.strip().lower() for h in cleaned_headers if h and h.strip()}
    for col in meta_cols:
        if col.lower() not in existing_lower:
            cleaned_headers.append(col)
            existing_lower.add(col.lower())
            result["added_cols"].append(col)

    changed = bool(result["added_cols"]) or (cleaned_headers != fieldnames)
    if changed and write:
        new_rows = []
        for r in rows:
            nr = {}
            for orig_k, k in zip(fieldnames, cleaned_headers[:len(fieldnames)]):
                nr[k] = "" if r.get(orig_k) is None else r.get(orig_k)
            for col in result["added_cols"]:
                old_col = alias_to_old.get(col)
                nr[col] = r.get(old_col, "") if old_col else ""
            new_rows.append(nr)
        try:
            with open(csv_path, "w", encoding="utf-8-sig", newline="") as fp:
                writer = _csv.DictWriter(fp, fieldnames=cleaned_headers)
                writer.writeheader()
                writer.writerows(new_rows)
            result["wrote"] = True
        except OSError:
            result["wrote"] = False

    return result

_GROUPS = {
    "Support": {
        "domain": "support",
        "pnp_class": "Support",
        "image": "Support",
        "chain": ["PipeRunComponent", "Support"],
        "end": "Undefined_ET",
        "iso": "TYPE=SUPPORT,SKEY=SKID",
        "category": "Default",
    },
    "Nozzle": {
        "domain": "nozzle",
        "pnp_class": "Nozzle",
        "image": "Nozzle",
        "chain": ["PipeRunComponent", "Nozzle"],
        "end": "BV",
        "iso": "",
        "category": None,
    },
    "Elbow": {
        "domain": "piping",
        "pnp_class": "Elbow",
        "image": "Elbow",
        "chain": ["PipeRunComponent", "Elbow"],
        "end": "BV",
        "iso": "TYPE=ELBOW,SKEY=ELBW",
        "category": "Fittings",
    },
    "Tee": {
        "domain": "piping",
        "pnp_class": "Tee",
        "image": "Tee",
        "chain": ["PipeRunComponent", "SingleBranchFitting", "Tee"],
        "end": "BV",
        "iso": "TYPE=TEE,SKEY=TEBW",
        "category": "Fittings",
    },
    "Olet": {
        "domain": "piping",
        "pnp_class": "Olet",
        "image": "Olet",
        "chain": ["PipeRunComponent", "SingleBranchFitting", "Olet"],
        "end": "Universal_ET",
        "iso": "TYPE=OLET,SKEY=SOSW",
        "category": "Olet",
    },
    "Reducer": {
        "domain": "piping",
        "pnp_class": "Reducer",
        "image": "Reducer",
        "chain": ["PipeRunComponent", "Reducer"],
        "end": "BV",
        "iso": "TYPE=REDUCER-CONCENTRIC,SKEY=RCBW",
        "category": "Fittings",
    },
    "Cross": {
        "domain": "piping",
        "pnp_class": "Cross",
        "image": "Cross",
        "chain": ["PipeRunComponent", "Cross"],
        "end": "BV",
        "iso": "TYPE=CROSS,SKEY=CRBW",
        "category": "Fittings",
    },
    "Cap": {
        "domain": "piping",
        "pnp_class": "Cap",
        "image": "Cap",
        "chain": ["PipeRunComponent", "Cap"],
        "end": "BV",
        "iso": "TYPE=CAP,SKEY=KABW",
        "category": "Fittings",
    },
    "Blind": {
        "domain": "piping",
        "pnp_class": "BlindFlange",
        "image": "BlindFlange",
        "chain": ["PipeRunComponent", "BlindFlange"],
        "end": "FL",
        "iso": "TYPE=FLANGE-BLIND,SKEY=FLBL",
        "category": "Flanges",
    },
    "Flange": {
        "domain": "piping",
        "pnp_class": "Flange",
        "image": "Flange",
        "chain": ["PipeRunComponent", "Flange"],
        "end": "FL",
        "iso": "TYPE=FLANGE,SKEY=FLWN",
        "category": "Flanges",
    },
    "Pipe": {
        "domain": "piping",
        "pnp_class": "Pipe",
        "image": "Pipe",
        "chain": ["PipeRunComponent", "Pipe"],
        "end": "BV",
        "iso": "TYPE=PIPE,SKEY=PIPL",
        "category": "Pipe",
    },
    "Coupling": {
        "domain": "piping",
        "pnp_class": "Coupling",
        "image": "Coupling",
        "chain": ["PipeRunComponent", "Coupling"],
        "end": "SW",
        "iso": "TYPE=COUPLING,SKEY=COSW",
        "category": "Fittings",
    },
    "Sleeve": {
        "domain": "piping",
        "pnp_class": "Sleeve",
        "image": "Coupling",
        "chain": ["PipeRunComponent", "Sleeve"],
        "end": "BV",
        "iso": "TYPE=COUPLING,SKEY=CSCP",
        "category": "Fittings",
    },
    "Coupling, Sleeve": {
        "domain": "piping",
        "pnp_class": "Sleeve",
        "image": "Coupling",
        "chain": ["PipeRunComponent", "Sleeve"],
        "end": "BV",
        "iso": "TYPE=COUPLING,SKEY=CSCP",
        "category": "Fittings",
    },
    "Instrument": {
        "domain": "instrumentation",
        "pnp_class": "Instrument",
        "image": "Instrument",
        "chain": ["PipeRunComponent", "Instrument"],
        "end": "Undefined_ET",
        "iso": "TYPE=INSTRUMENT,SKEY=IIFL",
        "category": "Instrumentation",
    },
    "Filter": {
        "domain": "piping",
        "pnp_class": "Strainer",
        "image": "Strainer",
        "chain": ["PipeRunComponent", "Strainer"],
        "end": "BV",
        "iso": "TYPE=FILTER,SKEY=FIBW",
        "category": "Fittings",
    },
    # 兼容 Group="Strainer"（如 YOULI Y 型过滤器）：Plant 3D 的 Strainer 表
    # 与 Filter 的 pnp_class 同为 Strainer，这里给一个等价 group 键，避免被判「不支持的 Group」。
    "Strainer": {
        "domain": "piping",
        "pnp_class": "Strainer",
        "image": "Strainer",
        "chain": ["PipeRunComponent", "Strainer"],
        "end": "BV",
        "iso": "TYPE=FILTER,SKEY=FIBW",
        "category": "Fittings",
    },
    # 垫片（Gasket）：Plant 3D 有独立 TYPE=GASKET 与 Gasket 表（原厂 donor 已含），
    # 常作为法兰附件；YOULI 法兰垫片脚本用 Group="Gasket"。end/iso 走法兰面型。
    "Gasket": {
        "domain": "piping",
        "pnp_class": "Gasket",
        "image": "Gasket",
        "chain": ["PipeRunComponent", "Gasket"],
        "end": "FL",
        "iso": "TYPE=GASKET,SKEY=GASK",
        "category": "Flanges",
    },
    "BleedRing": {
        "domain": "piping",
        "pnp_class": "BleedRing",
        "image": "BleedRing",
        "chain": ["PipeRunComponent", "BleedRing"],
        "end": "FL",
        "iso": "TYPE=MISC-COMPONENT,SKEY=DRRG",
        "category": "Fittings",
    },
    "SpacerDisk": {
        "domain": "piping",
        "pnp_class": "SpacerDisk",
        "image": "SpacerDisk",
        "chain": ["PipeRunComponent", "SpacerDisk"],
        "end": "WF",
        "iso": "TYPE=SPACER,SKEY=SPCR",
        "category": "Fittings",
    },
    "Valve": {
        "domain": "piping",
        "pnp_class": "Valve",
        "image": "Valve",
        "chain": ["PipeRunComponent", "Valve"],
        "end": "FL",
        "iso": "TYPE=VALVE,SKEY=VVFL",
        "category": "Valves",
    },
    "BoltSet": {
        "domain": "piping",
        "pnp_class": "BoltSet",
        "image": "BoltSet",
        "chain": ["PipeRunComponent", "BoltSet"],
        "end": "Undefined_ET",
        "iso": "TYPE=BOLTSET,SKEY=BOLT",
        "category": "Fasteners",
    },
    "Actuator": {
        "domain": "actuator",
        "pnp_class": "ValveActuator",
        "image": "ValveActuator",
        "chain": ["ValveActuator"],
        "end": "Undefined_ET",
        "iso": "",
        "category": None,
    },
    "ValveActuator": {
        "domain": "actuator",
        "pnp_class": "ValveActuator",
        "image": "ValveActuator",
        "chain": ["ValveActuator"],
        "end": "Undefined_ET",
        "iso": "",
        "category": None,
    },
}

_EQUIPMENT_GROUPS = {"Equipment", "Vessel", "Tank", "Pump", "HeatExchanger"}

_ANNOTATION_DOMAINS = {"support", "equipment"}


def _script_declares_dimensions(text):
    """脚本是否显式注册了轴测尺寸（忽略整行注释）。"""
    for line in str(text or "").splitlines():
        code = line.split("#", 1)[0]
        if ".setLinearDimension" in code and "(" in code:
            return True
    return False


def needs_dimension_annotation(job):
    """脚本注册了线性尺寸就需要轴测标注图；未注册时仅 support/equipment 兜底。"""
    if (job or {}).get("has_dimensions"):
        return True
    domain = str((job or {}).get("domain") or "").strip().lower()
    if domain in _ANNOTATION_DOMAINS:
        return True
    group = str((job or {}).get("group") or "").strip()
    return group == "Support" or group in _EQUIPMENT_GROUPS


_SKIP_GROUPS = {
    "Structure": "结构钢不进管道/支吊架元件库",
    "Structural": "结构钢不进管道/支吊架元件库",
}

_NUMERIC = {"LENGTH", "LENGTH0", "ANGLE"}
_REQUIRED = {"LENGTH", "LENGTH0", "ANGLE", "INT", "BOOL", "ENUM"}


def stable_uuid(name):
    return uuid.uuid5(_NS, name)


def guid_blob(value):
    return value.bytes_le


def guid_text(value):
    return str(value)


def braced_guid(value):
    return "{" + str(value).upper() + "}"


def iter_scripts(root):
    if not root or not os.path.isdir(root):
        return
    for dirpath, dirs, files in os.walk(root):
        # 下划线目录是内核基准/测试夹具，不进元件库，也不出现在构件树里。
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith((".", "_"))]
        for name in sorted(files):
            if name.endswith(".py") and not name.startswith("_"):
                yield os.path.join(dirpath, name)


def inspect_script(path, auto_generate_sizes=False):
    """读一个 .py 和同名 .csv。skip_reason 非空表示这次不能发布。"""
    path = os.path.abspath(path)
    job = {
        "path": path,
        "stem": os.path.splitext(os.path.basename(path))[0],
        "skip_reason": None,
        "warnings": [],
        "sizes": [],
        "group": "",
        "domain": "",
        "pnp_class": "",
        "image": "",
        "chain": [],
        "ports": 1,
        "length_unit": "mm",
        "first_port_endtypes": "",
        "category": "Default",
        "equipment": False,
        "tooltip": "",
        "tooltip_short": "",
        "tooltip_long": "",
        "params": [],
        "params_meta": [],
        "defaults": {},
        "has_dimensions": False,
    }
    if job["stem"].startswith("P3D_"):
        job["skip_reason"] = "基准脚本，不进元件库"
        return job
    try:
        text = _read_text(path)
    except OSError as exc:
        job["skip_reason"] = "无法读取脚本: " + str(exc)
        return job
    job["has_dimensions"] = _script_declares_dimensions(text)

    header = _parse_activate(text)
    if header is None:
        job["skip_reason"] = "没有 @activate"
        return job
    group = header["group"]
    job["group"] = group
    job["ports"] = header["ports"]
    job["length_unit"] = header["length_unit"]
    job["first_port_endtypes"] = header["first_port_endtypes"]
    job["tooltip_short"] = header["tooltip"] or job["stem"]
    job["tooltip_long"] = header["tooltip_long"] or job["tooltip_short"]
    job["tooltip"] = job["tooltip_short"]

    defaults = _parse_def_defaults(text, job["stem"])
    job["defaults"] = defaults
    job["params"] = _parse_params(text)
    job["params_meta"] = _parse_params_detailed(text, defaults)

    if group in _SKIP_GROUPS:
        job["skip_reason"] = _SKIP_GROUPS[group]
        return job
    if group in _EQUIPMENT_GROUPS:
        job["domain"] = "equipment"
        job["pnp_class"] = "Equipment"
        job["image"] = "Equipment"
        job["chain"] = []
        job["category"] = "Equipment"
        job["sizes"] = []
        csv_path = os.path.splitext(path)[0] + ".csv"
        job["csv_path"] = csv_path if os.path.isfile(csv_path) else ""
        return job

    spec = _GROUPS.get(group)
    if spec is None:
        job["skip_reason"] = "不支持的 Group: " + (group or "(空)")
        return job
    job["domain"] = spec["domain"]
    job["pnp_class"] = spec["pnp_class"]
    job["image"] = spec["image"]
    job["chain"] = list(spec["chain"])
    job["category"] = spec["category"]
    if not job["first_port_endtypes"]:
        job["first_port_endtypes"] = spec.get("end") or ""

    csv_path = os.path.splitext(path)[0] + ".csv"
    job["csv_path"] = csv_path
    if not os.path.isfile(csv_path):
        if auto_generate_sizes and job["params"] and defaults:
            csv_header, rows = _synthesize_default_rows(job["stem"], job["params"], defaults)
        else:
            job["skip_reason"] = "没有同名 CSV"
            return job
    else:
        try:
            csv_header, rows = _read_csv(csv_path)
        except OSError as exc:
            job["skip_reason"] = "无法读取 CSV: " + str(exc)
            return job
    if not rows:
        job["skip_reason"] = "CSV 没有数据行"
        return job

    missing = [name for name, typ in job["params"] if typ in _REQUIRED and name not in csv_header]
    if missing:
        job["skip_reason"] = "CSV 缺少参数: " + ", ".join(missing)
        return job

    seen = {}
    for index, row in enumerate(rows):
        preset = _preset_name(row, csv_header, index)
        if preset in seen:
            seen[preset] += 1
            preset = preset + "-" + str(seen[preset])
        else:
            seen[preset] = 1
        try:
            size = _build_size(job, spec, row, preset)
        except ValueError as exc:
            job["warnings"].append(preset + " 跳过: " + str(exc))
            continue
        job["sizes"].append(size)
    if not job["sizes"]:
        job["skip_reason"] = "没有可写入的尺寸行"
    else:
        unique = []
        for note in job["warnings"]:
            if note not in unique:
                unique.append(note)
        job["warnings"] = unique
    return job


_DIAM_SCALE_PREFIXES = ("D_", "R_", "B_", "L_", "H_", "C_", "T_")
_DIAM_SCALE_EXACT = {"D_FL", "D_BODY", "D_HUB", "D_BORE", "D_RF", "D_BOLT", "L_FACE", "L_SE", "L_END", "H_STEM"}


def _should_scale_with_diameter(name: str) -> bool:
    u = name.upper()
    if u in _DIAM_SCALE_EXACT:
        return True
    if u.startswith(("D_", "R_")) and u not in ("D_HOLE",):
        return True
    return False


def _validate_csv_table(header, rows, csv_path="<memory>"):
    """写盘前校验 CSV 表头与合成数据，阻断重复列、空表头、尺寸倒挂与 DN 非递增。"""
    if not header or any(not str(h).strip() for h in header):
        raise ValueError(f"CSV 表头为空或含空列名: {csv_path}")
    seen = set()
    dups = []
    for h in header:
        key = str(h).strip()
        if key in seen:
            dups.append(key)
        seen.add(key)
    if dups:
        raise ValueError(f"CSV 表头存在重复列 {dups}: {csv_path}")

    prev_dn = None
    for idx, r in enumerate(rows, 1):
        if "DN" in r and str(r["DN"]).strip() != "":
            try:
                dn_val = float(r["DN"])
                if prev_dn is not None and dn_val < prev_dn:
                    raise ValueError(f"CSV 第 {idx} 行 DN={dn_val} 非递增 (前值 {prev_dn}): {csv_path}")
                prev_dn = dn_val
            except ValueError as exc:
                if "非递增" in str(exc):
                    raise
        d_val = None
        if "D" in r and str(r["D"]).strip() != "":
            d_val = float(r["D"])
            if d_val <= 0.0:
                raise ValueError(f"CSV 第 {idx} 行管外径 D={d_val} <= 0: {csv_path}")
        if d_val is not None and "D_FL" in r and str(r["D_FL"]).strip() != "":
            d_fl = float(r["D_FL"])
            if d_fl < d_val:
                raise ValueError(f"CSV 第 {idx} 行出现尺寸倒挂 D_FL({d_fl}) < D({d_val}): {csv_path}")


def _synthesize_default_rows(stem, params, defaults):
    """Synthesizes multi-size preset rows from function signature defaults."""
    # 多函数脚本（如 CSGH007 + CSGH007sub）会把两个 @param 组的参数合并，出现同名
    # 重复项；rows 以 dict 键去重天然折叠，但 header 若保留重复列会被 _validate_csv_table
    # 判为「表头存在重复列」而拒发。这里对 header 做保序去重（单函数脚本无影响）。
    header = ["预设名", "DN"]
    _seen_hdr = set(header)
    for name, _ in params:
        if name != "DN" and name not in _seen_hdr:
            header.append(name)
            _seen_hdr.add(name)
    rows = []
    has_d = any(name == "D" for name, _ in params)
    if has_d:
        base_d = float(defaults.get("D", 114.3))
        dn_series = [
            (50, 60.3),
            (80, 88.9),
            (100, 114.3),
            (150, 168.3),
            (200, 219.1),
        ]
        for dn, od in dn_series:
            row = {"预设名": "%s-DN%d" % (stem.upper(), dn), "DN": str(dn)}
            ratio = od / base_d if base_d > 1.0 else 1.0
            for name, _typ in params:
                if name == "DN":
                    continue
                if name == "D":
                    row[name] = str(od)
                elif name == "ID":
                    row[name] = "%s-DN%d" % (stem.upper(), dn)
                elif name == "SW" and base_d > 1.0 and float(defaults.get("SW", 0.0) or 0.0) > 0.0:
                    sw_def = float(defaults.get("SW", 0.0))
                    row[name] = str(round(min(sw_def, od * 0.72) if od < base_d else sw_def * ratio, 1))
                elif _should_scale_with_diameter(name):
                    base_val = defaults.get(name, 0.0)
                    try:
                        fval = float(base_val)
                        scaled = round(max(1.0, fval * ratio), 1) if fval > 0.0 else fval
                        if name.upper() == "D_FL" and scaled < od:
                            scaled = round(od * 1.25, 1)
                        row[name] = str(scaled)
                    except (TypeError, ValueError):
                        row[name] = str(base_val)
                else:
                    row[name] = str(defaults.get(name, 0.0))
            rows.append(row)
    else:
        row = {"预设名": "%s-STD" % stem.upper(), "DN": str(defaults.get("DN", "100"))}
        for name, _typ in params:
            if name == "DN":
                continue
            row[name] = str(defaults.get(name, 0.0))
        rows.append(row)
    return header, rows


def ensure_script_csv(script_path: str, overwrite: bool = False) -> str:
    """Ensures a companion `.csv` preset table exists for `script_path`."""
    csv_path = os.path.splitext(script_path)[0] + ".csv"
    if os.path.isfile(csv_path) and not overwrite:
        return csv_path
    text = _read_text(script_path)
    stem = os.path.splitext(os.path.basename(script_path))[0]
    params = _parse_params(text)
    defaults = _parse_def_defaults(text, stem)
    header, rows = _synthesize_default_rows(stem, params, defaults)
    _validate_csv_table(header, rows, csv_path)
    lines = [",".join(header)]
    for r in rows:
        lines.append(",".join(str(r.get(col, "")) for col in header))
    with io.open(csv_path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(lines) + "\n")
    return csv_path


def activate_body(text):
    """取 @activate(...) 括号内的文本，能正确跳过字符串里的括号。

    Tooltip 里常有 "(GB/T 151 BEM)"、"(API 608)" 这类括号，用 `[^)]*` 正则会
    在第一个 `)` 处截断，TooltipShort / TooltipLong 就整个取不到，发布出去的
    名称和描述会退化成脚本名。
    """
    idx = text.find("@activate")
    if idx < 0:
        return ""
    start = text.find("(", idx)
    if start < 0:
        return ""
    depth = 0
    quote = ""
    i = start
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
        i += 1
    return ""


def _parse_activate(text):
    body = activate_body(text)
    if not body:
        return None
    group = re.search(r'Group\s*=\s*[uU]?["\']([^"\']*)["\']', body)
    ports = re.search(r'Ports\s*=\s*["\']?(\d+)["\']?', body)
    tip = re.search(r'TooltipShort\s*=\s*[uU]?["\']([^"\']*)["\']', body)
    tip_long = re.search(r'TooltipLong\s*=\s*[uU]?["\']([^"\']*)["\']', body)
    unit = re.search(r'LengthUnit\s*=\s*[uU]?["\']([^"\']*)["\']', body)
    fpe = re.search(r'FirstPortEndtypes\s*=\s*[uU]?["\']([^"\']*)["\']', body)
    count = int(ports.group(1)) if ports else 1
    if count < 1:
        count = 1
    # 支持多支管分配站/集管（5~13 口）与多管嘴设备（5~6 口），避免端口数被硬截断为 4
    if count > 32:
        count = 32
    return {
        "group": group.group(1) if group else "",
        "ports": count,
        "tooltip": tip.group(1) if tip else "",
        "tooltip_long": tip_long.group(1) if tip_long else "",
        "length_unit": unit.group(1) if unit else "mm",
        "first_port_endtypes": fpe.group(1) if fpe else "",
    }


def _parse_params(text):
    found = []
    for match in re.finditer(
        r"@param\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([A-Za-z0-9_]+)",
        text,
    ):
        found.append((match.group(1), match.group(2)))
    return found


def _parse_params_detailed(text, defaults):
    result = []
    cur_group = "MainDimensions"
    for line in text.splitlines():
        gm = re.search(r'@group\s*\(\s*[uU]?["\']([^"\']+)["\']', line)
        if gm:
            cur_group = gm.group(1)
            continue
        pm = re.search(r"@param\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([A-Za-z0-9_]+)(.*)\)", line)
        if pm:
            pname = pm.group(1)
            ptype = pm.group(2)
            rest = pm.group(3)
            ts = re.search(r'TooltipShort\s*=\s*[uU]?["\']([^"\']*)["\']', rest)
            tl = re.search(r'TooltipLong\s*=\s*[uU]?["\']([^"\']*)["\']', rest)
            ask = re.search(r"Ask4Dist\s*=\s*(True|1)", rest)
            result.append({
                "name": pname,
                "type": ptype,
                "group": cur_group,
                "tooltip_short": ts.group(1) if ts else pname,
                "tooltip_long": tl.group(1) if tl else (ts.group(1) if ts else pname),
                "ask4dist": bool(ask),
                "default": defaults.get(pname, 0.0),
            })
    return result


def _parse_def_defaults(text, stem_hint=None):
    defaults = {}
    pattern = r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*s\s*,([^)]*)\)"
    for m in re.finditer(pattern, text, re.S):
        fn_name = m.group(1)
        sig = m.group(2)
        for part in sig.split(","):
            part = part.strip()
            if "=" not in part or part.startswith("*"):
                continue
            k, v = part.split("=", 1)
            k = k.strip()
            v = v.strip()
            if v.startswith(("u'", 'u"', "'", '"')):
                v = v.lstrip("u").strip("'\"")
                defaults[k] = v
            else:
                try:
                    defaults[k] = float(v) if ("." in v or "e" in v.lower()) else int(v)
                except ValueError:
                    defaults[k] = v
        if stem_hint and fn_name == stem_hint:
            break
    return defaults


def _read_text(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return raw.decode("utf-8", errors="ignore")


def _read_csv(path):
    text = _read_text(path)
    import csv
    import io
    records = (r for r in csv.reader(io.StringIO(text, newline=""))
               if r and any(c.strip() for c in r) and not r[0].lstrip().startswith("#"))
    header = [cell.strip() for cell in next(records, [])]
    rows = []
    for record in records:
        cells = [cell.strip() for cell in record]
        if len(cells) < len(header):
            cells = cells + [""] * (len(header) - len(cells))
        elif len(cells) > len(header):
            cells = cells[:len(header)]
        rows.append(dict(zip(header, cells)))
    return header, rows


def _preset_name(row, header, index):
    for key in ("预设名", "名称", "规格名", "PartNumber"):
        if key in row and str(row[key]).strip():
            return str(row[key]).strip()
    if header and str(row.get(header[0], "")).strip():
        return str(row[header[0]]).strip()
    return "S" + str(index + 1)


def _build_size(job, spec, row, preset):
    call = {}
    parts = []
    for name, typ in job["params"]:
        raw = row.get(name, "")
        if raw is None or str(raw).strip() == "":
            if typ in _REQUIRED:
                raise ValueError("参数 " + name + " 为空")
            continue
        # 误标为数值型的调试/布尔开关参数（如 test/oldDef/CONN/doAllNuts，默认值写成
        # "False"/"None"/"True" 字符串）：不是真实几何尺寸，若强转 float 会抛「不是数字」
        # 导致整行被丢弃、脚本退化为「没有可写入的尺寸行」而跳过发布。这里与 STRING 参数
        # 同样处理——不写进 param_def（脚本签名里的默认值仍然生效），避免误杀整张尺寸表。
        if typ in _NUMERIC or typ in ("INT", "ENUM"):
            flag = str(raw).strip().lower()
            if flag in ("false", "true", "none"):
                continue
        value = _coerce(typ, raw)
        call[name] = value
        if typ == "STRING":
            # Plant 3D 的 ContentGeometryParamDefinition 只承载数值/布尔/枚举参数。
            # 原厂带 STRING 参数（如 CPBD 的 ID）的脚本也都不把它写进参数串；若写成
            # 裸标识符（ID=BUTTERFLY_VALVE_HANDLE），Spec Editor 解析该串会失败 →
            # 零件特性/尺寸特性全空，点击该零件族还会直接崩溃。脚本签名里的默认值
            # 仍然生效，这里只需不把它写进 param_def。
            continue
        parts.append(name + "=" + _format_param(typ, value))

    primary_od = _first_float(call, ("D", "D1", "OD", "D_HDR", "D_CASE", "D_CONN"))
    csv_od = _optional_float(row.get("MatchingPipeOd"))
    if csv_od is not None and csv_od <= 0.0:
        csv_od = None
    is_flange_family = (
        (job.get("pnp_class") in ("Flange", "BlindFlange", "Gasket"))
        or ("NB" in call)
        or ("N" in call and "DH" in call)
        or ("N_BOLT" in call and "D_BOLT" in call)
        or all(k in call for k in ("D1", "D2", "D3"))
    )
    nominals = []
    ods = []
    ends = []
    for index in range(1, job["ports"] + 1):
        explicit = _explicit_dn(row, index)
        has_param_od = _has_distinct_port_od(call, index, is_flange_family=is_flange_family)
        od = _port_od(call, index, primary_od, is_flange_family=is_flange_family)
        port_csv_od = csv_od if index == 1 else _optional_float(row.get("MatchingPipeOd" + str(index)))
        if port_csv_od is not None and port_csv_od > 0.0:
            od = port_csv_od
        elif index > 1 and explicit is not None and not has_param_od:
            # 支管端口通过 BR_DN/DN2 显式给出公称直径但未给外径时，反查标准外径避免继承主集管外径
            mapped_od = _od_for_dn(explicit)
            od = mapped_od if mapped_od is not None else explicit
        elif index > 1 and (od is None or od <= 0.0):
            # 多端口未显式指定端口外径时，回退至本端口公称径或主端口外径，防止出现 0
            od = explicit if (explicit is not None and explicit > 0.0) else (csv_od or primary_od)
        if explicit is not None:
            nominal = explicit
            note = "csv"
        elif index > 1 and port_csv_od is None and not has_param_od and nominals:
            # 等径多端口构件（如桥架直管/弯通/三通/四通、卡套等径件、佑利等径件）未提供 DN2/MatchingPipeOd2/D2 时，
            # 必须继承 S1 的公称直径与匹配外径，严禁把 S1.MatchingPipeOd 误写入 S2.NominalDiameter 导致无法匹配弯头
            nominal = nominals[0]
            od = ods[0]
            note = "inherit_s1"
        elif od is not None:
            mapped = _dn_for_od(od)
            if mapped is not None:
                nominal = mapped
                note = "od"
            else:
                nominal = od
                note = "fallback"
        else:
            nominal = 0.0
            note = "missing"
        if index == 1 and note == "fallback":
            job["warnings"].append(preset + " 没有 DN，公称直径暂用外径 " + _num(nominal))
        elif index == 1 and note == "missing":
            job["warnings"].append(preset + " 没有 DN 也没有外径 D")
        nominals.append(nominal)
        port_od_val = od if (od is not None and od > 0.0) else (nominal if nominal > 0.0 else (ods[0] if ods else 0.0))
        ods.append(port_od_val)
        fallback_end = ends[0] if ends else spec["end"]
        ends.append(_end_type(spec, row, index, fallback_end=fallback_end))

    short = _cell(row, "ShortDescription") or _cell(row, "ShortDesc") or job["tooltip"]
    long_desc = _cell(row, "PartSizeLongDesc") or _cell(row, "LongDesc") or (short + ", " + preset)
    iso = normalize_iso_symbol(
        pnp_class=job.get("pnp_class") or spec["pnp_class"],
        iso=_cell(row, "IsoSymbol") or spec["iso"],
        skey=_cell(row, "SKEY"),
        stem=job.get("stem") or "",
        end_type=ends[0] if ends else spec["end"],
    )
    weight = _optional_float(row.get("Weight"))
    weight_unit = (_cell(row, "WeightUnit") or ("kg" if weight is not None else ""))[:32]
    standard = (_cell(row, "CompatibleStandard") or _cell(row, "Standard") or "")[:255]
    design_std = (_cell(row, "DesignStd") or standard)[:255]
    design_pressure_factor = _optional_float(row.get("DesignPressureFactor"))
    material = (_cell(row, "Material") or _cell(row, "MATL") or "")[:255]
    material_code = (_cell(row, "MaterialCode") or material)[:255]
    manufacturer = (_cell(row, "Manufacturer") or "")[:255]
    gasket_std = (_cell(row, "GasketStd") or "")[:255]
    # 法兰厚度优先取 CSV 显式列，其次从脚本几何参数（C_THK/C_FL/T_FL/T_FLG/TF/C/THK_FL/B）自动推导，供 Plant 3D 计算螺栓长度
    flange_thk = _optional_float(row.get("FlangeThickness"))
    if flange_thk is None and any((et or "").upper() in ("FL", "WF") for et in ends):
        flange_thk = _first_float(call, ("C_THK", "C_FL", "C_FLG", "T_FL", "T_FLG", "TF", "C", "THK_FL", "FL_THK", "T_DISC", "B"))
        if flange_thk is not None and flange_thk <= 0:
            flange_thk = None
    flange_std = (_cell(row, "FlangeStd") or (standard if any((et or "").upper() in ("FL", "WF") for et in ends) else ""))[:255]
    wall_thk = _optional_float(row.get("WallThickness")) or _optional_float(row.get("WT"))
    if wall_thk is None:
        wall_thk = _first_float(call, ("T_WALL", "WT"))
        if wall_thk is not None and wall_thk <= 0:
            wall_thk = None
    engage_len = _optional_float(row.get("EngagementLength"))
    component_designation = (_cell(row, "ComponentDesignation")[:32] or None)
    return {
        "preset": preset,
        "call": call,
        "param_def": ",".join(parts),
        "nominals": nominals,
        "ods": ods,
        "ends": ends,
        "short": short[:255],
        "long": long_desc[:255],
        "item_code": (_cell(row, "ItemCode") or preset)[:255],
        "material": material,
        "material_code": material_code,
        "standard": standard,
        "design_std": design_std,
        "design_pressure_factor": design_pressure_factor,
        "flange_std": flange_std,
        "gasket_std": gasket_std,
        "manufacturer": manufacturer,
        "iso": iso[:255],
        "subtype": (_cell(row, "PartSubType") or "")[:255],
        "pressure": (_cell(row, "PressureClass") or "")[:255],
        "facing": (_cell(row, "Facing") or "")[:255],
        "schedule": (_cell(row, "Schedule") or "")[:255],
        "weight": weight,
        "weight_unit": weight_unit,
        "flange_thickness": flange_thk,
        "wall_thickness": wall_thk,
        "engagement_length": engage_len if engage_len is not None else 0.0,
        "component_designation": component_designation,
    }


def apply_metadata_overrides(job, overrides):
    """把用户在独立 PyGUI 弹窗中人工填写的工程属性批量覆盖到 job 的所有规格行（留空字段保留 CSV 原值）。"""
    if not overrides or not isinstance(overrides, dict):
        return job
    clean = {}
    for k, v in overrides.items():
        if v is None:
            continue
        s = str(v).strip()
        if s != "":
            clean[k] = s
    if not clean:
        return job

    if "short" in clean:
        job["tooltip"] = clean["short"][:255]

    for size in job.get("sizes") or []:
        for key in (
            "manufacturer", "material", "material_code", "standard",
            "design_std", "flange_std", "gasket_std", "pressure",
            "facing", "schedule", "weight_unit", "short",
        ):
            if key in clean:
                size[key] = clean[key][:255]
        if "material" in clean and "material_code" not in clean and not size.get("material_code"):
            size["material_code"] = clean["material"][:255]
        if "standard" in clean and "design_std" not in clean and not size.get("design_std"):
            size["design_std"] = clean["standard"][:255]
        if "design_pressure_factor" in clean:
            val = _optional_float(clean["design_pressure_factor"])
            if val is not None:
                size["design_pressure_factor"] = val
        if "flange_thickness" in clean:
            val = _optional_float(clean["flange_thickness"])
            if val is not None and val > 0:
                size["flange_thickness"] = val
    return job


_END_TO_SKEY_SUFFIX = {
    "BV": "BW",
    "BW": "BW",
    "PL": "BW",
    "SW": "SW",
    "TH": "SC",
    "THDM": "SC",
    "THDF": "SC",
    "SC": "SC",
    "FL": "FL",
    "WF": "FL",
    "CL": "CL",
    "GR": "CL",
}

# Plant 3D 2026 官方 IsoSkeyAcadBlockMap.xml 精确 SKEY（无通配符）与前缀通配（XX??）白名单
_OFFICIAL_EXACT_SKEYS = {
    "PB", "BE", "BU", "CPBW", "CSBW", "ESBW", "GASK", "COSC", "CSCP",
    "KABW", "KASC", "KASW", "KAGL", "KAPF", "KACL", "KAGF",
    "OP", "PR", "PL", "BM", "SB", "SP", "SR", "PF", "ADMM", "ADMF",
    "SKSW", "WTBW", "FLSO", "FOSO", "FLSI", "FLBL", "FLSW", "FLRC",
    "FLWN", "FOWN", "FLFL", "FLLB", "FLSE", "FLGM", "FLGL", "FLPF",
    "FLSC", "FLCL", "CAFL", "M3FL", "VZSC", "ITFL", "IDFL",
    "SUPP", "01HG", "ANCH", "GUID", "SPRG", "CLVT", "CLMP", "DUCK",
    "HANG", "SKID", "PSIG",
    "01SP", "02SP", "03SP", "04SP", "05SP", "06SP", "07SP", "08SP",
}
_OFFICIAL_PREFIX2_SKEYS = {
    "EL", "EB", "ER", "PB", "BE", "MI", "EU", "BU", "TE", "TY", "BT",
    "RC", "RE", "CS", "RB", "FI", "FA", "CR", "UN", "CO", "NC", "NI",
    "NR", "NB", "TI", "ET", "MF", "CT", "CZ", "CX", "OT", "EZ", "TH",
    "HC", "LA", "FE", "FO", "V3", "V4", "AR", "RA", "AV", "VB", "VY",
    "CK", "VC", "VD", "VT", "VV", "CV", "VS", "VG", "VN", "VP", "EX",
    "VR", "ZB", "RV", "ID", "II",
}


def _is_official_skey(skey):
    s = (skey or "").strip().upper()
    if not s:
        return False
    if s in _OFFICIAL_EXACT_SKEYS:
        return True
    return len(s) == 4 and s[:2] in _OFFICIAL_PREFIX2_SKEYS


def _skey_end_suffix(end_type):
    et = (end_type or "").strip().upper()
    return _END_TO_SKEY_SUFFIX.get(et, "BW")


def normalize_iso_symbol(pnp_class, iso, skey="", stem="", end_type=""):
    """把 ContentIsoSymbolDefinition 规范化为 Plant 3D IsoSkeyAcadBlockMap.xml 合法定义。

    杜绝自定义/拼写错误的 SKEY（如 INST/SPCL/WOBW/CPSW/FLLJ/FLTH/PLTH/ACTU）
    及 TYPE 与 SKEY 错配导致的 ISO 通用方块。
    """
    st = (stem or "").strip().upper()
    cls = (pnp_class or "").strip()
    end_suf = _skey_end_suffix(end_type)
    raw_iso = (iso or "").strip()
    raw_sk = (skey or "").strip().upper()

    if not raw_sk:
        m = re.search(r"SKEY=([^,\s]+)", raw_iso, re.IGNORECASE)
        if m:
            raw_sk = m.group(1).strip().upper()

    # 0. 直管统一使用原生 TYPE=PIPE（禁止误写 SKEY=PL 导致 ISO 识别成丝堵）
    if cls == "Pipe":
        return "TYPE=PIPE"

    # 0.1 管嘴/人孔（原厂 NOZZLE Catalog.acat 中 ManHandWay 无 IsoSymbol）
    if cls == "Nozzle":
        return ""

    # 0.1 支吊架优先独立分类（避免 UBOLT 等含 BOLT 字样被误判为紧固件）
    if cls == "Support":
        if "SPRING" in st:
            return "TYPE=SUPPORT,SKEY=SPRG"
        if "HANGER" in st or "ROD" in st or "CLEVIS" in st or "TRAPEZE" in st:
            return "TYPE=SUPPORT,SKEY=HANG"
        if "GUIDE" in st:
            return "TYPE=SUPPORT,SKEY=GUID"
        if "ANCHOR" in st or "STOP" in st or "FIXED" in st or "UBOLT" in st or "CLAMP" in st:
            return "TYPE=SUPPORT,SKEY=ANCH"
        if "TRUNNION" in st or "DUMMY" in st or "LEG" in st or "BASE" in st:
            return "TYPE=SUPPORT,SKEY=DUCK"
        if raw_sk in ("ANCH", "GUID", "SPRG", "HANG", "SKID", "DUCK", "01HG", "SUPP"):
            return "TYPE=SUPPORT,SKEY=" + raw_sk
        return "TYPE=SUPPORT,SKEY=SKID"

    # 1. 垫片与螺栓包络（不能挂在 TYPE=FLANGE 下）
    if "GASKET" in st or raw_sk in ("GASK", "GKRJ"):
        return "TYPE=GASKET,SKEY=GASK"
    if raw_sk == "BLST" or (cls in ("Flange", "BoltSet") and "BOLT" in st and "GASKET" not in st):
        return "TYPE=BOLT"

    # 2. 支管座（Olet / Weld Boss）-> 官方 TYPE=OLET
    if "OLET" in st or "BOSS_WELD" in st or raw_sk in ("WOBW", "EOBW", "NOBW", "SWBW", "BOST"):
        if "LATROLET" in st:
            return "TYPE=OLET,SKEY=LA" + end_suf
        if "NIPOLET" in st:
            return "TYPE=OLET,SKEY=NI" + end_suf
        if end_suf == "SW":
            return "TYPE=OLET,SKEY=SKSW"
        if end_suf == "SC":
            return "TYPE=OLET,SKEY=THSC"
        return "TYPE=OLET,SKEY=WTBW"

    # 3. 弯头与弯管
    if cls == "Elbow" or "ELBOW" in st or st.startswith("BEND_"):
        if st.startswith("BEND_"):
            return "TYPE=BEND,SKEY=BE" + end_suf
        if "180" in st:
            return "TYPE=ELBOW,SKEY=EU" + end_suf
        if "MITER" in st:
            return "TYPE=ELBOW,SKEY=MI" + end_suf
        if "REDUCING" in st or "ELBOW_RED" in st:
            return "TYPE=ELBOW,SKEY=ER" + end_suf
        return "TYPE=ELBOW,SKEY=EL" + end_suf

    # 4. 异径管 / 异径短节 / 衬套
    if cls == "Reducer":
        if "ECC" in st or raw_sk.startswith("RE"):
            return "TYPE=REDUCER-ECCENTRIC,SKEY=RE" + end_suf
        if "SWAGE" in st:
            return "TYPE=REDUCER-CONCENTRIC,SKEY=CS" + end_suf
        return "TYPE=REDUCER-CONCENTRIC,SKEY=RC" + end_suf

    # 5. 管帽 / 丝堵 / 翻边短节
    if cls == "Cap":
        if "PLUG" in st or raw_sk == "PLTH":
            return "TYPE=PLUG,SKEY=PL"
        if "STUB_END" in st:
            return "TYPE=FLANGE,SKEY=FLSE"
        if end_suf == "SW":
            return "TYPE=CAP,SKEY=KASW"
        if end_suf == "SC":
            return "TYPE=CAP,SKEY=KASC"
        if end_suf == "CL":
            return "TYPE=CAP,SKEY=KACL"
        return "TYPE=CAP,SKEY=KABW"

    # 6. 法兰与盲板
    if cls == "BlindFlange":
        if "SPECTACLE" in st or "FIG8" in st:
            return "TYPE=FLANGE-BLIND,SKEY=SB"
        return "TYPE=FLANGE-BLIND,SKEY=FLBL"
    if cls == "Flange":
        if raw_sk in ("FLSO", "FLSW", "FLWN", "FLSE", "FLSC", "FLCL", "FLBL", "FLFL", "FLGM"):
            return "TYPE=FLANGE,SKEY=" + raw_sk
        if "LJ" in st or "LOOSE" in st or "LAP" in st or raw_sk == "FLLJ":
            return "TYPE=FLANGE,SKEY=FLSE"
        if "TH" in st or end_suf == "SC" or raw_sk == "FLTH":
            return "TYPE=FLANGE,SKEY=FLSC"
        if "SW" in st or end_suf == "SW":
            return "TYPE=FLANGE,SKEY=FLSW"
        if "SO" in st or "SLIP" in st:
            return "TYPE=FLANGE,SKEY=FLSO"
        if "CLAMP" in st or end_suf == "CL":
            return "TYPE=FLANGE,SKEY=FLCL"
        return "TYPE=FLANGE,SKEY=FLWN"

    # 7. 管箍 / 活接头 / 沟槽卡箍
    if cls == "Coupling":
        if "UNION" in st or raw_sk.startswith("UN"):
            return "TYPE=COUPLING,SKEY=UN" + end_suf
        if "GROOVED" in st or "CLAMP" in st:
            return "TYPE=CLAMP,SKEY=CLMP"
        if end_suf == "SC":
            return "TYPE=COUPLING,SKEY=COSC"
        return "TYPE=COUPLING,SKEY=CO" + end_suf

    # 8. 仪表与在线特殊件（过滤器/膨胀节/软管/疏水阀/限流孔板/视镜等）
    if "STRAINER" in st or "FILTER" in st:
        return "TYPE=FILTER,SKEY=FI" + end_suf
    if "EXPANSION_JOINT" in st or "FLEX_HOSE" in st:
        return "TYPE=MISC-COMPONENT,SKEY=EX" + end_suf
    if "TRAP" in st:
        return "TYPE=TRAP,SKEY=TI" + end_suf
    if "ORIFICE" in st:
        return "TYPE=MISC-COMPONENT,SKEY=OP"
    if "RUPTURE_DISC" in st:
        return "TYPE=MISC-COMPONENT,SKEY=PR"

    if cls in ("Filter", "Strainer"):
        return "TYPE=FILTER,SKEY=FI" + end_suf

    if cls == "Instrument":
        if any(k in st for k in ("GAUGE", "THERMOWELL", "TRANSMITTER", "RADAR", "TUNING_FORK", "DETECTOR", "SYPHON", "ANALYZER")):
            return "TYPE=INSTRUMENT-DIAL,SKEY=" + ("IDSC" if end_suf == "SC" else "IDFL")
        return "TYPE=INSTRUMENT,SKEY=II" + end_suf

    # 9. 阀门与执行机构
    if cls == "Valve":
        if "BUTTERFLY" in st:
            return "TYPE=VALVE,SKEY=VY" + end_suf
        if "CHECK" in st:
            return "TYPE=VALVE,SKEY=VC" + end_suf
        if "BALL" in st:
            return "TYPE=VALVE,SKEY=VB" + end_suf
        if "DIAPHRAGM" in st:
            return "TYPE=VALVE,SKEY=VD" + end_suf
        if "NEEDLE" in st:
            return "TYPE=VALVE,SKEY=VN" + end_suf
        if "3WAY" in st or "CHANGEOVER" in st:
            return "TYPE=VALVE-3WAY,SKEY=V3" + end_suf
        if "4WAY" in st:
            return "TYPE=VALVE-4WAY,SKEY=V4" + end_suf
        if "ANGLE" in st or "SAFETY" in st or "RELIEF" in st or "PSV" in st:
            return "TYPE=VALVE-ANGLE,SKEY=RV" + end_suf
        if "GLOBE" in st:
            return "TYPE=VALVE,SKEY=VG" + end_suf
        if "GATE" in st:
            return "TYPE=VALVE,SKEY=VT" + end_suf
        if "ACTUATOR" in st:
            return "TYPE=VALVE,SKEY=VVFL"
        if _is_official_skey(raw_sk) and raw_sk not in ("VBFW",):
            return "TYPE=VALVE,SKEY=" + raw_sk
        return "TYPE=VALVE,SKEY=VV" + end_suf

    # 10. 兜底校验：若 SKEY 不在官方白名单中，按类别回退至合法官方默认值
    if raw_sk and _is_official_skey(raw_sk):
        if "SKEY=" in raw_iso:
            return re.sub(r"SKEY=[^,]*", "SKEY=" + raw_sk, raw_iso)
        return raw_iso + ",SKEY=" + raw_sk

    fallback_map = {
        "Tee": "TYPE=TEE,SKEY=TE" + end_suf,
        "Cross": "TYPE=CROSS,SKEY=CR" + end_suf,
        "Support": "TYPE=SUPPORT,SKEY=SKID",
        "Pipe": "TYPE=PIPE",
    }
    return fallback_map.get(cls, raw_iso)


def _cell(row, key):
    value = row.get(key)
    if value is None:
        return ""
    return str(value).strip()


def _explicit_dn(row, index):
    # NominalDiameter 为元件库标准元数据列，优先于脚本几何参数 DN（如蝶阀中 DN 可能是阀体外径）
    # S2+ 端口同步支持 NominalDiameter2/3... 与 BR_DN（蒸汽分配集管支管口径），避免误用高度或外径作为端口公称径
    keys = ("NominalDiameter", "DN", "DN1", "公称直径") if index == 1 else ("NominalDiameter" + str(index), "DN" + str(index), "BR_DN")
    for key in keys:
        if key in row and str(row[key]).strip():
            return float(_clean_num(row[key]))
    return None


def _has_distinct_port_od(call, index, is_flange_family=False):
    """判断脚本几何参数中是否显式给出了第 index 个端口（S2+）的独立外径/支管径。"""
    if index <= 1 or not isinstance(call, dict) or is_flange_family:
        return False
    cand_keys = ("D2", "OD2", "DB", "BR_D") if index == 2 else ("DB", "BR_D", "D" + str(index), "OD" + str(index))
    for key in cand_keys:
        if key in call:
            try:
                if float(call[key]) > 0.0:
                    return True
            except (TypeError, ValueError):
                pass
    return False


def _port_od(call, index, primary, is_flange_family=False):
    if index == 1 or is_flange_family:
        return primary
    if index == 2:
        cand_keys = ("D2", "OD2", "DB", "BR_D")
        for key in cand_keys:
            if key in call:
                try:
                    val = float(call[key])
                    if val > 0.0:
                        return val
                except (TypeError, ValueError):
                    pass
    if index >= 3:
        for key in ("DB", "BR_D", "OD" + str(index), "D" + str(index)):
            if key in call:
                try:
                    val = float(call[key])
                    if val > 0.0:
                        return val
                except (TypeError, ValueError):
                    pass
        return primary
    key = "D" + str(index)
    if key in call:
        try:
            val = float(call[key])
            if val > 0.0:
                return val
        except (TypeError, ValueError):
            pass
    return primary


def _first_float(call, keys):
    for key in keys:
        if key not in call:
            continue
        try:
            return float(call[key])
        except (TypeError, ValueError):
            continue
    return None


def _dn_for_od(od):
    for known, dn in _OD_TO_DN:
        if abs(float(od) - known) <= 0.6:
            return float(dn)
    return None


def _od_for_dn(dn):
    """按公称直径反查标准外径（存在多系列时取末尾项，对应 ISO/ASME 标准外径如 114.3/168.3）。"""
    matched = None
    for known_od, known_dn in _OD_TO_DN:
        if abs(float(dn) - known_dn) <= 0.5:
            matched = float(known_od)
    return matched


_END_TYPE_ALIASES = {
    "WAF": "WF",
    "WAFER": "WF",
    # Plant 3D 原生 DefaultConnectorsConfig.xml 不含 BW/EF/PE/THD/CL/GR，归一化到标准可连接端型
    "BW": "BV",
    "EF": "BV",
    "PE": "PL",
    "THD": "THDF",
    "CL": "TC",
    "GR": "GRV",
}


def _end_type(spec, row, index, fallback_end=None):
    key = "EndType" if index == 1 else "EndType" + str(index)
    text = _cell(row, key)
    if text:
        return _END_TYPE_ALIASES.get(text.upper(), text)
    # 副端口未显式指定 EndType2..4 时继承主端口 EndType，避免误回退到类别默认端型（如 BV/FL/SW）
    return fallback_end or spec["end"]


def _coerce(typ, raw):
    if typ in _NUMERIC:
        return float(_clean_num(raw))
    if typ == "INT":
        return int(float(_clean_num(raw)))
    if typ == "ENUM":
        return int(float(_clean_num(raw)))
    if typ == "BOOL":
        return str(raw).strip().lower() in ("1", "true", "yes", "y")
    text = str(raw).strip().replace(",", " ").replace("=", " ")
    return text


def _format_param(typ, value):
    if typ == "BOOL":
        return "1" if value else "0"
    if typ in _NUMERIC:
        return _num(value)
    if typ in ("INT", "ENUM"):
        return str(int(value))
    return str(value)


def _clean_num(raw):
    text = str(raw).strip().replace(" ", "")
    text = re.sub(r"^[Mm](?=\d)", "", text)
    match = re.match(r"^[+-]?\d+(?:\.\d+)?", text)
    if not match:
        raise ValueError("不是数字: " + str(raw))
    return match.group(0)


def _optional_float(raw):
    if raw is None or str(raw).strip() == "":
        return None
    return float(_clean_num(raw))


def _num(value):
    number = float(value)
    text = ("%.6f" % number).rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"
