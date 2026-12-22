# -*- coding: utf-8 -*-
"""三方裁决：真机 Plant 3D (ACIS) vs OCC 仿真 vs Manifold 仿真。

真机 batch_report.json 的 results[].bbox（ACIS_ALIGN 参数，与基线同参）为权威值。
对每个 suspect 脚本计算 bbox 中心/尺寸与 ACIS 的偏差，判定谁更接近真机：
  - |mf-acis| <= |occ-acis| * 0.5 且 mf 明显更近 -> MANIFOLD_WINS（OCC 基线错）
  - |occ-acis| <= |mf-acis| * 0.5 且 occ 明显更近 -> OCC_WINS（Manifold 真 bug，必修）
  - 其余 -> CLOSE（两者都算对，差在容差内）
输出 acis_verdict.json + 控制台摘要。
"""
import json
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(BASE))
REPORT = os.path.join(REPO, ".tmp", "p3d_batch_suspect_out", "batch_report.json")


def load_jsonl(path):
    d = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line:
            r = json.loads(line)
            d[r["rel"]] = r
    return d


def dims(bb):
    return [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]


def sorted_dims(bb):
    """旋转/平移不变签名：三边长降序。真机按端口锚点放置会改变中心甚至轴向，
    但整体包围盒的三边尺寸（对轴对齐件）是几何真值签名。"""
    return sorted(dims(bb), reverse=True)


def bbox_dev(a, b):
    """两 bbox 的归一化偏差：中心差 + 尺寸差（mm 绝对值合成）。"""
    ca = [(a[0] + a[3]) / 2, (a[1] + a[4]) / 2, (a[2] + a[5]) / 2]
    cb = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]
    dc = sum((x - y) ** 2 for x, y in zip(ca, cb)) ** 0.5
    da = dims(a)
    db = dims(b)
    dd = sum((x - y) ** 2 for x, y in zip(da, db)) ** 0.5
    return dc + dd


def dim_dev(a, b):
    """仅比三边尺寸（排序后），忽略摆放原点/朝向。"""
    sa, sb = sorted_dims(a), sorted_dims(b)
    return sum((x - y) ** 2 for x, y in zip(sa, sb)) ** 0.5


def main():
    # 支持 CLI: compare_acis.py [report.json] [levels]
    report = sys.argv[1] if len(sys.argv) > 1 else REPORT
    levels = set((sys.argv[2] if len(sys.argv) > 2 else "suspect").split(","))
    rep = json.load(open(report, encoding="utf-8"))
    acis = {}
    for it in rep.get("results", []):
        stem = (it.get("script_name") or "").replace(".py", "")
        bb = it.get("bbox")
        if stem and bb and it.get("success"):
            acis[stem] = bb

    occ = load_jsonl(os.path.join(BASE, "golden_occ.jsonl"))
    mf = load_jsonl(os.path.join(BASE, "manifold_occ.jsonl"))
    cmprep = json.load(open(os.path.join(BASE, "compare_report.json"), encoding="utf-8"))
    sus = [x for x in cmprep["items"] if x["level"] in levels]

    verdicts = {"MANIFOLD_WINS": [], "OCC_WINS": [], "CLOSE": [], "MF_CLOSER": [],
                "OCC_CLOSER": [], "UNRELIABLE": [], "NO_ACIS": [], "ERR": []}
    for x in sus:
        rel = x["rel"]
        stem = rel.split("/")[-1][:-3]
        g, m = occ.get(rel), mf.get(rel)
        ab = acis.get(stem)
        if not ab:
            verdicts["NO_ACIS"].append(stem)
            continue
        if not g or not g.get("bbox") or not m or not m.get("bbox"):
            verdicts["ERR"].append(stem)
            continue
        # 用旋转/平移不变的三边尺寸签名比，避免真机端口锚点摆放造成的中心/轴向差异误判
        do = dim_dev(g["bbox"], ab)
        dm = dim_dev(m["bbox"], ab)
        rec = {"rel": rel, "stem": stem, "acis_dims": sorted_dims(ab),
               "occ_dims": sorted_dims(g["bbox"]), "mf_dims": sorted_dims(m["bbox"]),
               "occ_dev": round(do, 2), "mf_dev": round(dm, 2),
               "occ_vol": x.get("occ_vol"), "mf_vol": x.get("mf_vol")}
        tol = max(sum(sorted_dims(ab)) * 0.03, 8.0)  # 3% 特征尺寸 或 8mm
        if do <= tol and dm <= tol:
            verdicts["CLOSE"].append(rec)
        elif do > tol and dm > tol and abs(do - dm) <= 0.15 * max(do, dm):
            # 两者都离 ACIS 远且几乎等距 -> ACIS 参照对该脚本不可信
            # （多为端口锚点摆放/参数差异，或真机视口未框住，如 cpne 空图），不判内核对错
            verdicts["UNRELIABLE"].append(rec)
        elif dm < do * 0.5 and dm <= tol:
            verdicts["MANIFOLD_WINS"].append(rec)   # MF 贴合 ACIS，OCC 明显偏 -> OCC 基线错
        elif do < dm * 0.5 and do <= tol:
            verdicts["OCC_WINS"].append(rec)         # OCC 贴合 ACIS，MF 明显偏 -> Manifold 真 bug
        elif dm < do:
            verdicts["MF_CLOSER"].append(rec)
        else:
            verdicts["OCC_CLOSER"].append(rec)

    print("ACIS results=%d / suspects=%d" % (len(acis), len(sus)))
    for k in ("MANIFOLD_WINS", "OCC_WINS", "CLOSE", "MF_CLOSER", "OCC_CLOSER",
              "UNRELIABLE", "NO_ACIS", "ERR"):
        v = verdicts[k]
        print("%s: %d" % (k, len(v)))
    print("\n=== 真·必修：OCC_WINS（OCC 贴合 ACIS，Manifold 明显偏）===")
    for r in verdicts["OCC_WINS"]:
        print("  %-40s occ_dev=%.1f mf_dev=%.1f | occ_dims=%s mf=%s acis=%s" % (
            r["stem"], r["occ_dev"], r["mf_dev"], r["occ_dims"], r["mf_dims"], r["acis_dims"]))
    print("\n=== MANIFOLD_WINS（Manifold 贴合 ACIS，OCC 基线错，无需修）===")
    for r in verdicts["MANIFOLD_WINS"]:
        print("  %-40s occ_dev=%.1f mf_dev=%.1f" % (r["stem"], r["occ_dev"], r["mf_dev"]))
    print("\n=== UNRELIABLE（ACIS 参照对该脚本不可信，需人工看图）===")
    for r in verdicts["UNRELIABLE"]:
        print("  %-40s occ_dev=%.1f mf_dev=%.1f" % (r["stem"], r["occ_dev"], r["mf_dev"]))
    out = os.path.join(BASE, "acis_verdict.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(verdicts, fp, ensure_ascii=False, indent=1)
    print("saved ->", out)


if __name__ == "__main__":
    main()
