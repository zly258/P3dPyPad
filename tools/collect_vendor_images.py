# -*- coding: utf-8 -*-
"""按构件类别整理原厂预览图与元数据 XML。

原厂 metadata/varmain/<类别>/<子类>/<构件>_640.png 等四档预览图与
<构件>.xml 参数元数据，按脚本类别拆分到 支吊架/设备/管件/阀门/仪表 目录，
并与 scripts/ 下的反编译 .py 一一对应。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from tools.extract_vendor_scripts import build_index, classify  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Collect vendor preview images by component category")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    items = build_index(args.metadata_root, args.variants_zip, args.script_group_xml)
    img_root = os.path.join(args.out, "images")
    meta_root = os.path.join(args.out, "metadata")
    os.makedirs(img_root, exist_ok=True)
    os.makedirs(meta_root, exist_ok=True)

    stats = {}
    missing = []
    for item in items:
        cat = classify(item)
        bucket = stats.setdefault(cat, {"images": 0, "xml": 0, "components": 0})
        bucket["components"] += 1
        stem = item["stem"]
        src_dir = os.path.join(args.metadata_root, item["folder"])
        for size in (640, 200, 64, 32):
            src = os.path.join(src_dir, "%s_%d.png" % (stem.upper(), size))
            if not os.path.isfile(src):
                missing.append(src)
                continue
            dst_dir = os.path.join(img_root, cat)
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copy2(src, os.path.join(dst_dir, os.path.basename(src)))
            bucket["images"] += 1
        src_xml = os.path.join(src_dir, "%s.xml" % stem.lower())
        if os.path.isfile(src_xml):
            dst_dir = os.path.join(meta_root, cat)
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copy2(src_xml, os.path.join(dst_dir, os.path.basename(src_xml)))
            bucket["xml"] += 1

    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("missing image files:", len(missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
