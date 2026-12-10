# -*- coding: utf-8 -*-
"""按分级把 Plant 3D 原厂 variants.zip 的脚本提取成 .py，三级分目录存放：

  * A 目录构件      → 由 extract_vendor_scripts.py 提取到 scripts/<分类>/
  * B 内部/遗留构件  → 本脚本提取到 scripts_legacy/<家族>/
  * C 建模辅助模块  → 本脚本提取到 libraries/<包路径>/

B/C 两级没有原厂参数 XML 也没有预览图，只能直接从字节码反编译得到源码。
为控制耗时，每个子进程批量处理多个文件（默认 40 个），单个文件失败不影响
其余文件。
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from analyze_vendor_scripts import (  # noqa: E402
    FAMILY_CN,
    GROUP_CN,
    build_prefix_map,
    group_cn,
    helper_role,
    load_metadata_index,
    load_script_groups,
)

WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_extract_tier_worker.py")


def classify(variants_zip, metadata_root, script_group_xml):
    """扫描全部 pyc，返回 (legacy_components, libraries)。"""
    from plant3d_occ.decompiler_py311 import _load_code311

    groups = load_script_groups(script_group_xml)
    metadata = load_metadata_index(metadata_root)

    legacy = []
    libs = []
    prefix_counts = {}
    with zipfile.ZipFile(variants_zip) as zf:
        for entry in sorted(zf.namelist()):
            if not entry.endswith(".pyc"):
                continue
            try:
                _v, _opc, co = _load_code311(zf.read(entry))
            except Exception:  # noqa: BLE001
                continue
            stem = os.path.basename(entry)[:-4]
            if "activate" in co.co_names:
                if stem.lower() in metadata:
                    continue  # A 级，已由 extract_vendor_scripts.py 提取
                group = groups.get(stem.lower(), "")
                legacy.append({"entry": entry, "stem": stem, "group": group})
                if group:
                    prefix_counts.setdefault(stem[:4].lower(), {})[group] = (
                        prefix_counts.setdefault(stem[:4].lower(), {}).get(group, 0) + 1
                    )
            else:
                libs.append({"entry": entry, "stem": stem})

    prefix_map = {}
    for prefix, counts in prefix_counts.items():
        prefix_map[prefix] = max(counts.items(), key=lambda kv: kv[1])[0]
    return legacy, libs, prefix_map


def legacy_family(rec, prefix_map):
    group = rec["group"]
    if group:
        return group_cn(group)
    upper = rec["stem"].upper()
    for length in (4, 3):
        head = upper[:length]
        if head in FAMILY_CN:
            return FAMILY_CN[head]
    return "其他"


def run_batches(variants_zip, jobs, workers, batch_size):
    """把 jobs 切批交给子进程反编译。返回 (成功数, 失败明细)。"""
    batches = [jobs[i:i + batch_size] for i in range(0, len(jobs), batch_size)]
    results = {"ok": 0, "failed": []}

    def run(batch):
        # 批次清单走临时文件：Windows 命令行长度有限，直接塞 argv 会超限。
        import tempfile

        payload = json.dumps([[entry, dest] for entry, dest in batch], ensure_ascii=False)
        handle, payload_path = tempfile.mkstemp(suffix=".json", prefix="tier_job_")
        with os.fdopen(handle, "w", encoding="utf-8") as fp:
            fp.write(payload)
        try:
            proc = subprocess.run(
                [sys.executable, WORKER, variants_zip, payload_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=1800,
            )
        except subprocess.TimeoutExpired:
            os.remove(payload_path)
            return {"ok": 0, "failed": [[e, "batch timeout"] for e, _ in batch]}
        finally:
            if os.path.isfile(payload_path):
                os.remove(payload_path)
        out = proc.stdout.strip().splitlines()
        try:
            report = json.loads(out[-1]) if out else {}
        except json.JSONDecodeError:
            report = {}
        return report

    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = 0
        for report in pool.map(run, batches):
            results["ok"] += report.get("ok", 0)
            results["failed"].extend(report.get("failed", []))
            done += 1
            if done % 20 == 0:
                print("  batches %d/%d, ok %d, failed %d"
                      % (done, len(batches), results["ok"], len(results["failed"])),
                      flush=True)
    # 补跑：子进程若整体崩掉，报告里既没有 ok 也没有 failed，会静默丢文件，
    # 所以按目标文件是否落盘复查一遍，把缺的重新跑一遍。
    missing = []
    for entry, dest in jobs:
        if not os.path.isfile(dest):
            missing.append((entry, dest))
    if missing:
        print("  retrying %d missing files ..." % len(missing), flush=True)
        retry_batches = [missing[i:i + 20] for i in range(0, len(missing), 20)]
        for report in pool_map(run, retry_batches):
            results["ok"] += report.get("ok", 0)
            results["failed"].extend(report.get("failed", []))
        still = [e for e, d in missing if not os.path.isfile(d)]
        if still:
            results["failed"].extend([[e, "still missing after retry"] for e in still])
    return results["ok"], results["failed"]


def pool_map(run, batches):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        for report in pool.map(run, batches):
            yield report
    return results["ok"], results["failed"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract vendor legacy components and libraries")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--out", required=True, help="extraction root directory")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--batch-size", type=int, default=40)
    ap.add_argument("--tier", choices=["legacy", "library", "both"], default="both")
    args = ap.parse_args()

    print("scanning variants.zip ...", flush=True)
    legacy, libs, prefix_map = classify(
        args.variants_zip, args.metadata_root, args.script_group_xml
    )
    print("B 内部/遗留构件: %d, C 建模辅助模块: %d" % (len(legacy), len(libs)), flush=True)

    if args.tier in ("legacy", "both"):
        legacy_root = os.path.join(args.out, "scripts_legacy")
        jobs = []
        dest_of = {}
        for rec in legacy:
            family = legacy_family(rec, prefix_map)
            # 目录层级：中文家族 / 原厂子包 / 原厂子子包，便于按中文名和
            # 原厂目录两种方式检索。
            parts = rec["entry"].split("/")
            sub = "/".join(parts[1:-1])
            dest_dir = os.path.join(legacy_root, family or "其他", *sub.split("/"))
            dest = os.path.join(dest_dir, rec["stem"] + ".py")
            jobs.append((rec["entry"], dest))
            dest_of[rec["entry"]] = dest
        print("decompiling %d legacy component scripts ..." % len(jobs), flush=True)
        ok, failed = run_batches(args.variants_zip, jobs, args.workers, args.batch_size)
        print("legacy: ok %d, failed %d" % (ok, len(failed)), flush=True)
        manifest = os.path.join(args.out, "原厂遗留构件清单.csv")
        with open(manifest, "w", encoding="utf-8-sig", newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(["构件名称", "中文名称", "Plant3D分组", "脚本", "原厂字节码"])
            for rec in legacy:
                family = legacy_family(rec, prefix_map)
                dest = os.path.relpath(dest_of[rec["entry"]], args.out)
                writer.writerow([rec["stem"], family, rec["group"], dest, rec["entry"]])
        print("manifest -> %s" % manifest, flush=True)
        if failed:
            fail_csv = os.path.join(args.out, "原厂遗留构件失败清单.csv")
            with open(fail_csv, "w", encoding="utf-8-sig", newline="") as fp:
                writer = csv.writer(fp)
                writer.writerow(["原厂字节码", "原因"])
                writer.writerows(failed)
            print("failures -> %s" % fail_csv, flush=True)

    if args.tier in ("library", "both"):
        lib_root = os.path.join(args.out, "libraries")
        jobs = []
        for rec in libs:
            rel = rec["entry"][:-4] + ".py"
            dest = os.path.join(lib_root, *rel.split("/"))
            jobs.append((rec["entry"], dest))
        print("decompiling %d library modules ..." % len(jobs), flush=True)
        ok, failed = run_batches(args.variants_zip, jobs, args.workers, args.batch_size)
        print("library: ok %d, failed %d" % (ok, len(failed)), flush=True)
        manifest = os.path.join(args.out, "原厂库模块清单.csv")
        with open(manifest, "w", encoding="utf-8-sig", newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(["模块路径", "角色", "脚本"])
            for rec in libs:
                rel = rec["entry"][:-4] + ".py"
                writer.writerow([
                    rec["entry"],
                    helper_role(rec["entry"]),
                    os.path.join("libraries", *rel.split("/")),
                ])
        print("manifest -> %s" % manifest, flush=True)
        if failed:
            fail_csv = os.path.join(args.out, "原厂库模块失败清单.csv")
            with open(fail_csv, "w", encoding="utf-8-sig", newline="") as fp:
                writer = csv.writer(fp)
                writer.writerow(["原厂字节码", "原因"])
                writer.writerows(failed)
            print("failures -> %s" % fail_csv, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
