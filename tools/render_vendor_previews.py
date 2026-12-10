# -*- coding: utf-8 -*-
"""用 plant3d_occ 跑通原厂构件脚本并渲染预览图。

每个工作进程共享一个离屏 display（避免每个脚本都付一次 OCCT 初始化开销），
只渲染 640 档着色图，输出到 <out>/<分类>/<构件名>_640.png。
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

_DISPLAY = None


def _get_display():
    global _DISPLAY
    if _DISPLAY is None:
        from plant3d_occ.catalog.preview import open_offscreen_display

        _DISPLAY = open_offscreen_display()
    return _DISPLAY


def _run_one(job):
    script, out_path = job
    started = time.time()
    result = {"script": script, "out": out_path, "ok": False,
              "entities": 0, "ports": 0, "error": "", "elapsed_ms": 0}
    try:
        from plant3d_occ.catalog.preview import grab_family_pngs
        from plant3d_occ.runner.sandbox import run_script_in_sandbox

        session, entry, shapes = run_script_in_sandbox(script)
        if not shapes:
            raise RuntimeError("script produced no bodies")
        display = _get_display()
        grab_family_pngs(
            display,
            shapes,
            {640: out_path},
            session=session,
            annotate=False,
        )
        result["ok"] = True
        result["entities"] = len(shapes)
        result["ports"] = len(session.ports)
        result["name"] = entry
    except BaseException as exc:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
        result["traceback"] = traceback.format_exc()
    finally:
        result["elapsed_ms"] = int((time.time() - started) * 1000)
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Render vendor script previews with plant3d_occ")
    ap.add_argument("--root", required=True, help="extraction root directory")
    ap.add_argument("--out", required=True, help="preview output directory")
    ap.add_argument("--manifest", default=os.path.join("reports", "原厂构件清单.csv"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    manifest = os.path.join(args.root, args.manifest)
    with open(manifest, "r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    if args.limit:
        rows = rows[: args.limit]

    jobs = []
    for row in rows:
        script = os.path.join(args.root, row["脚本"].replace("\\", os.sep))
        stem = os.path.splitext(os.path.basename(script))[0]
        out_path = os.path.join(args.out, row["分类"], stem + "_640.png")
        if args.skip_existing and os.path.isfile(out_path):
            continue
        jobs.append((script, out_path))

    print("scripts: %d, workers: %d" % (len(jobs), args.workers), flush=True)
    started = time.time()
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_one, job): job for job in jobs}
        for index, future in enumerate(as_completed(futures), 1):
            try:
                result = future.result()
            except BaseException as exc:  # noqa: BLE001
                script, out_path = futures[future]
                result = {"script": script, "out": out_path, "ok": False,
                          "error": "%s: %s" % (type(exc).__name__, exc), "elapsed_ms": 0}
            results.append(result)
            if index % 50 == 0:
                ok = sum(1 for r in results if r["ok"])
                print("  %d/%d ok=%d (%.0fs)" % (index, len(jobs), ok, time.time() - started),
                      flush=True)

    ok = sum(1 for r in results if r["ok"])
    report = os.path.join(args.out, "_preview_report.json")
    with open(report, "w", encoding="utf-8") as fp:
        json.dump(results, fp, ensure_ascii=False, indent=1)
    print("preview: ok %d / %d, failed %d -> %s" % (ok, len(results), len(results) - ok, report),
          flush=True)
    for result in results:
        if not result["ok"]:
            print("   FAIL", os.path.basename(result["script"]), "|", result["error"][:110],
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
