# -*- coding: utf-8 -*-
"""Plant 3D 元件发布域策略表（DOMAIN_POLICIES）与目标库兼容路由。

作为 publish / store / audit / GUI 的单一真源，集中定义每一类元件：
- 应写入哪个默认库、文件后缀（.pcat / .acat / .peqx）、ContentType；
- 是否强制锁定原厂库（如 Nozzle -> NOZZLE Catalog.acat，Actuator -> Actuator Catalog.acat）；
- 是否需要 ISO/SKEY、是否豁免非紧固件工程字段检查、是否允许写入普通 .pspc 等级库；
- 跨领域混批时的分桶路由与错库硬门禁校验。
"""

import os
import sqlite3

# 紧固件与密封件的 PnPClassName（物理存储仍归 piping 库，但校验策略独立）
FASTENER_CLASSES = frozenset({"Gasket", "BoltSet"})

DOMAIN_POLICIES = {
    "piping": {
        "label": "配管 / 管件 / 阀门",
        "file_ext": ".pcat",
        "default_catalog_file": "CustomParts Metric Catalog.pcat",
        "default_catalog_name": "CustomParts Metric Catalog",
        "content_type": "Standard",
        "locked_target": False,
        "allow_custom_catalog": True,
        "supports_spec": True,
        "requires_iso_skey": True,
        "requires_engineering_meta": True,
        "requires_dn_od": True,
        "skip_message": "",
    },
    "fasteners": {
        "label": "紧固件 / 垫片",
        "file_ext": ".pcat",
        "default_catalog_file": "CustomParts Metric Catalog.pcat",
        "default_catalog_name": "CustomParts Metric Catalog",
        "content_type": "Standard",
        "locked_target": False,
        "allow_custom_catalog": True,
        "supports_spec": True,
        "requires_iso_skey": True,
        "requires_engineering_meta": False,
        "requires_dn_od": True,
        "skip_message": "",
    },
    "instrumentation": {
        "label": "仪表",
        "file_ext": ".pcat",
        "default_catalog_file": "Instrumentation Metric.pcat",
        "default_catalog_name": "Instrumentation Metric",
        "content_type": "Standard",
        "locked_target": False,
        "allow_custom_catalog": True,
        "supports_spec": False,
        "requires_iso_skey": True,
        "requires_engineering_meta": True,
        "requires_dn_od": True,
        "skip_message": "",
    },
    "support": {
        "label": "支吊架",
        "file_ext": ".acat",
        "default_catalog_file": "SUPPORTS Catalog metric.acat",
        "default_catalog_name": "SUPPORTS Catalog metric",
        "content_type": "Pipe Supports",
        "locked_target": False,
        "allow_custom_catalog": True,
        "supports_spec": True,
        "requires_iso_skey": True,
        "requires_engineering_meta": True,
        "requires_dn_od": True,
        "skip_message": "",
    },
    "nozzle": {
        "label": "设备管嘴 / 人孔 / 手孔",
        "file_ext": ".acat",
        "default_catalog_file": "NOZZLE Catalog.acat",
        "default_catalog_name": "NOZZLE Catalog",
        "content_type": "Equipment",
        "locked_target": True,
        "allow_custom_catalog": False,
        "supports_spec": False,
        "requires_iso_skey": False,
        "requires_engineering_meta": True,
        "requires_dn_od": True,
        "skip_message": "",
    },
    "actuator": {
        "label": "阀门执行机构",
        "file_ext": ".acat",
        "default_catalog_file": "Actuator Catalog.acat",
        "default_catalog_name": "Actuator Catalog",
        "content_type": "Valve Actuators",
        "locked_target": True,
        "allow_custom_catalog": False,
        "supports_spec": False,
        "requires_iso_skey": False,
        "requires_engineering_meta": False,
        "requires_dn_od": False,
        "skip_message": "",
    },
    "equipment": {
        "label": "设备模板 (.peqx)",
        "file_ext": ".peqx",
        "default_catalog_file": "",
        "default_catalog_name": "",
        "content_type": "Equipment",
        "locked_target": False,
        "allow_custom_catalog": False,
        "supports_spec": False,
        "requires_iso_skey": False,
        "requires_engineering_meta": False,
        "requires_dn_od": False,
        "skip_message": "设备脚本请在「发布设备」页发布 (.peqx)",
    },
    "structure": {
        "label": "结构钢",
        "file_ext": ".acat",
        "default_catalog_file": "Structural Catalog.acat",
        "default_catalog_name": "Structural Catalog",
        "content_type": "Structural",
        "locked_target": True,
        "allow_custom_catalog": False,
        "supports_spec": False,
        "requires_iso_skey": False,
        "requires_engineering_meta": False,
        "requires_dn_od": False,
        "skip_message": "结构钢不进管道/支吊架元件库",
    },
}

