# -*- coding: utf-8 -*-
"""比对设备创建包围盒（equipment_report）与脚本建模包围盒（manifold_report）。"""
import json
import sys

occ_path, eq_path = sys.argv[1], sys.argv[2]
occ = {x["name"]: x for x in json.load(open(occ_path, encoding="utf-8"))["results"]}
eq = json.load(open(eq_path, encoding="utf-8"))

print("%-34s %-26s %-26s %s" % ("name", "occ dims", "created dims", "delta%"))
bad = 0
for r in eq["results"]:
    if not r["success"] or not r.get("bbox"):
        continue
    src = occ.get(r["name"] + ".py")
    if not src or not src.get("bbox"):
        continue
    a = [abs(src["bbox"][3] - src["bbox"][0]), abs(src["bbox"][4] - src["bbox"][1]), abs(src["bbox"][5] - src["bbox"][2])]
    b = [abs(r["bbox"][3] - r["bbox"][0]), abs(r["bbox"][4] - r["bbox"][1]), abs(r["bbox"][5] - r["bbox"][2])]
    rel = [abs(x - y) / max(x, y, 1.0) * 100 for x, y in zip(a, b)]
    flag = max(rel) > 8.0
    bad += 1 if flag else 0
    print("%-34s %-26s %-26s %s%s" % (
        r["name"], "[%.1f, %.1f, %.1f]" % tuple(a), "[%.1f, %.1f, %.1f]" % tuple(b),
        "[%.1f, %.1f, %.1f]" % tuple(rel), "  <-- MISMATCH" if flag else ""))
print("mismatch:", bad)
