# -*- coding: utf-8 -*-
"""发布前数据审计与自动补全（ISO/SKEY、ItemCode、工程数据）。

在把构件写入元件库前检查每条规格行是否缺少 Plant 3D 显示/出图所需的数据：
- 必要数据（required）：DN/OD、端部形式、ISO 符号（SKEY）、ItemCode、描述、
  几何参数定义；其中可推导项可自动补全；
- 工程数据（recommended）：材质、材质代码、兼容/设计标准、压力等级、密封面、
  法兰标准、壁厚等级、重量单位等，缺失时提示人工确认并支持一键补全保守默认值。
"""

import os

from .model import (
    PLANT3D_META_FIELD_DEFS,
    apply_metadata_overrides,
    ensure_script_csv,
    inspect_script,
    normalize_iso_symbol,
)
from .policies import effective_domain, get_domain_policy

_META_LABEL_BY_KEY = {d[0]: d[3] for d in PLANT3D_META_FIELD_DEFS}
_META_CHOICES_BY_KEY = {d[0]: d[5] for d in PLANT3D_META_FIELD_DEFS}

_SOURCE_COLUMN_LABELS = {
    "iso": ("ISO 符号 / SKEY（按构件类别与端部形式自动推导）", ("IsoSymbol", "SKEY")),
    "item_code": ("物料码 ItemCode（按规格预设名补全）", ("ItemCode",)),
    "short": ("简短描述 ShortDescription", ("ShortDescription", "ShortDesc")),
    "long_desc": ("规格长描述 PartSizeLongDesc", ("PartSizeLongDesc", "LongDesc")),
}


def _source_presence(job):
    """检查脚本同名 CSV 是否显式提供了关键字段；返回 {key: 已填写行数}。"""
    import csv as _csv

    path = job.get("path") or ""
    csv_path = os.path.splitext(path)[0] + ".csv" if path else ""
    if not csv_path or not os.path.isfile(csv_path):
        return {}
    try:
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace", newline="") as fp:
            reader = _csv.DictReader(fp)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)
    except OSError:
        return {}
    lower_lookup = {str(h).strip().lower(): h for h in fieldnames if h}
    result = {}
    for key, (_label, aliases) in _SOURCE_COLUMN_LABELS.items():
        cols = [lower_lookup[a.lower()] for a in aliases if a.lower() in lower_lookup]
        if not cols:
            result[key] = 0
            continue
        filled = 0
        for row in rows:
            if any(str(row.get(c) or "").strip() for c in cols):
                filled += 1
        result[key] = filled
    return result


_ENGINEERING_FIELD_KEYS = (
    "manufacturer", "material", "material_code", "standard", "design_std",
    "design_pressure_factor", "weight_unit", "short", "flange_std", "gasket_std",
    "pressure", "facing", "schedule", "flange_thickness",
)

# 无论何种构件都建议填写的工程数据；其余字段按适用条件检查
_CORE_ENGINEERING_KEYS = ("material", "material_code", "standard", "design_std", "short")
_FLANGE_ENGINEERING_KEYS = ("pressure", "facing", "flange_std", "flange_thickness")


def _size_has_flanged_end(size):
    for end in size.get("ends") or []:
        if (end or "").upper() in ("FL", "WF"):
            return True
    return False


def _size_field_value(size, key):
    val = size.get(key)
    if isinstance(val, str):
        return val.strip()
    return val


def _job_field_stats(job):
    """统计每个工程字段在所有规格行中的填写情况。"""
    sizes = job.get("sizes") or []
    stats = {}
    for key in _ENGINEERING_FIELD_KEYS:
        total = len(sizes)
        filled = 0
        for size in sizes:
            val = _size_field_value(size, key)
            if val is not None and val != "":
                filled += 1
        stats[key] = (filled, total)
    return stats


