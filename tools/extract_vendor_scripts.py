# -*- coding: utf-8 -*-
"""从 AutoCAD Plant 3D 安装目录的 variants.zip 反编译提取原厂构件脚本。

原厂 variants.zip 只带 .pyc 字节码，必须反编译才能得到 .py 源码。
反编译器对个别 pyc 会陷入死循环，所以每个文件在独立子进程中执行并带超时，
超时/失败的文件记录到失败清单里，不影响其余文件。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decompile_worker.py")


def build_index(metadata_root: str, variants_zip: str, script_group_xml: str):
    """用元数据 XML 的目录结构反查 variants.zip 中对应的 pyc 路径。"""
    zf = zipfile.ZipFile(variants_zip)
    entries = set(zf.namelist())
    groups = {}
    if script_group_xml and os.path.isfile(script_group_xml):
        import xml.etree.ElementTree as ET

        root = ET.parse(script_group_xml).getroot()
        for node in root.iter("ScriptGroup"):
            name = (node.findtext("ScriptName") or "").strip()
            group = (node.findtext("Group") or "").strip()
            if name:
                groups.setdefault(name.lower(), group)

    items = []
    for dirpath, _dirs, files in os.walk(metadata_root):
        for name in files:
            if not name.lower().endswith(".xml"):
                continue
            stem = name[:-4]
            rel = os.path.relpath(dirpath, metadata_root).replace("\\", "/")
            pyc = "varmain/%s/%s.pyc" % (rel, stem)
            if pyc not in entries:
                continue
            items.append(
                {
                    "stem": stem,
                    "pyc": pyc,
                    "folder": rel,
                    "group": groups.get(stem.lower(), ""),
                    "xml": os.path.join(dirpath, name),
                }
            )
    return items


def classify(item: dict) -> str:
    folder = item["folder"].lower()
    group = item["group"].lower()
    if "equipment" in group or folder.startswith("pumpsub"):
        return "02_设备_Equipment"
    if "support" in group or folder.startswith("supportssub"):
        return "01_支吊架_Supports"
    if "valve" in group or folder.startswith("valvsub"):
        return "04_阀门_Valves"
    if "instrument" in group or folder.startswith("instrsub"):
        return "05_仪表_Instruments"
    return "03_管件_PipeFittings"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Extract vendor scripts from Plant 3D variants.zip")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)

    items = build_index(args.metadata_root, args.variants_zip, args.script_group_xml)
    print("components:", len(items), flush=True)

    buckets = {}
    for item in items:
        buckets.setdefault(classify(item), []).append(item)
    for key, val in sorted(buckets.items()):
        print("  %-24s %d" % (key, len(val)), flush=True)

    os.makedirs(args.out, exist_ok=True)
    jobs = []
    for key, val in sorted(buckets.items()):
        cat_dir = os.path.join(args.out, key)
        os.makedirs(cat_dir, exist_ok=True)
        for item in val:
            jobs.append((item, os.path.join(cat_dir, item["stem"] + ".py")))

    done = [0]
    failures = []

    def run(job):
        item, dest = job
        cmd = [sys.executable, WORKER, args.variants_zip, item["pyc"], dest]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, timeout=args.timeout, text=True, encoding="utf-8", errors="replace"
            )
            ok = proc.returncode == 0 and os.path.isfile(dest)
            err = "" if ok else (proc.stdout + proc.stderr)[-400:]
        except subprocess.TimeoutExpired:
            ok, err = False, "timeout %ds" % args.timeout
        except Exception as exc:  # noqa: BLE001
            ok, err = False, "%s: %s" % (type(exc).__name__, exc)
        done[0] += 1
        if done[0] % 100 == 0:
            print("  progress", done[0], "/", len(jobs), flush=True)
        if not ok:
            failures.append({"stem": item["stem"], "pyc": item["pyc"], "error": err})
        return ok

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, jobs))

    report = {
        "components": len(items),
        "written": len(jobs) - len(failures),
        "failed": len(failures),
        "buckets": {k: len(v) for k, v in sorted(buckets.items())},
        "failures": failures,
    }
    with open(os.path.join(args.out, "_extraction_report.json"), "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    print("written:", report["written"], "failed:", report["failed"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
