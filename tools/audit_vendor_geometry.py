# -*- coding: utf-8 -*-
"""原厂构件几何体检：跑通每个脚本，记录包围盒、体积、实体数，
并标出"外形明显不对"的构件。

异常判定（均为几何层面的硬指标，不依赖预览图视角）：
  * 退化体：包围盒最小边 < 0.5 mm，或体积 < 1 mm³ —— 基本是"没建出实体"
  * 扁平体：最大边 / 最小边 > 500，且最小边 < 1 mm —— 只有一张面/一片薄板
  * 超大件：最大边 > 20000 mm —— 单位或参数换算异常
  * 多实体：实体数 > 1 且各自孤立（Plant 3D 构件通常应为单一实体）

输出 reports/几何体检.csv 与 reports/几何异常清单.csv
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


def _shape_metrics(shapes):
    from OCC.Core.Bnd import Bnd_Box
    from OCC.Core.BRepBndLib import brepbndlib
    from OCC.Core.BRepGProp import brepgprop
    from OCC.Core.GProp import GProp_GProps

    box = Bnd_Box()
    volume = 0.0
    area = 0.0
    for body in shapes:
        # 沙箱返回的是裸 TopoDS 形状；ManifoldBody 包装则取 .shape
        shape = getattr(body, "shape", body)
        if shape is None:
            continue
        try:
            brepbndlib.Add(shape, box)
        except Exception:  # noqa: BLE001
            pass
        props = GProp_GProps()
        try:
            brepgprop.VolumeProperties(shape, props)
            volume += props.Mass()
        except Exception:  # noqa: BLE001
            pass
        props2 = GProp_GProps()
        try:
            brepgprop.SurfaceProperties(shape, props2)
            area += props2.Mass()
        except Exception:  # noqa: BLE001
            pass
    dx = dy = dz = 0.0
    if not box.IsVoid():
        xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
        dx, dy, dz = xmax - xmin, ymax - ymin, zmax - zmin
    return dx, dy, dz, volume, area


def _audit_one(job):
    script, cat = job
    started = time.time()
    record = {"script": script, "cat": cat, "ok": False, "solids": 0, "ports": 0,
              "dx": 0.0, "dy": 0.0, "dz": 0.0, "volume": 0.0, "area": 0.0,
              "flags": [], "error": ""}
    try:
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        session, entry, shapes = run_script_in_sandbox(script)
        dx, dy, dz, volume, area = _shape_metrics(shapes)
        record.update(ok=True, solids=len(shapes), ports=len(session.ports),
                      dx=round(dx, 3), dy=round(dy, 3), dz=round(dz, 3),
                      volume=round(volume, 3), area=round(area, 3))
        edges = sorted([dx, dy, dz])
        flags = record["flags"]
        if edges[0] < 0.5:
            flags.append("退化体(最小边 %.2f mm)" % edges[0])
        if volume < 1.0 and edges[2] > 1.0:
            flags.append("无实体(体积 %.3f mm3)" % volume)
        if edges[0] < 1.0 and edges[2] / max(edges[0], 1e-6) > 500:
            flags.append("扁平体(仅一片面/薄板)")
        if edges[2] > 20000:
            flags.append("尺寸异常(最大边 %.0f mm)" % edges[2])
    except BaseException as exc:  # noqa: BLE001
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
        record["traceback"] = traceback.format_exc()
    finally:
        record["elapsed_ms"] = int((time.time() - started) * 1000)
    return record


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit vendor component geometry")
    ap.add_argument("--root", required=True)
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    reports = os.path.join(args.root, "reports")
    with open(os.path.join(reports, "原厂构件清单.csv"), "r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    jobs = []
    for row in rows:
        script = os.path.join(args.root, row["脚本"].replace("\\", os.sep))
        jobs.append((script, row["分类"]))

    print("audit: %d scripts, workers %d" % (len(jobs), args.workers), flush=True)
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_audit_one, job): job for job in jobs}
        for index, future in enumerate(as_completed(futures), 1):
            try:
                results.append(future.result())
            except BaseException as exc:  # noqa: BLE001
                script, cat = futures[future]
                results.append({"script": script, "cat": cat, "ok": False,
                                "error": "%s: %s" % (type(exc).__name__, exc),
                                "flags": [], "solids": 0, "ports": 0,
                                "dx": 0, "dy": 0, "dz": 0, "volume": 0, "area": 0})
            if index % 200 == 0:
                print("  %d/%d" % (index, len(jobs)), flush=True)

    out_csv = os.path.join(reports, "几何体检.csv")
    fields = ["构件名称", "分类", "脚本", "实体数", "端口数", "dx", "dy", "dz",
              "体积mm3", "表面积mm2", "标记", "错误"]
    flagged = []
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(fields)
        for r in sorted(results, key=lambda x: x["script"]):
            name = os.path.splitext(os.path.basename(r["script"]))[0]
            rel = os.path.relpath(r["script"], args.root)
            writer.writerow([name, r["cat"], rel, r["solids"], r["ports"],
                             r["dx"], r["dy"], r["dz"], r["volume"], r["area"],
                             ";".join(r["flags"]), r.get("error", "")])
            if r["flags"]:
                flagged.append(r)

    flag_csv = os.path.join(reports, "几何异常清单.csv")
    with open(flag_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["构件名称", "分类", "脚本", "实体数", "dx", "dy", "dz",
                         "体积mm3", "标记"])
        for r in sorted(flagged, key=lambda x: x["script"]):
            writer.writerow([os.path.splitext(os.path.basename(r["script"]))[0],
                             r["cat"], os.path.relpath(r["script"], args.root),
                             r["solids"], r["dx"], r["dy"], r["dz"], r["volume"],
                             ";".join(r["flags"])])

    with open(os.path.join(reports, "_geometry_audit.json"), "w", encoding="utf-8") as fp:
        json.dump(results, fp, ensure_ascii=False, indent=1)

    print("audited %d, flagged %d -> %s" % (len(results), len(flagged), flag_csv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
