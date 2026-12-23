# -*- coding: utf-8 -*-
"""生成原厂构件预览 HTML 报告。

读取提取目录的清单与 plant3d_manifold 渲染出来的预览图，输出：
  * <out>.html      单页报告（内联 CSS/JS，可离线打开）
  * <out>_data.json 卡片数据（便于二次加工）

报告特性：顶部统计、分类切换、关键字搜索、卡片网格、点击放大。
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_vendor_scripts import GROUP_CN, group_cn  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_assets")


def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build vendor preview HTML report")
    ap.add_argument("--root", required=True, help="extraction root directory")
    ap.add_argument("--previews", required=True, help="preview image directory")
    ap.add_argument("--out", required=True, help="output HTML file")
    args = ap.parse_args()

    reports = os.path.join(args.root, "reports")
    rows = read_csv(os.path.join(reports, "原厂构件清单.csv"))
    cn_map = {}
    for row in read_csv(os.path.join(reports, "原厂构件分类表.csv")):
        cn_map[row["构件名称"].lower()] = row["中文名称"]

    render_info = {}
    rp = os.path.join(args.previews, "_preview_report.json")
    if os.path.isfile(rp):
        with open(rp, "r", encoding="utf-8") as fp:
            for item in json.load(fp):
                render_info[os.path.normcase(os.path.abspath(item["script"]))] = item

    out_dir = os.path.dirname(os.path.abspath(args.out))
    cards = []
    cats = {}
    ok_count = 0
    fail_count = 0
    for row in rows:
        cat = row["分类"]
        cats[cat] = cats.get(cat, 0) + 1
        script = os.path.join(args.root, row["脚本"].replace("\\", os.sep))
        stem = os.path.splitext(os.path.basename(script))[0]
        img_abs = os.path.join(args.previews, cat, stem + "_640.png")
        has_img = os.path.isfile(img_abs)
        info = render_info.get(os.path.normcase(os.path.abspath(script)))
        if info is not None:
            ok_count += 1 if info.get("ok") else 0
            fail_count += 0 if info.get("ok") else 1
        else:
            ok_count += 1 if has_img else 0
            fail_count += 0 if has_img else 1
        cn = cn_map.get(row["构件名称"].lower(), "")
        group = row["Plant3D分组"] or ""
        card = {
            "cat": cat,
            "stem": stem,
            "cn": cn,
            "group": group_cn(group),
            "group_raw": group,
            "img": os.path.relpath(img_abs, out_dir).replace("\\", "/"),
            "has_img": has_img,
            "entities": (info or {}).get("entities", 0),
            "ports": (info or {}).get("ports", 0),
            "error": (info or {}).get("error", ""),
        }
        card["text"] = ("%s %s %s" % (stem, cn, card["group"])).lower()
        card["title"] = "%s（%s）" % (cn or card["group"] or "构件", stem)
        cards.append(card)

    with open(os.path.join(out_dir, "report_data.json"), "w", encoding="utf-8") as fp:
        json.dump(cards, fp, ensure_ascii=False, indent=1)

    with open(os.path.join(ASSETS, "report.css"), "r", encoding="utf-8") as fp:
        css = fp.read()
    with open(os.path.join(ASSETS, "report.js"), "r", encoding="utf-8") as fp:
        js = fp.read()

    parts = []
    parts.append('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">')
    parts.append("<title>Plant 3D 原厂构件预览报告</title>")
    parts.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    parts.append("<style>%s</style></head><body>" % css)
    rate = 100.0 * ok_count / max(1, len(cards))
    parts.append(
        '<header><h1>AutoCAD Plant 3D 2026 原厂构件预览报告</h1>'
        '<div class="sub">预览全部由 plant3d_manifold 离屏渲染（OCCT 着色轴测）；'
        "脚本为从安装包 variants.zip 字节码反编译得到的原厂脚本</div>"
        '<div class="stats">'
        '<div class="stat"><b>%d</b><span>构件总数</span></div>'
        '<div class="stat"><b>%d</b><span>渲染成功</span></div>'
        '<div class="stat"><b>%d</b><span>渲染失败</span></div>'
        '<div class="stat"><b>%s%%</b><span>成功率</span></div>'
        "</div></header>" % (len(cards), ok_count, fail_count, ("%.2f" % rate).rstrip("0").rstrip("."))
    )
    parts.append('<div class="toolbar">')
    parts.append('<button class="tab active" data-cat="ALL">全部 %d</button>' % len(cards))
    for cat in sorted(cats):
        label = "%s %s" % (cat, GROUP_CN.get(cat, ""))
        parts.append(
            '<button class="tab" data-cat="%s">%s %d</button>'
            % (html.escape(cat), html.escape(label), cats[cat])
        )
    parts.append('<input type="search" id="q" placeholder="搜索构件名 / 中文名 / 分组…">')
    parts.append('<span class="note">当前显示 <b id="shown">0</b> 个</span>')
    parts.append("</div><main><div class=\"grid\">")

    for card in cards:
        if card["has_img"]:
            img = '<img loading="lazy" src="%s" alt="%s">' % (
                html.escape(card["img"]), html.escape(card["title"]))
        else:
            img = '<div class="empty">无预览</div>'
        extra = ""
        if card["entities"]:
            extra = " · 实体 %d / 端口 %d" % (card["entities"], card["ports"])
        meta = (
            '<div class="meta"><div class="cn">%s</div>'
            '<div class="en">%s</div><div class="tag">%s%s</div></div>'
            % (
                html.escape(card["cn"] or card["group"] or "—"),
                html.escape(card["stem"]),
                html.escape(card["group"]),
                extra,
            )
        )
        cls = "card" if card["has_img"] else "card failed"
        parts.append(
            '<div class="%s" data-cat="%s" data-text="%s" data-title="%s">%s%s</div>'
            % (
                cls,
                html.escape(card["cat"]),
                html.escape(card["text"]),
                html.escape(card["title"]),
                img,
                meta,
            )
        )
    parts.append("</div></main>")
    parts.append('<div id="lightbox"><div><img src=""><div class="cap"></div></div></div>')
    parts.append("<script>%s</script></body></html>" % js)

    os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))
    print("report -> %s (%d cards, %d ok, %d fail)"
          % (args.out, len(cards), ok_count, fail_count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
