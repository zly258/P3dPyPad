# -*- coding: utf-8 -*-
u"""自定义脚本注册表体检（与插件 PYCHECK 同一套判定，离线可用）。

用法：
    python tools/check_script_registry.py [CustomScripts 目录]
    python tools/check_script_registry.py <目录> --json
    python tools/check_script_registry.py <目录> --fix

检查「创建新元件 → Plant 3D 参数化图形」看不到自定义脚本的遗留问题：
  · ScriptGroup.xml 同名重复 / 悬空 / 缺条目
  · variants.map 重复 / 悬空 / 缺条目
  · variants.xml（dumpAll 生成）是否缺少 <stem>_L 文案 id
  · 缺缩略图 / 存在早于 .py 的陈旧 __pycache__ .pyc

--fix 仅对“重复/悬空”的 ScriptGroup.xml 与 variants.map 做去重清理，不能代替重新执行 PLANTREGISTERCUSTOMSCRIPTS。
"""
from __future__ import print_function

import ast
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

SG_RE = re.compile(
    r"<ScriptGroup>\s*<ScriptName>([^<]+)</ScriptName>\s*<Group>([^<]*)</Group>\s*<FirstPortEndtypes>([^<]*)</FirstPortEndtypes>\s*</ScriptGroup>",
    re.S | re.I,
)
DATA_EL_RE = re.compile(r'(<Data\s+id="[^"]*">)(.*?)(</Data>)', re.S | re.I)
BARE_AMP_RE = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)")


def _read_utf8_or_gbk(path):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8-sig"), True
    except UnicodeDecodeError:
        return raw.decode("gbk", errors="replace"), False


def _sanitize_variants_xml(text):
    fixed = [0]

    def repl(m):
        inner = m.group(2)
        new_inner = BARE_AMP_RE.sub("&amp;", inner).replace("<", "&lt;").replace(">", "&gt;")
        if new_inner != inner:
            fixed[0] += 1
        return m.group(1) + new_inner + m.group(3)

    return DATA_EL_RE.sub(repl, text), fixed[0]