def suggest_engineering_overrides(job):
    """给出工程数据的保守默认补全建议（仅返回当前缺失项的键值）。"""
    sizes = job.get("sizes") or []
    stats = _job_field_stats(job)
    any_flanged = any(_size_has_flanged_end(s) for s in sizes)
    has_weight = any(s.get("weight") is not None for s in sizes)
    suggest = {}

    def _needs(key):
        filled, total = stats.get(key, (0, 0))
        return total > 0 and filled == 0

    if _needs("short"):
        suggest["short"] = job.get("tooltip_short") or job.get("tooltip") or job.get("stem") or ""
    if _needs("material"):
        suggest["material"] = "CS"
    if _needs("material_code"):
        suggest["material_code"] = suggest.get("material") or "CS"
    if _needs("design_pressure_factor"):
        suggest["design_pressure_factor"] = "1.0"
    if has_weight and stats.get("weight_unit", (0, 0))[0] == 0:
        suggest["weight_unit"] = "kg"
    if any_flanged:
        if _needs("pressure"):
            suggest["pressure"] = "PN16"
        if _needs("facing"):
            suggest["facing"] = "RF"
    return {k: v for k, v in suggest.items() if v not in (None, "")}


def auto_complete_job(job, overrides=None, auto_engineering=False):
    """自动补全可推导的必要数据（原地修改 job）。

    返回 {"filled": [{"key","label","count"}], "suggested": {...}}：
    - 确定性补全：ISO/SKEY、ItemCode、ShortDescription、PartSizeLongDesc、
      MaterialCode（跟随 Material）、DesignStd（跟随 CompatibleStandard）、WeightUnit；
    - auto_engineering=True 时再把 suggest_engineering_overrides 的建议写入。
    """
    if overrides:
        apply_metadata_overrides(job, overrides)
    if auto_engineering:
        suggested = suggest_engineering_overrides(job)
        if suggested:
            apply_metadata_overrides(job, suggested)

    sizes = job.get("sizes") or []
    filled = {}

    def _note(key, label):
        slot = filled.setdefault(key, {"key": key, "label": label, "count": 0})
        slot["count"] += 1

    pnp_class = job.get("pnp_class") or ""
    stem = job.get("stem") or ""
    for size in sizes:
        preset = size.get("preset") or job.get("stem") or ""
        short = (size.get("short") or "").strip()
        if not short:
            short = (job.get("tooltip_short") or job.get("tooltip") or stem or preset)[:255]
            size["short"] = short
            _note("short", _META_LABEL_BY_KEY.get("short", "简短描述"))
        if not (size.get("long") or "").strip():
            size["long"] = (short + ", " + preset)[:255]
            _note("long_desc", "规格长描述 PartSizeLongDesc")

        if not (size.get("item_code") or "").strip():
            size["item_code"] = (preset or stem)[:255]
            _note("item_code", "物料码 ItemCode")

        old_iso = (size.get("iso") or "").strip()
        end0 = (size.get("ends") or [""])[0] if size.get("ends") else ""
        new_iso = normalize_iso_symbol(
            pnp_class=pnp_class, iso=old_iso, skey="", stem=stem, end_type=end0)
        if new_iso and (not old_iso or "SKEY=" not in old_iso.upper() or old_iso != new_iso):
            size["iso"] = new_iso[:255]
            if not old_iso or "SKEY=" not in old_iso.upper():
                _note("iso", "ISO 符号 / SKEY")

        if not (size.get("material_code") or "").strip() and (size.get("material") or "").strip():
            size["material_code"] = size.get("material")
            _note("material_code", _META_LABEL_BY_KEY.get("material_code", "材质代码"))
        if not (size.get("design_std") or "").strip() and (size.get("standard") or "").strip():
            size["design_std"] = size.get("standard")
            _note("design_std", _META_LABEL_BY_KEY.get("design_std", "设计标准"))
        if not (size.get("weight_unit") or "").strip() and size.get("weight") is not None:
            size["weight_unit"] = "kg"
            _note("weight_unit", _META_LABEL_BY_KEY.get("weight_unit", "重量单位"))

    return {
        "filled": list(filled.values()),
        "suggested": suggest_engineering_overrides(job),
    }


