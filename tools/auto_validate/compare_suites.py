# -*- coding: utf-8 -*-
"""三端几何比对：Manifold / Plant 3D 2019 / Plant 3D 2026。

每个脚本取模型包围盒，比较三端的三个方向尺寸：
  - 退化件：最小方向 >= 0 但远小于最大方向（片状/线状），出图必然空白；
  - 缩径/炸开：任一端某方向尺寸与其余两端相差超过阈值（默认 8%）。

用法：
    python tools/auto_validate/compare_suites.py --manifold test_output/manifold_x --p2019 test_output/p2019 \
        --p2026 test_output/p2026 --output-dir test_output/compare_x
"""

from __future__ import annotations

import argparse
import json
import os
import sys

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
if CUR_DIR not in sys.path:
    sys.path.insert(0, CUR_DIR)


def _load_json(path):
    with open(path, "r", encoding="utf-8") as fp:
        return json.load(fp)


def _idx(results, key):
    out = {}
    for item in results or []:
        name = item.get("name") or item.get("script_name") or ""
        if not name:
            path = item.get("script") or item.get("script_path") or ""
            name = os.path.basename(path)
        out[name] = item
    return out


def _dims(bbox):
    if not bbox or len(bbox) != 6:
        return None
    return [abs(bbox[3] - bbox[0]), abs(bbox[4] - bbox[1]), abs(bbox[5] - bbox[2])]


def _degenerate(dims, abs_min=0.35, ratio_min=0.004):
    if not dims:
        return False
    lo = min(dims)
    hi = max(dims)
    return lo < abs_min or (hi > 0 and lo / hi < ratio_min)


def _compare_dims(base, other, tol):
    """返回 true 表示超出容差。"""
    if not base or not other:
        return False
    for a, b in zip(base, other):
        scale = max(abs(a), abs(b), 1.0)
        if abs(a - b) / scale > tol:
            return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="三端包围盒比对")
    parser.add_argument("--manifold", required=True, help="Manifold 端输出目录（含 manifold_report.json）")
    parser.add_argument("--p2019", required=True, help="2019 输出目录（含 batch_report.json）")
    parser.add_argument("--p2026", required=True, help="2026 输出目录（含 batch_report.json）")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--tolerance", type=float, default=0.08)
    args = parser.parse_args(argv)

    mf_root = args.manifold
    mf_rep = _load_json(os.path.join(mf_root, "manifold_report.json"))
    mf = _idx(mf_rep.get("results"), "name")

    layers = {}
    for label, root in (("2019", args.p2019), ("2026", args.p2026)):
        rep = _load_json(os.path.join(root, "batch_report.json"))
        layers[label] = (_idx(rep.get("results"), "script_name"), rep)

    all_names = sorted(set(mf) | set(layers["2019"][0]) | set(layers["2026"][0]))
    rows = []
    for name in all_names:
        o = mf.get(name) or {}
        a = layers["2019"][0].get(name) or {}
        b = layers["2026"][0].get(name) or {}
        o_dims = _dims(o.get("bbox")) if o.get("ok") else None
        a_dims = _dims(a.get("bbox")) if a.get("success") else None
        b_dims = _dims(b.get("bbox")) if b.get("success") else None
        flags = []
        for label, dims, ok in (("manifold", o_dims, o.get("ok")),
                                ("2019", a_dims, a.get("success")),
                                ("2026", b_dims, b.get("success"))):
            if not ok:
                flags.append("失败:" + label)
            elif _degenerate(dims):
                # Manifold 端片状退化件只影响预览，不代表真机模型错误，单列"已知限制"
                flags.append(("预览退化:manifold" if label == "manifold" else "退化:" + label))
        if o_dims and a_dims and _compare_dims(o_dims, a_dims, args.tolerance):
            flags.append("几何差异:2019")
        if o_dims and b_dims and _compare_dims(o_dims, b_dims, args.tolerance):
            flags.append("几何差异:2026")
        if a_dims and b_dims and _compare_dims(a_dims, b_dims, args.tolerance):
            flags.append("19/26不一致")
        rows.append({
            "script": name,
            "manifold_ok": bool(o.get("ok")),
            "p2019_ok": bool(a.get("success")),
            "p2026_ok": bool(b.get("success")),
            "manifold_dims": [round(v, 2) for v in o_dims] if o_dims else None,
            "p2019_dims": [round(v, 2) for v in a_dims] if a_dims else None,
            "p2026_dims": [round(v, 2) for v in b_dims] if b_dims else None,
            "flags": flags,
        })

    flagged = [r for r in rows if any(not f.startswith("预览退化") for f in r["flags"])]
    limited = [r for r in rows if "预览退化:manifold" in r["flags"] and r not in flagged]
    os.makedirs(args.output_dir, exist_ok=True)
    payload = {
        "manifold": os.path.abspath(mf_root),
        "p2019": os.path.abspath(args.p2019),
        "p2026": os.path.abspath(args.p2026),
        "tolerance": args.tolerance,
        "total": len(rows),
        "flagged": len(flagged),
        "preview_degenerate": len(limited),
        "rows": rows,
    }
    with open(os.path.join(args.output_dir, "compare_report.json"), "w", encoding="utf-8") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)

    lines = []
    lines.append("P3dPyPad 三端几何比对报告")
    lines.append("=" * 72)
    lines.append("脚本总数 : %d" % len(rows))
    lines.append("异常项   : %d" % len(flagged))
    lines.append("预览退化 : %d（Manifold 侧片状，已跳过出图）" % len(limited))
    lines.append("容差     : %.0f%%" % (args.tolerance * 100))
    lines.append("")
    if limited:
        lines.append("预览退化清单（仅影响 Manifold 缩略图，真机模型正常）")
        lines.append("-" * 72)
        for r in limited:
            lines.append("  %-30s MF=%s" % (r["script"], r["manifold_dims"]))
        lines.append("")
    lines.append("异常清单")
    lines.append("-" * 72)
    for r in flagged:
        lines.append("%-34s %s" % (r["script"], " | ".join(r["flags"])))
        lines.append("    MF  : %s" % (r["manifold_dims"] or "-"))
        lines.append("    2019: %s" % (r["p2019_dims"] or "-"))
        lines.append("    2026: %s" % (r["p2026_dims"] or "-"))
    text = "\n".join(lines) + "\n"
    with open(os.path.join(args.output_dir, "compare_report.txt"), "w", encoding="utf-8") as fp:
        fp.write(text)
    print(text)
    return 0 if not flagged else 1


if __name__ == "__main__":
    sys.exit(main())
