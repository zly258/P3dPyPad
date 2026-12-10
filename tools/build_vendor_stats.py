# -*- coding: utf-8 -*-
"""根据原厂构件清单生成分类统计表，并汇总一份扁平的全量脚本副本。

用法：
    python tools/build_vendor_stats.py --root <提取目录>
"""

from __future__ import annotations

import argparse
import csv
import os
import shutil
from collections import Counter, defaultdict


def main() -> int:
    ap = argparse.ArgumentParser(description="Build vendor stats table")
    ap.add_argument("--root", required=True, help="extraction root directory")
    args = ap.parse_args()

    root = args.root
    manifest = os.path.join(root, "原厂构件清单.csv")
    if not os.path.isfile(manifest):
        manifest = os.path.join(root, "reports", "原厂构件清单.csv")
    stats_csv = os.path.join(root, "分类统计表.csv")
    reports_dir = os.path.join(root, "reports")
    if os.path.isdir(reports_dir):
        stats_csv = os.path.join(reports_dir, "分类统计表.csv")

    with open(manifest, "r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    per_cat = defaultdict(Counter)
    cat_order = []
    for row in rows:
        cat = row["分类"]
        group = row["Plant3D分组"] or "(未分组)"
        if cat not in per_cat:
            cat_order.append(cat)
        per_cat[cat][group] += 1

    with open(stats_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["分类", "名称", "脚本数量"])
        for cat in cat_order:
            for group, count in sorted(per_cat[cat].items(), key=lambda kv: -kv[1]):
                writer.writerow([cat, group, count])
        writer.writerow(["分类合计", "", len(rows)])

    print("stats rows: %d categories -> %s" % (len(rows), stats_csv))
    print("note: all_scripts 平铺目录由 build_vendor_index.py 维护")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