def audit_publish_job(job, overrides=None, auto_complete=True):
    """检查一条已解析 job 的发布数据完整性，返回审计结果。

    severity:
      - required: 缺失会显著影响 Plant 3D 中构件显示/ISO 出图（尽量自动补全）；
      - recommended: 工程数据（材质、标准、压力等级等），建议人工确认。
    """
    auto_info = {"filled": [], "suggested": {}}
    if auto_complete:
        auto_info = auto_complete_job(job, overrides=overrides, auto_engineering=False)
    elif overrides:
        apply_metadata_overrides(job, overrides)

    sizes = job.get("sizes") or []
    missing = []

    if job.get("skip_reason"):
        missing.append({
            "key": "script", "label": "脚本不可发布：%s" % job.get("skip_reason"),
            "severity": "required", "fixable": False, "count": 1, "scope": "all",
        })
        return {
            "stem": job.get("stem") or os.path.splitext(os.path.basename(job.get("path") or ""))[0],
            "path": job.get("path") or "",
            "skip_reason": job.get("skip_reason") or "",
            "auto_filled": auto_info.get("filled") or [],
            "suggested": auto_info.get("suggested") or {},
            "missing": missing,
            "ok_required": False,
            "sizes": len(sizes),
        }

    # 1. 必要数据（逐规格检查）
    req_counter = {}

    def _req(key, label, fixable, count=1):
        slot = req_counter.setdefault(key, {
            "key": key, "label": label, "severity": "required",
            "fixable": fixable, "count": 0, "scope": "all",
        })
        slot["count"] += count

    eff_dom = effective_domain(job)
    policy = get_domain_policy(eff_dom) or {}
    requires_iso = bool(policy.get("requires_iso_skey", True))
    requires_dn_od = bool(policy.get("requires_dn_od", True))
    requires_eng = bool(policy.get("requires_engineering_meta", True))

    for size in sizes:
        noms = size.get("nominals") or []
        ods = size.get("ods") or []
        nd = noms[0] if noms else 0
        od = ods[0] if ods else 0
        if requires_dn_od:
            try:
                if float(nd or 0) <= 0 or float(od or 0) <= 0:
                    _req("dn_od", "公称通径 / 外径 (DN/OD)", False)
            except (TypeError, ValueError):
                _req("dn_od", "公称通径 / 外径 (DN/OD)", False)
        ends = size.get("ends") or []
        if not ends or not str(ends[0] or "").strip():
            _req("end_type", "端部形式 EndType", False)
        if not (size.get("item_code") or "").strip():
            _req("item_code", "物料码 ItemCode", True)
        if not (size.get("short") or "").strip():
            _req("short", _META_LABEL_BY_KEY.get("short", "简短描述"), True)
        if not (size.get("long") or "").strip():
            _req("long_desc", "规格长描述 PartSizeLongDesc", True)
        if requires_iso:
            iso = (size.get("iso") or "").strip()
            if not iso or "SKEY=" not in iso.upper():
                _req("iso", "ISO 符号 / SKEY", True)
        if job.get("params") and not (size.get("param_def") or "").strip():
            _req("param_def", "几何参数定义 ParamDefinition", False)

    for slot in req_counter.values():
        if slot["count"] >= len(sizes) and len(sizes) > 0:
            slot["scope"] = "all"
        else:
            slot["scope"] = "partial"
        missing.append(slot)

    # 2. 工程数据（建议确认；紧固件/垫片与执行机构按域策略豁免）
    if requires_eng:
        stats = _job_field_stats(job)
        any_flanged = any(_size_has_flanged_end(s) for s in sizes)
        applicable = list(_CORE_ENGINEERING_KEYS)
        if any_flanged:
            applicable.extend(_FLANGE_ENGINEERING_KEYS)
        if stats.get("weight_unit", (0, 0))[0] > 0:
            applicable.append("weight_unit")
        for key in applicable:
            filled, total = stats.get(key, (0, 0))
            if total <= 0 or filled >= total:
                continue
            label = _META_LABEL_BY_KEY.get(key, key)
            missing.append({
                "key": key,
                "label": label,
                "severity": "recommended",
                "fixable": key in ("short", "weight_unit"),
                "count": total - filled,
                "scope": "all" if filled == 0 else "partial",
            })

    # 3. 把“来源 CSV 未显式提供、由发布链路按默认规则自动补全”的项也报告出来
    present = _source_presence(job)
    if present and sizes:
        already = {f["key"]: f for f in auto_info.get("filled") or []}
        for key, (label, _cols) in _SOURCE_COLUMN_LABELS.items():
            if key == "iso" and not requires_iso:
                continue
            if key == "iso":
                count = present.get("iso", 0)
            elif key == "short":
                count = present.get("short", 0)
            elif key == "long_desc":
                count = present.get("long_desc", 0)
            else:
                count = present.get("item_code", 0)
            missing_rows = max(0, len(sizes) - int(count or 0))
            if missing_rows <= 0:
                continue
            slot = already.get(key)
            if slot is None:
                slot = {"key": key, "label": label, "count": missing_rows, "source_derived": True}
                auto_info.setdefault("filled", []).append(slot)
            elif missing_rows > int(slot.get("count") or 0):
                slot["count"] = missing_rows
                slot["source_derived"] = True

    ok_required = not any(m["severity"] == "required" for m in missing)
    return {
        "stem": job.get("stem") or os.path.splitext(os.path.basename(job.get("path") or ""))[0],
        "path": job.get("path") or "",
        "skip_reason": job.get("skip_reason") or "",
        "auto_filled": auto_info.get("filled") or [],
        "suggested": auto_info.get("suggested") or {},
        "missing": missing,
        "ok_required": ok_required,
        "sizes": len(sizes),
    }


