# -*- coding: utf-8 -*-
"""对拍工具：反编译源码用 Python 3.11 重新编译，与原厂 pyc 逐指令比对。

这是"反编译语法是否完全对齐原厂"的可量化判据：
  * 一致   -> 该模块的字节码与原厂完全相同，语义必然等价
  * 不一致 -> 仍有还原缺陷，detail 里给出第一处差异的上下文

用法：
  python tools/verify_vendor_bytecode.py --root 'D:\植物3D原厂提取' --py311 <python3.11.exe>
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_bytecode_cmp_worker.py")
DEFAULT_ZIP = r"C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip"


def load_pairs(root, limit, tiers, py_root=None):
    pairs = []
    index_csv = os.path.join(root, "索引.csv")
    if tiers & 1 and os.path.isfile(index_csv):
        with open(index_csv, encoding="utf-8-sig", newline="") as fp:
            for row in csv.DictReader(fp):
                pyc = (row.get("原厂字节码") or "").strip()
                py = (row.get("脚本") or "").strip()
                if pyc and py:
                    pairs.append((pyc, os.path.join(py_root or root, py.replace("\\", os.sep))))
    lib_csv = os.path.join(root, "原厂库模块清单.csv")
    if tiers & 2 and os.path.isfile(lib_csv):
        with open(lib_csv, encoding="utf-8-sig", newline="") as fp:
            for row in csv.DictReader(fp):
                pyc = (row.get("模块路径") or "").strip()
                py = (row.get("脚本") or "").strip()
                if pyc and py:
                    pairs.append((pyc, os.path.join(py_root or root, py.replace("\\", os.sep))))
    pairs = [(p, s) for p, s in pairs if os.path.isfile(s)]
    if limit:
        pairs = pairs[:limit]
    return pairs


def run_batch(batch, py311, variants_zip, tmpdir):
    jobs = []
    with zipfile.ZipFile(variants_zip) as zf:
        for entry, py_path in batch:
            local = os.path.join(tmpdir, entry.replace("/", "_"))
            if not os.path.isfile(local):
                with open(local, "wb") as fp:
                    fp.write(zf.read(entry))
            jobs.append([local, py_path])
    handle, payload = tempfile.mkstemp(suffix=".json", prefix="cmp_job_")
    with os.fdopen(handle, "w", encoding="utf-8") as fp:
        json.dump(jobs, fp, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [py311, WORKER, payload],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=1200,
        )
    except subprocess.TimeoutExpired:
        os.remove(payload)
        return {"ok": 0, "mismatch": [], "error": [["batch timeout"]]}
    finally:
        if os.path.isfile(payload):
            os.remove(payload)
    out = proc.stdout or ""
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": 0, "mismatch": [], "error": [[(proc.stderr or "")[-400:]]]}


def main():
    ap = argparse.ArgumentParser(description="Compare decompiled source against vendor pyc")
    ap.add_argument("--root", required=True, help="提取根目录")
    ap.add_argument("--py311", required=True, help="Python 3.11 可执行文件")
    ap.add_argument("--variants-zip", default=DEFAULT_ZIP)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-size", type=int, default=50)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--tiers", default="A,C", help="参与的层级：A / C")
    ap.add_argument("--out", default="")
    ap.add_argument("--py-root", default="", help="反编译源码根目录（默认与 --root 相同）")
    args = ap.parse_args()

    tiers = 0
    for ch in args.tiers.upper().split(","):
        if ch.strip() == "A":
            tiers |= 1
        elif ch.strip() == "C":
            tiers |= 2

    pairs = load_pairs(args.root, args.limit, tiers, args.py_root or None)
    print("待对拍模块: %d" % len(pairs), flush=True)
    if not pairs:
        return 0
    batches = [pairs[i:i + args.batch_size] for i in range(0, len(pairs), args.batch_size)]
    tmpdir = tempfile.mkdtemp(prefix="cmp_pyc_")
    total = {"ok": 0, "mismatch": [], "error": []}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        done = 0
        for report in pool.map(
            lambda b: run_batch(b, args.py311, args.variants_zip, tmpdir), batches
        ):
            total["ok"] += report.get("ok", 0)
            total["mismatch"].extend(report.get("mismatch", []))
            total["error"].extend(report.get("error", []))
            done += 1
            if done % 5 == 0:
                print("  批次 %d/%d, 一致 %d" % (done, len(batches), total["ok"]), flush=True)
    print("字节码完全一致: %d / %d" % (total["ok"], len(pairs)), flush=True)
    print("不一致: %d, 异常: %d" % (len(total["mismatch"]), len(total["error"])), flush=True)
    out = args.out or os.path.join(args.root, "reports", "vendor_bytecode_cmp.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(total, fp, ensure_ascii=False, indent=1)
    print("报告 -> %s" % out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



