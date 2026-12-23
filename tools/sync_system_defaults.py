# -*- coding: utf-8 -*-
"""把原厂可摆放构件（A 级）物化到 pyscripts/system_defaults。

- 源：``plant3d_manifold/vendor_libs/vendor_py311.zip``（唯一真源，仿 Plant 3D 的
  variants.zip），或提取目录 ``scripts/<分类>/*.py``
- 目标：pyscripts/system_defaults\\<分类>\\*.py
- 先清理目标目录里的旧脚本（分类目录整体重建），避免新旧混杂。

> 该目录是**可再生缓存**，不纳入版本库；删掉后启动 GUI 会自动从 zip 重建。
"""

from __future__ import annotations

import argparse
import os
import shutil

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync vendor components into pyscripts/system_defaults")
    ap.add_argument("--source", default="",
                    help="原厂构件脚本目录（分类子目录）；留空则用 vendor_py311.zip")
    ap.add_argument("--target", default=os.path.join(REPO_ROOT, "pyscripts", "system_defaults"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.source:
        if not os.path.isdir(args.source):
            raise SystemExit("源目录不存在: %s" % args.source)
        categories = [d for d in sorted(os.listdir(args.source))
                      if os.path.isdir(os.path.join(args.source, d))]
    else:
        from plant3d_manifold.catalog.vendor_store import ensure_materialized
        path = ensure_materialized()
        if not path:
            raise SystemExit("原厂构件 zip 不可用，无法物化")
        print("已从 vendor_py311.zip 物化到 %s" % path)
        return 0

    plan = []
    for cat in categories:
        src_dir = os.path.join(args.source, cat)
        files = [f for f in sorted(os.listdir(src_dir)) if f.endswith(".py")]
        plan.append((cat, src_dir, files))

    total = sum(len(f) for _c, _s, f in plan)
    print("计划同步 %d 个分类 / %d 个脚本 -> %s" % (len(plan), total, args.target))
    for cat, _src, files in plan:
        print("  %-24s %5d" % (cat, len(files)))
    if args.dry_run:
        return 0

    # 清理旧内容：整个目录重建，避免留下过期脚本
    if os.path.isdir(args.target):
        shutil.rmtree(args.target)
    os.makedirs(args.target)

    for cat, src_dir, files in plan:
        dst_dir = os.path.join(args.target, cat)
        os.makedirs(dst_dir)
        for name in files:
            shutil.copy2(os.path.join(src_dir, name), os.path.join(dst_dir, name))

    written = sum(len([f for f in os.listdir(os.path.join(args.target, c)) if f.endswith(".py")])
                  for c in os.listdir(args.target)
                  if os.path.isdir(os.path.join(args.target, c)))
    print("已写入 %d 个脚本到 %s" % (written, args.target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
