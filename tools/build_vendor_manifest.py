# -*- coding: utf-8 -*-
"""生成原厂提取物清单 CSV：每个构件一行，列出脚本、图片与元数据位置。"""

from __future__ import annotations

import argparse
import csv
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from tools.extract_vendor_scripts import build_index, classify  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build manifest for extracted vendor components")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    items = build_index(args.metadata_root, args.variants_zip, args.script_group_xml)
    rows = []
    for item in items:
        cat = classify(item)
        stem = item["stem"]
        script = os.path.join("scripts", cat, stem + ".py")
        script_abs = os.path.join(args.root, "scripts", cat, stem + ".py")
        script_ok = "是" if os.path.isfile(script_abs) else "否"
        xml_rel = os.path.join("metadata", cat, stem.lower() + ".xml")
        xml_abs = os.path.join(args.root, "metadata", cat, stem.lower() + ".xml")
        xml_ok = "是" if os.path.isfile(xml_abs) else "否"
        imgs = []
        img_ok = "是"
        for size in (640, 200, 64, 32):
            rel = os.path.join("images", cat, "%s_%d.png" % (stem.upper(), size))
            if not os.path.isfile(os.path.join(args.root, rel)):
                img_ok = "否"
            imgs.append(rel)
        rows.append(
            {
                "构件名称": stem,
                "分类": cat,
                "Plant3D分组": item["group"],
                "脚本": script,
                "脚本有效": script_ok,
                "参数元数据": xml_rel,
                "元数据有效": xml_ok,
                "预览图640": imgs[0],
                "预览图200": imgs[1],
                "预览图64": imgs[2],
                "预览图32": imgs[3],
                "图片完整": img_ok,
                "原厂字节码": item["pyc"],
            }
        )

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("manifest rows:", len(rows), "->", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