# 锁定原厂库的预期 domain 映射（小写文件名 -> domain）
LOCKED_DOMAIN_BY_FILE = {
    "nozzle catalog.acat": "nozzle",
    "actuator catalog.acat": "actuator",
    "structural catalog.acat": "structure",
}

# 存储时 fasteners 与 piping 共用同一 .pcat 写会话
STORAGE_DOMAIN_ALIAS = {
    "fasteners": "piping",
}


def effective_domain(job):
    """返回参与策略校验与审计的逻辑域（Gasket/BoltSet 细分为 fasteners）。"""
    if not job:
        return "piping"
    pnp_class = str(job.get("pnp_class") or "").strip()
    if pnp_class in FASTENER_CLASSES:
        return "fasteners"
    dom = str(job.get("domain") or "").strip().lower()
    if dom:
        return dom
    return "piping"


def storage_domain(domain):
    """把逻辑域映射回 store._DOMAINS 的物理存储域。"""
    dom = str(domain or "").strip().lower()
    return STORAGE_DOMAIN_ALIAS.get(dom, dom)


def get_domain_policy(domain):
    """获取指定域的策略字典，未知域返回 None。"""
    key = str(domain or "").strip().lower()
    return DOMAIN_POLICIES.get(key)


def read_catalog_content_type(catalog_path):
    """只读读取 SQLite 元件库的 RepositoryDescriptor.ContentType，失败返回空串。"""
    if not catalog_path or not os.path.isfile(catalog_path):
        return ""
    try:
        uri = "file:%s?mode=ro" % os.path.abspath(catalog_path).replace("\\", "/")
        con = sqlite3.connect(uri, uri=True)
        try:
            row = con.execute("SELECT ContentType FROM RepositoryDescriptor LIMIT 1").fetchone()
            return str(row[0]).strip() if row and row[0] else ""
        finally:
            con.close()
    except sqlite3.Error:
        return ""


def check_catalog_compatibility(domain, catalog_file, actual_content_type=""):
    """校验脚本域与目标元件库是否兼容。

    返回 (ok: bool, reason: str, recommended_catalog_file: str)。
    """
    dom = str(domain or "").strip().lower()
    policy = get_domain_policy(dom)
    if policy is None:
        return False, "未知元件域: %s" % (dom or "(空)"), ""

    base = os.path.basename(catalog_file or "").strip()
    base_lower = base.lower()
    ext = os.path.splitext(base_lower)[1]
    recommended = policy["default_catalog_file"]

    if dom in ("equipment", "structure"):
        return False, policy["skip_message"], recommended

    if not base:
        return True, "", recommended

    # 1. 目标库本身是受保护的专域库（NOZZLE / Actuator / Structural），禁止其他域混入
    locked_owner = LOCKED_DOMAIN_BY_FILE.get(base_lower)
    if locked_owner and storage_domain(dom) != locked_owner:
        owner_label = DOMAIN_POLICIES[locked_owner]["label"]
        return (
            False,
            "%s 仅允许写入「%s」，当前构件属于「%s」，请改用 %s"
            % (base, owner_label, policy["label"], recommended),
            recommended,
        )

    # 2. 当前域强制锁定目标库（如 Nozzle -> NOZZLE Catalog.acat）
    if policy["locked_target"] and base_lower != recommended.lower():
        return (
            False,
            "「%s」必须写入 %s（ContentType=%s），不能写入 %s"
            % (policy["label"], recommended, policy["content_type"], base),
            recommended,
        )

    # 3. 扩展名校验：
    #    - 专域库（locked_target=True）已在上面校验精确文件名；
    #    - support 允许写入自建 .pcat 或 .acat（Plant 3D 支持自定义支吊架库，仅禁止写进其他专域 .acat）；
    #    - piping / fasteners / instrumentation 必须是 .pcat。
    expected_ext = policy["file_ext"]
    if dom == "support":
        if ext not in (".acat", ".pcat"):
            return (
                False,
                "「%s」需要 .acat 或自建 .pcat 元件库，当前所选 %s 后缀不匹配，建议使用 %s"
                % (policy["label"], base, recommended),
                recommended,
            )
    elif expected_ext and ext != expected_ext:
        return (
            False,
            "「%s」需要 %s 元件库，当前所选 %s 后缀不匹配，建议使用 %s"
            % (policy["label"], expected_ext, base, recommended),
            recommended,
        )

    # 4. 已存在库的 ContentType 强校验（防止往伪装后缀或错域库中混写）
    ct = str(actual_content_type or "").strip()
    expected_ct = policy["content_type"]
    if ct and expected_ct and ct.lower() != expected_ct.lower():
        # 兼容部分旧用户库将支吊架/仪表暂存为 Standard 的情况：仅在专域强冲突时拦截
        if ct.lower() in ("equipment", "valve actuators", "structural") or policy["locked_target"]:
            return (
                False,
                "目标库 %s 的 ContentType=%s 与「%s」要求的 %s 不匹配，建议使用 %s"
                % (base, ct, policy["label"], expected_ct, recommended),
                recommended,
            )

    return True, "", recommended


