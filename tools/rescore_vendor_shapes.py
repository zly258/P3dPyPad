# -*- coding: utf-8 -*-
"""用已保存的最佳视角渲染图重新计算与原厂缩略图的轮廓 IoU，并重建 HTML 报告。

用途：比对渲染跑完后若发现打分逻辑有误（例如面内旋转后仍用原图求交并），
不必重新渲染（渲染耗时以小时计），直接离线重算分数并刷新报告。
"""

from __future__ import annotations

import argparse
import csv
import html
import os
import sys

import numpy as np
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from tools.compare_vendor_shapes import best_iou, silhouette, silhouette_from_array  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Rescore vendor shape comparison")
    ap.add_argument("--root", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-html", required=True)
    ap.add_argument("--worst", type=int, default=120)
    args = ap.parse_args()

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    html_dir = os.path.dirname(os.path.abspath(args.out_html))
    results = []
    for row in rows:
        vendor_path = os.path.join(args.root, row["原厂图"].replace("/", os.sep))
        ours_rel = row.get("本地图", "")
        if ours_rel:
            ours_path = os.path.join(html_dir, ours_rel.replace("/", os.sep))
        else:
            # 约定路径：<报告目录>/外形比对图/<构件名>_best.png
            ours_path = os.path.join(html_dir, "外形比对图",
                                     row["构件名称"] + "_best.png")
        if not os.path.isfile(vendor_path) or not os.path.isfile(ours_path):
            results.append(dict(row, IoU="", 状态="无可比图"))
            continue
        vendor_mask = silhouette(vendor_path)
        arr = np.asarray(Image.open(ours_path).convert("L"))
        our_mask = silhouette_from_array(arr)
        if vendor_mask is None or our_mask is None:
            results.append(dict(row, IoU="", 状态="掩膜为空"))
            continue
        iou, angle = best_iou(our_mask, vendor_mask)
        results.append(dict(row, IoU=round(iou, 4), 最佳视角=row.get("最佳视角", ""),
                            面内旋转=angle, 状态="可比"))

    fields = ["构件名称", "分类", "Plant3D分组", "IoU", "最佳视角", "面内旋转",
              "原厂图", "本地图", "状态"]
    os.makedirs(os.path.dirname(os.path.abspath(args.out_csv)), exist_ok=True)
    with open(args.out_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in fields})

    comparable = [r for r in results if r["状态"] == "可比"]
    comparable.sort(key=lambda r: float(r["IoU"]))
    buckets = {}
    for r in comparable:
        iou = float(r["IoU"])
        key = ("<0.50" if iou < 0.5 else "0.50-0.65" if iou < 0.65 else
               "0.65-0.80" if iou < 0.8 else "0.80-0.90" if iou < 0.9 else ">=0.90")
        buckets[key] = buckets.get(key, 0) + 1

    parts = [
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
        "<title>原厂外形比对报告</title>",
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<style>",
        "body{margin:0;background:#f4f6f8;color:#1f2933;font:14px/1.6 'Microsoft YaHei',sans-serif}",
        "header{background:#fff;border-bottom:1px solid #dfe4ea;padding:20px 28px}",
        "h1{margin:0 0 6px;font-size:20px}",
        ".sub{color:#6b7784;font-size:13px}",
        ".stats{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}",
        ".stat{background:#f4f6f8;border:1px solid #dfe4ea;border-radius:8px;padding:8px 14px}",
        ".stat b{display:block;font-size:18px}.stat span{color:#6b7784;font-size:12px}",
        "main{padding:18px 28px 60px}",
        ".grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}",
        ".card{background:#fff;border:1px solid #dfe4ea;border-radius:10px;padding:10px}",
        ".pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}",
        ".pair img{width:100%;background:#fff;border:1px solid #eef1f4;border-radius:6px}",
        ".cap{font-size:12px;color:#6b7784;margin:2px 0 6px}",
        ".name{font-weight:600;font-size:13px;word-break:break-all}",
        ".iou{color:#b3261e;font-weight:700}",
        "</style></head><body>",
        "<header><h1>原厂外形比对报告</h1>",
        "<div class=\"sub\">左：Plant 3D 原厂 200 档着色缩略图；右：plant3d_manifold 渲染结果。"
        "IoU 为轮廓（归一化 + 最佳面内旋转）相似度，越低说明外形差异越大。</div>",
        "<div class=\"stats\">",
        "<div class=\"stat\"><b>%d</b><span>可比构件</span></div>" % len(comparable),
    ]
    for key in ("<0.50", "0.50-0.65", "0.65-0.80", "0.80-0.90", ">=0.90"):
        parts.append("<div class=\"stat\"><b>%d</b><span>IoU %s</span></div>"
                     % (buckets.get(key, 0), key))
    parts.append("</div></header><main><div class=\"grid\">")
    for r in comparable[: args.worst]:
        parts.append(
            '<div class="card"><div class="name">%s <span class="iou">IoU %.3f</span></div>'
            '<div class="cap">%s · 方位 %s° · 面内 %s°</div>'
            '<div class="pair">'
            '<div><div class="cap">原厂</div><img src="%s" loading="lazy"></div>'
            '<div><div class="cap">本地渲染</div><img src="%s" loading="lazy"></div>'
            "</div></div>"
            % (html.escape(r["构件名称"]), float(r["IoU"]),
               html.escape(r["Plant3D分组"] or r["分类"]), r.get("最佳视角", ""),
               r.get("面内旋转", ""),
               html.escape(r["原厂图"]), html.escape(r["本地图"]))
        )
    parts.append("</div></main></body></html>")
    with open(args.out_html, "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    print("重算完成: %d 可比, 最差 IoU %.3f" % (
        len(comparable), float(comparable[0]["IoU"]) if comparable else 0.0))
    for key in ("<0.50", "0.50-0.65", "0.65-0.80", "0.80-0.90", ">=0.90"):
        print("  IoU %-9s : %d" % (key, buckets.get(key, 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
