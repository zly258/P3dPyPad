# -*- coding: utf-8 -*-
"""对 suspect 自动三分级：
B 组（Manifold 真 bug，必须修）：MF 体积更小 且 MF bbox 在任一轴明显收缩（部件丢失）
A 组（OCC 丢料，Manifold 为真值）：MF 体积更大 且 MF bbox 扩张
C 组（切割特征差）：其余（体积差主要来自"该切的没切"，bbox 不明显收缩）
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
rep = json.load(open(os.path.join(BASE, "compare_report.json"), encoding="utf-8"))
sus = [x for x in rep["items"] if x["level"] == "suspect"]
gmap = {}
for line in open(os.path.join(BASE, "golden_occ.jsonl"), encoding="utf-8"):
    r = json.loads(line)
    gmap[r["rel"]] = r

groups = {"B": [], "A": [], "C": []}
for x in sus:
    g = gmap.get(x["rel"], {})
    gb = g.get("bbox")
    r = json.load(open(os.path.join(BASE, "manifold_occ.jsonl"), encoding="utf-8")) if False else None
    x["occ_bbox"] = gb
    groups.setdefault("C", [])

# manifold bbox 从 manifold_occ.jsonl 读
mb = {}
for line in open(os.path.join(BASE, "manifold_occ.jsonl"), encoding="utf-8"):
    m = json.loads(line)
    mb[m["rel"]] = m

groups = {"B": [], "A": [], "C": []}
# 回归交叉检测：Round-1 基线名单里不存在、现在却 suspect 的 = 改造引入的回归，强制 B 组
r1_set = set()
r1_path = os.path.join(BASE, "suspect_list.txt")
if os.path.isfile(r1_path):
    for line in open(r1_path, encoding="utf-8"):
        r1_set.add(line.split(" | ")[0].strip())
for x in sus:
    rel = x["rel"]
    g = gmap.get(rel, {})
    m = mb.get(rel, {})
    gb, mbx = g.get("bbox"), m.get("bbox")
    ov, mv = x.get("occ_vol") or 0, x.get("mf_vol") or 0
    shrink = expand = 0.0
    if gb and mbx:
        # MF 包围盒比 OCC 收缩的量：min 轴变大 或 max 轴变小 都算收缩
        shrink = max(mbx[0] - gb[0], mbx[1] - gb[1], mbx[2] - gb[2],
                     gb[3] - mbx[3], gb[4] - mbx[4], gb[5] - mbx[5])
        expand = max(gb[0] - mbx[0], gb[1] - mbx[1], gb[2] - mbx[2],
                     mbx[3] - gb[3], mbx[4] - gb[4], mbx[5] - gb[5])
    x["mf_bbox"] = mbx
    x["mf_shrink_mm"] = round(shrink, 2)
    if r1_set and rel not in r1_set:
        x["regression"] = True
        groups["B"].append(x)          # 改造引入的回归，无论方向都必须修
    elif mv < ov and shrink > 5.0:
        groups["B"].append(x)          # Manifold 丢部件
    elif mv > ov and expand > 5.0:
        groups["A"].append(x)          # OCC 丢部件/料，MF bbox 更全
    elif mv > ov:
        groups["A"].append(x)          # 体积更大且 bbox 不缩 -> OCC 丢料
    else:
        groups["C"].append(x)          # 切割特征差，逐图裁决

for k in ("B", "A", "C"):
    print("group %s: %d" % (k, len(groups[k])))
with open(os.path.join(BASE, "suspect_groups.json"), "w", encoding="utf-8") as fp:
    json.dump(groups, fp, ensure_ascii=False, indent=1)
print("--- B 组（Manifold 真 bug，回传修复）---")
for x in sorted(groups["B"], key=lambda z: z["mf_shrink_mm"])[:30]:
    print("  %-46s occ=%12.0f mf=%12.0f shrink=%.1fmm" % (
        x["rel"].split("/")[-1], x["occ_vol"], x["mf_vol"], x["mf_shrink_mm"]))
print("--- A 组样例 ---")
for x in groups["A"][:6]:
    print("  %-46s occ=%12.0f mf=%12.0f" % (x["rel"].split("/")[-1], x["occ_vol"], x["mf_vol"]))
print("--- C 组（逐图裁决）---")
for x in groups["C"][:10]:
    print("  %-46s occ=%12.0f mf=%12.0f shrink=%.1f" % (
        x["rel"].split("/")[-1], x["occ_vol"], x["mf_vol"], x["mf_shrink_mm"]))
