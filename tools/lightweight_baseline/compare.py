# -*- coding: utf-8 -*-
"""比对 golden_occ.jsonl (OCC) vs manifold_occ.jsonl (Manifold)，产出差异报告。

判定口径（对齐"效果完全一样"的可实现定义）：
- ERROR/DROP ：OCC 有几何而 Manifold 报错/空体 -> FAIL（必须修）
- VOLUME     ：相对体积差 > 1.0% -> BAD（网格离散+融合语义内正常带）；>5% -> SUSPECT（疑似建模语义偏差，回传修）
- BBOX       ：任一轴端点差 > 1.0mm -> SUSPECT；>0.2mm -> WARN
- TRIANGLES  ：仅记录分布，不判（离散策略本就不同）
- SOLIDS     ：记录 OCC n_solids vs Manifold n_solids_like（融合语义差异），不单独判
输出：tools/lightweight_baseline/compare_report.json + 控制台摘要（按类别聚合）。
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
GOLDEN = os.path.join(BASE, "golden_occ.jsonl")
MANI = os.path.join(BASE, "manifold_occ.jsonl")

VOL_BAD = 0.01       # 1% 相对体积差 -> BAD
VOL_SUSPECT = 0.05   # 5% -> SUSPECT（回传候选）
BBOX_SUSPECT = 1.0   # mm
BBOX_WARN = 0.2      # mm


def load(path):
    d = {}
    if not os.path.isfile(path):
        return d
    with open(path, "r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            d[r["rel"]] = r
    return d


def cmp_rec(g, m):
    """返回 (level, list_of_notes)"""
    if g.get("status") != "ok":
        return "skip", []
    if not m:
        return "missing", ["no manifold record yet"]
    if m.get("status") == "error":
        return "error", ["manifold runtime error: %s" % m.get("error", "")[:160]]
    if m.get("status") == "skip":
        return "skip", []
    notes = []
    level = "ok"
    gv = g.get("volume") or 0.0
    mv = m.get("volume") or 0.0
    if g.get("shape_count", 0) > 0 and mv <= 1e-9 and gv > 1e-6:
        return "error", ["EMPTY body (occ vol=%.1f -> manifold 0)" % gv]
    if abs(gv) > 1e-6:
        rel = abs(mv - gv) / abs(gv)
        if rel > VOL_SUSPECT:
            level = "suspect"
            notes.append("VOL %.1f->%.1f rel=%.1f%%" % (gv, mv, rel * 100))
        elif rel > VOL_BAD:
            if level == "ok":
                level = "bad"
            notes.append("vol rel=%.2f%%" % (rel * 100))
    gb, mb = g.get("bbox"), m.get("bbox")
    if gb and mb:
        dmax = max(abs(a - b) for a, b in zip(gb, mb))
        if dmax > BBOX_SUSPECT:
            level = "suspect"
            notes.append("BBOX dmax=%.2fmm occ=%s mf=%s" % (
                dmax, [round(x, 1) for x in gb], [round(x, 1) for x in mb]))
        elif dmax > BBOX_WARN:
            if level == "ok":
                level = "warn"
            notes.append("bbox dmax=%.2fmm" % dmax)
    if m.get("negative_volume"):
        level = "error"
        notes.append("NEGATIVE VOLUME")
    ns_o = g.get("n_solids", 0)
    ns_m = m.get("n_solids_like", 0)
    if ns_o != ns_m and ns_o and ns_m:
        notes.append("solids %d->%d" % (ns_o, ns_m))
    return level, notes


def main():
    occ = load(GOLDEN)
    mf = load(MANI)
    bycat = {}
    bad_items = []
    n = {"ok": 0, "warn": 0, "bad": 0, "suspect": 0, "error": 0, "skip": 0, "missing": 0}
    vol_rels, tri_pairs = [], []
    for rel, g in occ.items():
        if g.get("status") != "ok":
            n["skip"] += 1
            continue
        m = mf.get(rel)
        level, notes = cmp_rec(g, m)
        cat = g.get("category", "?")
        bycat.setdefault(cat, {"total": 0, "suspect": 0, "error": 0, "bad": 0, "warn": 0})
        bycat[cat]["total"] += 1
        if level in ("suspect", "error", "bad", "warn"):
            bycat[cat][level] += 1
        n[level] += 1
        if level in ("suspect", "error", "bad", "warn"):
            bad_items.append({"rel": rel, "level": level, "notes": notes,
                              "occ_vol": g.get("volume"), "mf_vol": (m or {}).get("volume"),
                              "occ_solids": g.get("n_solids"), "mf_solids": (m or {}).get("n_solids_like")})
        if g.get("volume") and m and m.get("volume"):
            vol_rels.append(abs(m["volume"] - g["volume"]) / abs(g["volume"]))
        if g.get("triangle_count") and m and m.get("triangle_count"):
            tri_pairs.append((g["triangle_count"], m["triangle_count"]))
    if vol_rels:
        vol_rels.sort()
        print("volume rel-err: median=%.4f p90=%.4f p99=%.4f max=%.4f n=%d" % (
            vol_rels[len(vol_rels)//2], vol_rels[int(len(vol_rels)*0.9)],
            vol_rels[int(len(vol_rels)*0.99)], vol_rels[-1], len(vol_rels)))
    if tri_pairs:
        ratios = sorted(a/b if b else 0 for a, b in tri_pairs if b)
        print("tri occ/mf ratio: median=%.2f p90=%.2f" % (
            ratios[len(ratios)//2], ratios[int(len(ratios)*0.9)]))
    print("counts:", json.dumps(n))
    print("\n-- categories with suspect/error --")
    for cat, s in sorted(bycat.items()):
        if s["suspect"] or s["error"]:
            print("  %-40s total=%4d err=%2d susp=%3d bad=%3d warn=%2d" % (
                cat, s["total"], s["error"], s["suspect"], s["bad"], s["warn"]))
    report = {"counts": n, "by_category": bycat, "items": bad_items[:400]}
    out = os.path.join(BASE, "compare_report.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=1)
    print("\nreport ->", out)
    print("worst 25:")
    order = {"error": 0, "suspect": 1, "bad": 2, "warn": 3}
    for it in sorted(bad_items, key=lambda x: (order.get(x["level"], 9), -abs(
            (x["occ_vol"] or 1) - (x["mf_vol"] or 0)) / max(abs(x["occ_vol"] or 1), 1)))[:25]:
        print("  [%-7s] %-58s %s" % (it["level"], it["rel"], "; ".join(it["notes"][:3])))


if __name__ == "__main__":
    main()