def _xml_escape(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def detect_default_custom_scripts_dir():
    r"""自动探测本机 Plant 3D (2027..2019) 的 CPak Common\CustomScripts 目录。"""
    for env_key in ("P3D_CUSTOM_SCRIPTS_DIR",):
        v = os.environ.get(env_key)
        if v and os.path.isdir(v):
            return v
    for env_key in ("P3D_CPAK_DIR", "PLANT3D_CONTENT_DIR"):
        v = os.environ.get(env_key)
        if v:
            cand = os.path.join(v, "CustomScripts")
            if os.path.isdir(cand):
                return cand
            cand2 = os.path.join(v, "CPak Common", "CustomScripts")
            if os.path.isdir(cand2):
                return cand2
    drive = os.environ.get("SystemDrive", "C:") + "\\"
    for year in ("2027", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019"):
        cand = os.path.join(drive, "AutoCAD Plant 3D %s Content" % year, "CPak Common", "CustomScripts")
        if os.path.isdir(cand):
            return cand
    return os.path.join(drive, "AutoCAD Plant 3D 2027 Content", "CPak Common", "CustomScripts")


def _walk_py(root):
    if not root or not os.path.isdir(root):
        return
    for dp, _dn, fn in os.walk(root):
        if "__pycache__" in dp.lower():
            continue
        for f in fn:
            if f.lower().endswith(".py") and not f.startswith("_") and f.lower() != "sitecustomize.py":
                yield os.path.join(dp, f), f[:-3]


def _stems(root):
    return set(stem for _path, stem in _walk_py(root))


def _catalog_entries(root):
    """返回 [(path, stem)]，仅包含带 @activate 的可注册脚本（不含 DEV_PROXY）。"""
    out = []
    seen = set()
    for path, stem in _walk_py(root):
        low = stem.lower()
        if low == "dev_proxy" or low in seen:
            continue
        try:
            text = open(path, "r", encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if "@activate" in text.lower():
            seen.add(low)
            out.append((path, stem))
    return out


def _catalog(root):
    """带 @activate 的脚本才该出现在「创建新元件」。DEV_PROXY 是热重载外壳，不算。"""
    return set(stem for _path, stem in _catalog_entries(root))


def _count_stale_pyc(root):
    """仅当对应 .py 存在且 .pyc 修改时间早于 .py 时才计为过期缓存。"""
    stale = 0
    if not root or not os.path.isdir(root):
        return 0
    for dp, _dn, fn in os.walk(root):
        if os.path.basename(dp).lower() != "__pycache__":
            continue
        parent = os.path.dirname(dp)
        for f in fn:
            if not f.lower().endswith(".pyc"):
                continue
            dot = f.find(".")
            if dot <= 0:
                continue
            py_path = os.path.join(parent, f[:dot] + ".py")
            if not os.path.isfile(py_path):
                continue
            try:
                if os.path.getmtime(os.path.join(dp, f)) < os.path.getmtime(py_path):
                    stale += 1
            except OSError:
                pass
    return stale


def _has_thumb(root, py_path, stem):
    """先看脚本所在分类子目录，再看 CustomScripts 根目录（与 C# CustomScriptRegistry.Analyze 对齐）。"""
    script_dir = os.path.dirname(py_path)
    for folder in (script_dir, root):
        if not folder or not os.path.isdir(folder):
            continue
        for suffix in ("_200.png", "_640.png"):
            if os.path.isfile(os.path.join(folder, stem + suffix)):
                return True
    return False


def _check_script_decorators(cat_entries):
    """静态检查可注册脚本的 @activate 导入遮蔽、Ports 类型、装饰器顺序、保留参数与 XML 转义隐患。"""
    stats = {
        "missing_custom_import": [],
        "shadowed_custom_import": [],
        "activate_not_top": [],
        "non_str_ports": [],
        "group_after_param": [],
        "reserved_id_param": [],
        "xml_unsafe_tooltip": [],
    }
    for py_path, stem in cat_entries:
        try:
            src = open(py_path, "r", encoding="utf-8-sig", errors="ignore").read()
            tree = ast.parse(src, filename=py_path)
        except Exception:
            continue
        custom_line = None
        prim_line = None
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                names = [a.name for a in node.names]
                if mod == "varmain.custom" and ("*" in names or "activate" in names):
                    custom_line = getattr(node, "lineno", 0)
                elif mod == "varmain.primitiv" and "*" in names:
                    prim_line = getattr(node, "lineno", 0)
        has_activate = False
        for node in tree.body:
            if not isinstance(node, ast.FunctionDef) or not node.decorator_list:
                continue
            dec_names = []
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                    dec_names.append(dec.func.id)
                    if dec.func.id == "activate":
                        has_activate = True
                        for kw in dec.keywords:
                            if kw.arg == "Ports" and isinstance(kw.value, ast.Constant) and not isinstance(kw.value.value, str):
                                stats["non_str_ports"].append(stem)
                    elif dec.func.id == "param":
                        for kw in dec.keywords:
                            if kw.arg == "ID":
                                stats["reserved_id_param"].append(stem)
                    if dec.func.id in ("activate", "group", "param", "enum"):
                        for kw in dec.keywords:
                            if kw.arg in ("TooltipShort", "TooltipLong") and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                                if any(ch in kw.value.value for ch in ("&", "<", ">")):
                                    stats["xml_unsafe_tooltip"].append(stem)
                elif isinstance(dec, ast.Name):
                    dec_names.append(dec.id)
                    if dec.id == "activate":
                        has_activate = True
            if "activate" in dec_names:
                if dec_names[0] != "activate":
                    stats["activate_not_top"].append(stem)
                if "group" in dec_names and "param" in dec_names and dec_names.index("group") > dec_names.index("param"):
                    stats["group_after_param"].append(stem)
        if has_activate:
            if custom_line is None:
                stats["missing_custom_import"].append(stem)
            elif prim_line is not None and custom_line < prim_line:
                stats["shadowed_custom_import"].append(stem)
    return {k: sorted(set(v)) for k, v in stats.items()}


def analyze(root):
    stamps = _stems(root)
    cat_entries = _catalog_entries(root)
    catalog = set(stem for _p, stem in cat_entries)
    stamps_lower = set(s.lower() for s in stamps)
    catalog_lower = set(s.lower() for s in catalog)
    rep = {"dir": root, "script_count": len(stamps), "catalog_count": len(catalog), "issues": []}
    issues = rep["issues"]

    def add(sev, code, msg):
        issues.append({"severity": sev, "code": code, "message": msg})

    if not root or not os.path.isdir(root):
        add("error", "NO_DIR", "找不到 CustomScripts 目录：%s" % (root or "(null)"))
        rep["error_count"] = 1
        rep["ok"] = False
        return rep

    sg = os.path.join(root, "ScriptGroup.xml")
    if os.path.isfile(sg):
        txt = open(sg, "r", encoding="utf-8", errors="ignore").read()
        names = [m.group(1).strip() for m in SG_RE.finditer(txt)]
        uniq = set(n.lower() for n in names)
        rep.update(sg_entries=len(names), sg_unique=len(uniq), sg_dup=len(names) - len(uniq))
        rep["sg_dangling"] = len(set(n.lower() for n in names if n.lower() not in stamps_lower and n.lower() not in catalog_lower))
        rep["sg_missing"] = len([s for s in catalog if s.lower() not in uniq])
        if rep["sg_dup"]:
            add("error", "SCRIPTGROUP_DUP",
                "ScriptGroup.xml 重复条目：共 %d 条 / 去重 %d 个 → 重复 %d 条" % (len(names), len(uniq), rep["sg_dup"]))
        if rep["sg_dangling"]:
            add("warn", "SCRIPTGROUP_DANGLING", "ScriptGroup.xml 悬空条目 %d" % rep["sg_dangling"])
        if rep["sg_missing"]:
            add("error", "SCRIPTGROUP_MISSING", "ScriptGroup.xml 缺 %d 个脚本条目" % rep["sg_missing"])
    else:
        add("error", "SCRIPTGROUP_NONE", "缺少 ScriptGroup.xml")

    mp = os.path.join(root, "variants.map")
    if os.path.isfile(mp):
        mp_text, mp_is_utf8 = _read_utf8_or_gbk(mp)
        rep["map_utf8"] = mp_is_utf8
        if not mp_is_utf8:
            add("error", "MAP_ENCODING", "variants.map 不是 UTF-8 编码（中文路径可能乱码，可用 --fix 转为 UTF-8）")
        keys = [l.split("=", 1)[0].strip() for l in mp_text.splitlines() if "=" in l and l.split("=", 1)[0].strip()]
        keys_lower = set(k.lower() for k in keys)
        rep["map_entries"] = len(keys)
        rep["map_dup"] = len(keys) - len(keys_lower)
        rep["map_dangling"] = len(set(k.lower() for k in keys if k.lower() not in stamps_lower and k.lower() not in catalog_lower))
        rep["map_missing"] = len([s for s in catalog if s.lower() not in keys_lower])
        if rep["map_dup"]:
            add("error", "MAP_DUP", "variants.map 重复 %d 条" % rep["map_dup"])
        if rep["map_dangling"]:
            add("warn", "MAP_DANGLING", "variants.map 悬空条目 %d" % rep["map_dangling"])
        if rep["map_missing"]:
            add("error", "MAP_MISSING", "variants.map 缺 %d 个脚本映射" % rep["map_missing"])
    else:
        add("error", "MAP_NONE", "缺少 variants.map")

    vx = os.path.join(root, "variants.xml")
    if os.path.isfile(vx):
        try:
            ET.parse(vx)
            rep["variants_xml_valid"] = True
        except Exception as ex:
            rep["variants_xml_valid"] = False
            add("error", "VARIANTS_XML_INVALID",
                "variants.xml XML 语法非法（常见原因：脚本 Tooltip 含未转义的 <、>、&）：%s" % ex)
        txt_lower = open(vx, "r", encoding="utf-8", errors="ignore").read().lower()
        miss = sum(1 for s in catalog if ('id="%s_l"' % s.lower()) not in txt_lower and ("id='%s_l'" % s.lower()) not in txt_lower)
        rep["variants_missing_ids"] = miss
        if miss:
            add("error", "VARIANTS_MISSING_IDS", "variants.xml 缺 %d 个脚本的 <名称>_L 文案 id" % miss)
    else:
        add("error", "VARIANTS_NONE", "缺少 variants.xml")

    miss_thumb = sum(1 for py_path, stem in cat_entries if not _has_thumb(root, py_path, stem))
    rep["missing_thumbnail"] = miss_thumb
    if miss_thumb:
        add("warn", "MISSING_THUMB", "有 %d 个脚本缺少 _200/_640 缩略图（不阻断注册）" % miss_thumb)

    rep["stale_pyc"] = _count_stale_pyc(root)
    if rep["stale_pyc"]:
        add("warn", "STALE_PYC", "存在 %d 个早于 .py 的陈旧 __pycache__ .pyc 缓存" % rep["stale_pyc"])

    dec_stats = _check_script_decorators(cat_entries)
    rep["decorator_checks"] = dec_stats
    if dec_stats["missing_custom_import"]:
        add("error", "MISSING_CUSTOM_IMPORT",
            "有 %d 个脚本使用 @activate 但缺少 `from varmain.custom import *`（注册将报 TypeError）：%s"
            % (len(dec_stats["missing_custom_import"]), ", ".join(dec_stats["missing_custom_import"][:5])))
    if dec_stats["shadowed_custom_import"]:
        add("error", "SHADOWED_CUSTOM_IMPORT",
            "有 %d 个脚本把 `from varmain.custom import *` 写在 `from varmain.primitiv import *` 之前（activate 被遮蔽）：%s"
            % (len(dec_stats["shadowed_custom_import"]), ", ".join(dec_stats["shadowed_custom_import"][:5])))
    if dec_stats["activate_not_top"]:
        add("error", "ACTIVATE_NOT_TOP",
            "有 %d 个脚本的 @activate 不是最顶层装饰器：%s"
            % (len(dec_stats["activate_not_top"]), ", ".join(dec_stats["activate_not_top"][:5])))
    if dec_stats["non_str_ports"]:
        add("warn", "NON_STR_PORTS",
            "有 %d 个脚本的 @activate Ports 不是字符串（2019/2026 实测不阻断注册，建议统一写字符串如 Ports=\"1\"）：%s"
            % (len(dec_stats["non_str_ports"]), ", ".join(dec_stats["non_str_ports"][:5])))
    if dec_stats["group_after_param"]:
        add("warn", "GROUP_AFTER_PARAM",
            "有 %d 个脚本的 @group 写在 @param 下方：%s"
            % (len(dec_stats["group_after_param"]), ", ".join(dec_stats["group_after_param"][:5])))
    if dec_stats["reserved_id_param"]:
        add("warn", "RESERVED_ID_PARAM",
            "有 %d 个脚本声明了保留参数名 @param(ID=...)：%s"
            % (len(dec_stats["reserved_id_param"]), ", ".join(dec_stats["reserved_id_param"][:5])))
    if dec_stats["xml_unsafe_tooltip"]:
        add("warn", "XML_UNSAFE_TOOLTIP",
            "有 %d 个脚本的 Tooltip 含未转义 < > & 字符：%s"
            % (len(dec_stats["xml_unsafe_tooltip"]), ", ".join(dec_stats["xml_unsafe_tooltip"][:5])))

    rep["error_count"] = sum(1 for i in issues if i["severity"] == "error")
    rep["ok"] = rep["error_count"] == 0
    return rep


def fix_registries(root):
    """对 ScriptGroup.xml 与 variants.map 做去重并清理悬空条目（不代替 PLANTREGISTERCUSTOMSCRIPTS）。"""
    stamps_lower = set(s.lower() for s in _stems(root))
    catalog_lower = set(s.lower() for s in _catalog(root))
    valid_lower = stamps_lower | catalog_lower
    summary = {"sg_removed": 0, "map_removed": 0, "map_reencoded": False, "variants_xml_escaped": 0}

    sg = os.path.join(root, "ScriptGroup.xml")
    if os.path.isfile(sg):
        txt = open(sg, "r", encoding="utf-8", errors="ignore").read()
        seen = set()
        kept = []
        total = 0
        for m in SG_RE.finditer(txt):
            total += 1
            name = m.group(1).strip()
            low = name.lower()
            if not name or low in seen or low not in valid_lower:
                continue
            seen.add(low)
            kept.append((name, m.group(2).strip(), m.group(3).strip()))
        summary["sg_removed"] = total - len(kept)
        if summary["sg_removed"] > 0:
            lines = ['<?xml version="1.0" encoding="utf-8"?>', "<ScriptInfo>"]
            for name, grp, endt in kept:
                lines.append("\t<ScriptGroup>")
                lines.append("\t\t<ScriptName>%s</ScriptName>" % _xml_escape(name))
                lines.append("\t\t<Group>%s</Group>" % _xml_escape(grp))
                lines.append("\t\t<FirstPortEndtypes>%s</FirstPortEndtypes>" % _xml_escape(endt))
                lines.append("\t</ScriptGroup>")
            lines.append("</ScriptInfo>")
            with open(sg, "w", encoding="utf-8-sig") as fp:
                fp.write("\n".join(lines) + "\n")

    mp = os.path.join(root, "variants.map")
    if os.path.isfile(mp):
        mp_text, mp_is_utf8 = _read_utf8_or_gbk(mp)
        raw_lines = mp_text.splitlines()
        seen = set()
        kept_lines = []
        total = 0
        for raw in raw_lines:
            line = raw.strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if not k:
                continue
            total += 1
            low = k.lower()
            if low in seen or low not in valid_lower:
                continue
            seen.add(low)
            kept_lines.append("%s=%s" % (k, v))
        summary["map_removed"] = total - len(kept_lines)
        if summary["map_removed"] > 0 or not mp_is_utf8:
            summary["map_reencoded"] = not mp_is_utf8
            with open(mp, "w", encoding="utf-8") as fp:
                fp.write("\n".join(kept_lines) + ("\n" if kept_lines else ""))

    vx = os.path.join(root, "variants.xml")
    if os.path.isfile(vx):
        vx_text = open(vx, "r", encoding="utf-8-sig", errors="replace").read()
        vx_fixed, escaped_cnt = _sanitize_variants_xml(vx_text)
        summary["variants_xml_escaped"] = escaped_cnt
        if escaped_cnt > 0:
            with open(vx, "w", encoding="utf-8-sig") as fp:
                fp.write(vx_fixed)

    return summary


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else detect_default_custom_scripts_dir()
    fix_info = None
    if "--fix" in sys.argv:
        fix_info = fix_registries(root)
    rep = analyze(root)
    if fix_info is not None:
        rep["fix"] = fix_info
    if "--json" in sys.argv:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(u"=== 自定义脚本注册表体检 ===")
        print(u"目录: %s" % rep["dir"])
        if fix_info is not None:
            print(u"已清理重复/悬空条目：ScriptGroup.xml 移除 %d 条，variants.map 移除 %d 条（仍建议在 Plant 3D 中执行 PLANTREGISTERCUSTOMSCRIPTS）。"
                  % (fix_info["sg_removed"], fix_info["map_removed"]))
        print(u"脚本数: %d（可注册 %d） | ScriptGroup: %d 条（去重 %d，重复 %d） | variants.map: %d | variants.xml 缺 id %d | 缺缩略图 %d | 陈旧 .pyc %d"
              % (rep["script_count"], rep.get("catalog_count", 0), rep.get("sg_entries", 0), rep.get("sg_unique", 0), rep.get("sg_dup", 0),
                 rep.get("map_entries", 0), rep.get("variants_missing_ids", 0), rep.get("missing_thumbnail", 0), rep.get("stale_pyc", 0)))
        if rep["ok"]:
            print(u"OK：未发现阻塞错误。若「创建新元件」仍看不到脚本，请完全退出 AutoCAD Plant 3D 再重开。")
            for it in rep["issues"]:
                print(u" [%s] %s" % (it["severity"], it["message"]))
        else:
            for it in rep["issues"]:
                print(u" [%s] %s" % (it["severity"], it["message"]))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