def resolve_target_catalog(domain, requested_catalog_file="", content_dir="", auto_route_locked=False):
    """为单个脚本解析最终目标元件库文件名。

    返回 (catalog_file, catalog_name, error_reason)。
    """
    dom = str(domain or "").strip().lower()
    policy = get_domain_policy(dom)
    if policy is None:
        return "", "", "未知元件域: %s" % (dom or "(空)")
    if dom in ("equipment", "structure"):
        return "", "", policy["skip_message"]

    req = os.path.basename(requested_catalog_file or "").strip()
    if not req:
        target = policy["default_catalog_file"]
        return target, policy["default_catalog_name"], ""

    full = os.path.join(content_dir, req) if content_dir else ""
    actual_ct = read_catalog_content_type(full) if full else ""
    ok, reason, rec = check_catalog_compatibility(dom, req, actual_content_type=actual_ct)
    if ok:
        return req, os.path.splitext(req)[0], ""
    if auto_route_locked and rec:
        return rec, os.path.splitext(rec)[0], ""
    return "", "", reason


def bucket_jobs_by_target(jobs, requested_catalog_file="", content_dir=""):
    """把一批脚本按目标元件库自动分桶，供 GUI 预览分流与冲突提示。

    返回字典：
      {
        "buckets": [{"catalog_file": ..., "domain": ..., "label": ..., "jobs": [...], "auto_routed": bool}],
        "blocked": [{"job": ..., "reason": ..., "recommended": ...}],
      }
    """
    req = os.path.basename(requested_catalog_file or "").strip()
    buckets = {}
    blocked = []
    for job in jobs:
        if job.get("skip_reason"):
            blocked.append({"job": job, "reason": job["skip_reason"], "recommended": ""})
            continue
        eff = effective_domain(job)
        sdom = storage_domain(eff)
        policy = get_domain_policy(eff)
        if policy is None:
            blocked.append({"job": job, "reason": "未知元件域: %s" % eff, "recommended": ""})
            continue
        if eff in ("equipment", "structure"):
            blocked.append({"job": job, "reason": policy["skip_message"], "recommended": policy["default_catalog_file"]})
            continue

        full = os.path.join(content_dir, req) if (content_dir and req) else ""
        actual_ct = read_catalog_content_type(full) if full else ""
        ok, _reason, rec = check_catalog_compatibility(eff, req, actual_content_type=actual_ct)
        if req and ok:
            target_file = req
            auto_routed = False
        else:
            target_file = rec or policy["default_catalog_file"]
            auto_routed = bool(req)

        key = os.path.normcase(target_file)
        slot = buckets.get(key)
        if slot is None:
            slot = {
                "catalog_file": target_file,
                "catalog_name": os.path.splitext(target_file)[0],
                "domain": sdom,
                "label": policy["label"],
                "labels": [policy["label"]],
                "jobs": [],
                "auto_routed": auto_routed,
            }
            buckets[key] = slot
        elif policy["label"] not in slot["labels"]:
            slot["labels"].append(policy["label"])
            slot["label"] = " / ".join(slot["labels"])
        slot["jobs"].append(job)
        if auto_routed:
            slot["auto_routed"] = True

    return {
        "buckets": list(buckets.values()),
        "blocked": blocked,
    }
