# -*- coding: utf-8 -*-
"""只测 A 级：验证「原厂构件 zip 按需调用」与「磁盘散文件」结果一致。

对 A 级 2930 个构件各跑两遍：
  1. 从 `plant3d_manifold/vendor_libs/vendor_py311.zip` 按需取源码执行；
    2. 从提取目录 ``scripts/<分类>/*.py`` 直接执行。

比对实体数 / 端口数 / 成功失败，比对不一致的样本单独列出。

用法:
    python tools/verify_vendor_zip_components.py --workers 12
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_SRC = r"D:\植物3D原厂提取"


def _worker(payload):
    from plant3d_manifold.catalog.vendor_store import get_vendor_store
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    store = get_vendor_store()
    items, src_root = payload
    out = []
    for stem, rel_path in items:
        row = {"stem": stem, "rel": rel_path}
        t0 = time.time()
        try:
            _s, _name, shapes = store.run(stem)
            row["zip"] = "PASS"
            row["zip_shapes"] = len(shapes)
            row["zip_ports"] = len(getattr(_s, "ports", []) or [])
        except Exception as exc:
            row["zip"] = "FAIL"
            row["zip_shapes"] = 0
            row["zip_ports"] = 0
            row["zip_err"] = "%s: %s" % (type(exc).__name__, exc)
        row["zip_ms"] = int((time.time() - t0) * 1000)

        t0 = time.time()
        try:
            _s2, _n2, shapes2 = run_script_in_sandbox(os.path.join(src_root, rel_path))
            row["disk"] = "PASS"
            row["disk_shapes"] = len(shapes2)
            row["disk_ports"] = len(getattr(_s2, "ports", []) or [])
        except Exception as exc:
            row["disk"] = "FAIL"
            row["disk_shapes"] = 0
            row["disk_ports"] = 0
            row["disk_err"] = "%s: %s" % (type(exc).__name__, exc)
        row["disk_ms"] = int((time.time() - t0) * 1000)
        row["same"] = (row["zip"] == row["disk"]
                       and row["zip_shapes"] == row["disk_shapes"]
                       and row["zip_ports"] == row["disk_ports"])
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser(description="Verify A-tier vendor components run from zip")
    ap.add_argument("--src", default=DEFAULT_SRC, help="提取根目录（含 scripts/）")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", default=os.path.join(REPO_ROOT, "tools", "_vendor_zip_verify.json"))
    args = ap.parse_args()

    from plant3d_manifold.catalog.vendor_store import get_vendor_store

    store = get_vendor_store()
    if not store.available:
        print("原厂构件 zip 不可用:", store.zip_path)
        return 1

    items = []
    for it in store.list_components():
        rel = os.path.join("scripts", it["category"], it["stem"] + ".py")
        if os.path.isfile(os.path.join(args.src, rel)):
            items.append((it["stem"], rel))
    print("待验证 A 级构件: %d" % len(items))

    chunks = [items[i::args.workers] for i in range(args.workers)]
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for res in ex.map(_worker, [(c, args.src) for c in chunks]):
            results.extend(res)
            print("  chunk done, so far %d" % len(results), flush=True)

    zip_ok = [r for r in results if r["zip"] == "PASS"]
    disk_ok = [r for r in results if r["disk"] == "PASS"]
    same = [r for r in results if r["same"]]
    diff = [r for r in results if not r["same"]]

    with open(args.out, "w", encoding="utf-8") as fp:
        json.dump(results, fp, ensure_ascii=False, indent=1)

    csv_path = os.path.splitext(args.out)[0] + ".csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["构件", "zip结果", "zip实体", "zip端口", "zip毫秒",
                         "磁盘结果", "磁盘实体", "磁盘端口", "磁盘毫秒", "一致", "错误"])
        for r in sorted(results, key=lambda x: x["stem"]):
            writer.writerow([
                r["stem"], r["zip"], r["zip_shapes"], r["zip_ports"], r["zip_ms"],
                r["disk"], r["disk_shapes"], r["disk_ports"], r["disk_ms"],
                "是" if r["same"] else "否",
                r.get("zip_err") or r.get("disk_err") or "",
            ])

    print("zip  PASS %d / %d" % (len(zip_ok), len(results)))
    print("disk PASS %d / %d" % (len(disk_ok), len(results)))
    print("两者完全一致: %d / %d (%.2f%%)" % (len(same), len(results),
                                              100.0 * len(same) / max(1, len(results))))
    if diff:
        print("不一致样本:")
        for r in diff[:20]:
            print("   ", r["stem"], "| zip:", r["zip"], r.get("zip_err", "")[:70],
                  "| disk:", r["disk"], r.get("disk_err", "")[:70])
    print("明细 ->", args.out, "/", csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
