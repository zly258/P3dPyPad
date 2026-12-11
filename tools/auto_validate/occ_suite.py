# -*- coding: utf-8 -*-
"""OCC 离线全量回归：真实执行脚本 + 真实 B-Rep 校验 + 真实轴测出图。

用法：
    python tools/auto_validate/occ_suite.py --output-dir test_output/occ_run1
    python tools/auto_validate/occ_suite.py --pattern 06_equipment --workers 6

产物：
    <output-dir>/<脚本名>_640.png (以及 200/64/32)   —— 与 Plant 3D 端同名的真实渲染图
    <output-dir>/occ_report.json                     —— 逐脚本结构化结果
    <output-dir>/occ_report.txt                      —— 人读摘要 + 失败堆栈
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(CUR_DIR))
for _p in (CUR_DIR, REPO_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    PYSCRIPTS_DIR,
    coerce_params,
    default_suite_output,
    first_preset_params,
    iter_scripts,
    write_json,
)

_DISPLAY = None


def _get_display():
    global _DISPLAY
    if _DISPLAY is None:
        from plant3d_occ.catalog.preview import open_offscreen_display

        _DISPLAY = open_offscreen_display()
    return _DISPLAY


def _shape_of(body):
    return body.shape if hasattr(body, "shape") else body


def _bbox(shapes):
    from OCC.Core.Bnd import Bnd_Box
    from OCC.Core.BRepBndLib import brepbndlib

    box = Bnd_Box()
    box.SetGap(0.0)
    for body in shapes:
        shape = _shape_of(body)
        if shape is None or shape.IsNull():
            continue
        try:
            # 使用 AddOptimal 精确解算回转体（TORUS/SPHERE）包围盒，消除 brepbndlib.Add 的 1/cos(pi/8) 放大误差
            brepbndlib.AddOptimal(shape, box, False, False)
        except (AttributeError, TypeError):
            brepbndlib.Add(shape, box)
    if box.IsVoid():
        return None
    return list(box.Get())


def _solid_count(shapes):
    from OCC.Core.TopAbs import TopAbs_SOLID
    from OCC.Core.TopExp import TopExp_Explorer

    total = 0
    for body in shapes:
        shape = _shape_of(body)
        if shape is None or shape.IsNull():
            continue
        exp = TopExp_Explorer(shape, TopAbs_SOLID)
        while exp.More():
            total += 1
            exp.Next()
    return total


def _brep_ok(shapes):
    from OCC.Core.BRepCheck import BRepCheck_Analyzer

    bad = 0
    for body in shapes:
        shape = _shape_of(body)
        if shape is None or shape.IsNull():
            bad += 1
            continue
        try:
            if not BRepCheck_Analyzer(shape).IsValid():
                bad += 1
        except Exception:  # noqa: BLE001
            bad += 1
    return bad


def _run_one(job):
    script_path, output_dir, render = job
    started = time.time()
    result = {
        "script": script_path,
        "name": os.path.basename(script_path),
        "stem": os.path.splitext(os.path.basename(script_path))[0],
        "ok": False,
        "entry": "",
        "entities": 0,
        "solids": 0,
        "brep_invalid": 0,
        "bbox": None,
        "degenerate": False,
        "ports": 0,
        "grips": 0,
        "image": "",
        "elapsed_ms": 0,
        "params": {},
        "error": "",
        "traceback": "",
    }
    try:
        from plant3d_occ.catalog.model import inspect_script, needs_dimension_annotation
        from plant3d_occ.runner.sandbox import run_script_in_sandbox

        info = inspect_script(script_path)
        params = coerce_params(script_path, first_preset_params(script_path))
        result["params"] = params
        result["group"] = info.get("group") or ""

        session, entry, shapes = run_script_in_sandbox(script_path, params)
        result["entry"] = entry or ""
        result["entities"] = len(shapes or [])
        if not shapes:
            raise RuntimeError("脚本执行成功但没有产出任何实体")

        result["solids"] = _solid_count(shapes)
        if result["solids"] <= 0:
            raise RuntimeError("产出实体里没有有效 SOLID")

        result["brep_invalid"] = _brep_ok(shapes)
        result["bbox"] = _bbox(shapes)
        if result["bbox"] is None:
            raise RuntimeError("包围盒为空")
        xs = result["bbox"]
        if (xs[3] - xs[0]) <= 0 or (xs[4] - xs[1]) <= 0 or (xs[5] - xs[2]) <= 0:
            raise RuntimeError("包围盒在某个方向退化（尺寸为 0）")

        # 片状/线状退化件：真实几何只剩薄薄一层，出图必然空白。标记出来跳过出图，
        # 避免把一张白图发布到元件库；几何本身仍记录在报告里供后续修脚本。
        dims = sorted([xs[3] - xs[0], xs[4] - xs[1], xs[5] - xs[2]])
        if dims[0] < 0.35 or (dims[2] > 0 and dims[0] / dims[2] < 0.004):
            result["degenerate"] = True
            render = False

        result["ports"] = len(getattr(session, "ports", []) or [])
        result["grips"] = len(getattr(session, "grips", []) or [])

        if render:
            from plant3d_occ.catalog.preview import render_custom_script_previews

            annotate = False
            try:
                annotate = bool(needs_dimension_annotation(info))
            except Exception:  # noqa: BLE001
                annotate = False
            paths = render_custom_script_previews(
                _get_display(),
                shapes,
                output_dir,
                result["stem"],
                session=session,
                params_meta=info.get("params_meta") or info.get("params"),
                call_values=params,
                annotate=annotate,
            )
            result["image"] = paths.get(640, "")

        result["ok"] = result["brep_invalid"] == 0
        if not result["ok"]:
            result["error"] = "%d 个实体 B-Rep 校验失败" % result["brep_invalid"]
    except BaseException as exc:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
        result["traceback"] = traceback.format_exc()
    finally:
        result["elapsed_ms"] = int((time.time() - started) * 1000)
    return result


def run_suite(scripts, output_dir, workers=4, render=True):
    os.makedirs(output_dir, exist_ok=True)
    jobs = [(path, output_dir, render) for path in scripts]
    results = []
    total = len(jobs)
    started = time.time()
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(_run_one, job): job[0] for job in jobs}
        for index, future in enumerate(as_completed(futures), 1):
            path = futures[future]
            try:
                result = future.result()
            except BaseException as exc:  # noqa: BLE001
                result = {
                    "script": path,
                    "name": os.path.basename(path),
                    "stem": os.path.splitext(os.path.basename(path))[0],
                    "ok": False,
                    "error": "%s: %s" % (type(exc).__name__, exc),
                    "traceback": traceback.format_exc(),
                    "elapsed_ms": 0,
                }
            results.append(result)
            status = "OK  " if result.get("ok") else "FAIL"
            print("[%4d/%4d] %s %6dms %s" % (
                index, total, status, result.get("elapsed_ms", 0), result.get("name", path)))
            if not result.get("ok"):
                print("        %s" % result.get("error", ""))
            sys.stdout.flush()
    return results, round(time.time() - started, 1)


def build_reports(output_dir, results, elapsed):
    ok = [r for r in results if r.get("ok")]
    failed = [r for r in results if not r.get("ok")]
    degenerate = [r for r in ok if r.get("degenerate")]
    payload = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "engine": "OCC (pythonocc-core)",
        "total": len(results),
        "success": len(ok),
        "failed": len(failed),
        "degenerate": len(degenerate),
        "duration_seconds": elapsed,
        "results": results,
    }
    write_json(os.path.join(output_dir, "occ_report.json"), payload)

    lines = []
    lines.append("P3dPyPad OCC 全量回归报告")
    lines.append("=" * 64)
    lines.append("生成时间 : %s" % payload["generated"])
    lines.append("脚本总数 : %d" % payload["total"])
    lines.append("通过     : %d" % payload["success"])
    lines.append("失败     : %d" % payload["failed"])
    lines.append("退化件   : %d（已跳过出图，避免空白预览）" % payload["degenerate"])
    lines.append("总耗时   : %.1f 秒" % elapsed)
    lines.append("")
    if degenerate:
        lines.append("退化件清单（几何只剩薄层，需修脚本）")
        lines.append("-" * 64)
        for item in degenerate:
            dims = item.get("bbox")
            size = "-"
            if dims:
                size = "%.2f x %.2f x %.2f" % (dims[3] - dims[0], dims[4] - dims[1], dims[5] - dims[2])
            lines.append("  %-28s %s" % (item.get("name"), size))
        lines.append("")
    if failed:
        lines.append("失败清单（%d）" % len(failed))
        lines.append("-" * 64)
        for item in failed:
            lines.append("[%s] %s" % (item.get("entry") or "?", item.get("name")))
            lines.append("    路径: %s" % item.get("script"))
            lines.append("    原因: %s" % (item.get("error") or "").replace("\n", "\n          "))
            tb = (item.get("traceback") or "").strip()
            if tb:
                for tb_line in tb.splitlines()[-6:]:
                    lines.append("      | " + tb_line)
            lines.append("")
    else:
        lines.append("全部脚本执行、几何校验与出图通过。")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(output_dir, "occ_report.txt"), "w", encoding="utf-8") as fp:
        fp.write(text)
    print(text)
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description="OCC 全量建模/校验/出图回归")
    parser.add_argument("--root", default=PYSCRIPTS_DIR, help="脚本根目录")
    parser.add_argument("--output-dir", default="", help="报告与图片输出目录")
    parser.add_argument("--pattern", default="", help="只跑路径中包含该子串的脚本")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--no-render", action="store_true", help="只建模校验，不出图")
    parser.add_argument("--limit", type=int, default=0, help="只跑前 N 个（调试用）")
    args = parser.parse_args(argv)

    scripts = iter_scripts(args.root)
    if args.pattern:
        needle = args.pattern.lower()
        scripts = [p for p in scripts if needle in p.lower()]
    if args.limit:
        scripts = scripts[: args.limit]
    if not scripts:
        print("没有找到脚本")
        return 2

    output_dir = os.path.abspath(args.output_dir or default_suite_output("occ"))
    print("脚本目录 : %s" % os.path.abspath(args.root))
    print("脚本数量 : %d" % len(scripts))
    print("输出目录 : %s" % output_dir)
    print("并行进程 : %d" % args.workers)
    print("-" * 64)

    results, elapsed = run_suite(scripts, output_dir, workers=args.workers, render=not args.no_render)
    payload = build_reports(output_dir, results, elapsed)
    return 0 if payload["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
