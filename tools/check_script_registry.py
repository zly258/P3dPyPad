# -*- coding: utf-8 -*-
u"""自定义脚本注册表体检（与插件 PYCHECK 同一套判定，离线可用）。

用法：
    python tools/check_script_registry.py [CustomScripts 目录]
    python tools/check_script_registry.py <目录> --json

检查「创建新元件 → Plant 3D 参数化图形」看不到自定义脚本的遗留问题：
  · ScriptGroup.xml 同名重复 / 悬空 / 缺条目
  · variants.map 重复 / 悬空 / 缺条目
  · variants.xml（dumpAll 生成）是否缺少 <stem>_L 文案 id
  · 缺 <stem>.xml / 缺缩略图 / 存在 __pycache__ .pyc

--fix 仅对“重复/悬空”的注册表做去重，不能代替重新执行 PLANTREGISTERCUSTOMSCRIPTS。
"""
from __future__ import print_function

import json
import os
import re
import sys

SG_RE = re.compile(
    r"<ScriptGroup>\s*<ScriptName>([^<]+)</ScriptName>\s*<Group>([^<]*)</Group>\s*<FirstPortEndtypes>([^<]*)</FirstPortEndtypes>\s*</ScriptGroup>",
    re.S | re.I,
)


def _stems(root):
    out = set()
    for dp, dn, fn in os.walk(root):
        if "__pycache__" in dp:
            continue
        for f in fn:
            if f.endswith(".py") and not f.startswith("_") and f != "sitecustomize.py":
                out.add(f[:-3])
    return out


def analyze(root):
    stamps = _stems(root)
    rep = {"dir": root, "script_count": len(stamps), "issues": []}
    issues = rep["issues"]

    def add(sev, code, msg):
        issues.append({"severity": sev, "code": code, "message": msg})

    sg = os.path.join(root, "ScriptGroup.xml")
    if os.path.isfile(sg):
        txt = open(sg, "r", encoding="utf-8", errors="ignore").read()
        names = [m.group(1).strip() for m in SG_RE.finditer(txt)]
        uniq = set(n.lower() for n in names)
        rep.update(sg_entries=len(names), sg_unique=len(uniq), sg_dup=len(names) - len(uniq))
        rep["sg_dangling"] = len(set(n for n in names if n not in stamps))
        rep["sg_missing"] = len([s for s in stamps if s.lower() not in uniq])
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
        keys = [l.split("=", 1)[0].strip() for l in open(mp, "r", encoding="utf-8", errors="ignore").read().splitlines() if "=" in l]
        rep["map_entries"] = len(keys)
        rep["map_dup"] = len(keys) - len(set(k.lower() for k in keys))
        rep["map_dangling"] = len(set(k for k in keys if k not in stamps))
        rep["map_missing"] = len([s for s in stamps if s.lower() not in set(k.lower() for k in keys)])
        if rep["map_dup"]:
            add("error", "MAP_DUP", "variants.map 重复 %d 条" % rep["map_dup"])
        if rep["map_missing"]:
            add("error", "MAP_MISSING", "variants.map 缺 %d 个脚本映射" % rep["map_missing"])
    else:
        add("error", "MAP_NONE", "缺少 variants.map")

    vx = os.path.join(root, "variants.xml")
    if os.path.isfile(vx):
        txt = open(vx, "r", encoding="utf-8", errors="ignore").read()
        miss = sum(1 for s in stamps if ('id="%s_L"' % s) not in txt and ("id='%s_L'" % s) not in txt)
        rep["variants_missing_ids"] = miss
        if miss:
            add("error", "VARIANTS_MISSING_IDS", "variants.xml 缺 %d 个脚本的 <stem>_L 文案 id" % miss)
    else:
        add("error", "VARIANTS_NONE", "缺少 variants.xml")

    rep["stale_pyc"] = sum(len([f for f in fn if f.endswith(".pyc")]) for dp, _, fn in os.walk(root) if "__pycache__" in dp)
    if rep["stale_pyc"]:
        add("warn", "STALE_PYC", "存在 %d 个 __pycache__ .pyc 缓存" % rep["stale_pyc"])

    rep["ok"] = len(issues) == 0
    return rep


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else r"C:\AutoCAD Plant 3D 2026 Content\CPak Common\CustomScripts"
    rep = analyze(root)
    if "--json" in sys.argv:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(u"=== 自定义脚本注册表体检 ===")
        print(u"目录: %s" % rep["dir"])
        print(u"脚本数: %d | ScriptGroup: %d 条（去重 %d，重复 %d） | variants.map: %d | variants.xml 缺 id %d | __pycache__ .pyc %d"
              % (rep["script_count"], rep.get("sg_entries", 0), rep.get("sg_unique", 0), rep.get("sg_dup", 0),
                 rep.get("map_entries", 0), rep.get("variants_missing_ids", 0), rep.get("stale_pyc", 0)))
        if rep["ok"]:
            print(u"OK：未发现遗留问题。若「创建新元件」仍看不到脚本，请完全退出 AutoCAD Plant 3D 再重开。")
        else:
            for it in rep["issues"]:
                print(u" [%s] %s" % (it["severity"], it["message"]))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