def audit_publish_script(path, overrides=None):
    """对单个脚本执行 inspect + 发布数据审计（供 GUI 发布前预检）。"""
    job = inspect_script(path, auto_generate_sizes=True)
    if job.get("skip_reason") == "没有同名 CSV":
        try:
            generated = ensure_script_csv(path)
            if generated and os.path.isfile(generated):
                job = inspect_script(path, auto_generate_sizes=True)
        except Exception:
            pass
    return audit_publish_job(job, overrides=overrides)


def audit_publish_paths(paths, overrides=None, on_progress=None, token=None):
    """批量审计发布脚本；返回 (audit_results, aggregate)。

    aggregate = {
        "scripts": n, "auto_filled": {key: {key,label,count}},
        "required": {key: {key,label,fixable,count,scope,scripts}},
        "recommended": {...}, "suggested": {override_key: value},
        "ok_required": bool,
    }
    """
    results = []
    aggregate = {
        "scripts": 0, "auto_filled": {}, "required": {}, "recommended": {},
        "suggested": {}, "ok_required": True,
    }
    total = len(paths or [])
    for idx, path in enumerate(paths or [], 1):
        if token is not None:
            token.check()
        if on_progress:
            on_progress((idx, total, os.path.basename(path)))
        res = audit_publish_script(path, overrides=overrides)
        results.append(res)
        aggregate["scripts"] += 1
        if not res.get("ok_required"):
            aggregate["ok_required"] = False
        for filled in res.get("auto_filled") or []:
            slot = aggregate["auto_filled"].setdefault(
                filled["key"], {"key": filled["key"], "label": filled["label"], "count": 0})
            slot["count"] += int(filled.get("count") or 0)
        for miss in res.get("missing") or []:
            bucket = "required" if miss.get("severity") == "required" else "recommended"
            slot = aggregate[bucket].setdefault(miss["key"], {
                "key": miss["key"], "label": miss["label"],
                "fixable": miss.get("fixable", False), "count": 0,
                "scope": miss.get("scope", "partial"), "scripts": 0,
                "script_stems": [],
            })
            slot["count"] += int(miss.get("count") or 0)
            slot["scripts"] += 1
            stem = res.get("stem") or ""
            if stem and stem not in slot["script_stems"]:
                slot["script_stems"].append(stem)
        for k, v in (res.get("suggested") or {}).items():
            aggregate["suggested"].setdefault(k, v)
    return results, aggregate
