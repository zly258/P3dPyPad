# -*- coding: utf-8 -*-
"""校验「原厂源码 zip 加载」与「variants.zip 现场反编译加载」结果一致。

用法:
    python tools/verify_vendor_zip_equivalence.py --root <scripts 目录> [--limit N]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def _metrics(shapes):
    from OCC.Core.Bnd import Bnd_Box
    from OCC.Core.BRepBndLib import brepbndlib
    from OCC.Core.BRepGProp import brepgprop
    from OCC.Core.GProp import GProp_GProps

    box = Bnd_Box()
    volume = 0.0
    for body in shapes:
        shape = getattr(body, "shape", body)
        if shape is None:
            continue
        brepbndlib.Add(shape, box, False)
        props = GProp_GProps()
        brepgprop.VolumeProperties(shape, props)
        volume += props.Mass()
    dx = dy = dz = 0.0
    if not box.IsVoid():
        x0, y0, z0, x1, y1, z1 = box.Get()
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    return {
        "solids": len(shapes),
        "dx": round(dx, 3), "dy": round(dy, 3), "dz": round(dz, 3),
        "volume": round(volume, 3),
    }


def run_batch(paths, use_zip):
    """在一批脚本上跑沙箱，返回 {脚本: 结果}。"""
    os.environ["PLANT3D_OCC_VENDOR_LIB"] = "" if not use_zip else (
        os.environ.get("VENDOR_ZIP") or
        os.path.join(REPO_ROOT, "plant3d_manifold", "vendor_libs", "vendor_py311.zip"))
    from plant3d_manifold.runner import sandbox as sb

    sb._VENDOR_SOURCE_IMPORTER = None
    if not use_zip:
        # 让源码 zip 加载器彻底不参与，只走 variants.zip 现场反编译
        sb._find_vendor_source_zip = lambda: None
    results = {}
    for path in paths:
        started = time.time()
        try:
            session, _entry, shapes = sb.run_script_in_sandbox(path)
            data = _metrics(shapes)
            data["ports"] = len(session.ports)
            data["error"] = ""
        except BaseException as exc:  # noqa: BLE001
            data = {"error": "%s: %s" % (type(exc).__name__, exc)}
        data["ms"] = int((time.time() - started) * 1000)
        results[os.path.basename(path)] = data
    return results


def main():
    ap = argparse.ArgumentParser(description="Verify vendor source-zip equivalence")
    ap.add_argument("--root", required=True)
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    scripts = []
    for cat in sorted(os.listdir(args.root)):
        cat_dir = os.path.join(args.root, cat)
        if not os.path.isdir(cat_dir):
            continue
        for name in sorted(os.listdir(cat_dir)):
            if name.endswith(".py"):
                scripts.append(os.path.join(cat_dir, name))
    step = max(1, len(scripts) // max(1, args.limit))
    sample = scripts[::step][:args.limit]
    print("sample %d / %d scripts" % (len(sample), len(scripts)), flush=True)

    print("run: vendor source zip ...", flush=True)
    with_zip = run_batch(sample, True)
    print("run: variants.zip live decompile ...", flush=True)
    without_zip = run_batch(sample, False)

    same = 0
    diffs = []
    for name in sorted(with_zip):
        a = {k: v for k, v in with_zip[name].items() if k != "ms"}
        b = {k: v for k, v in without_zip[name].items() if k != "ms"}
        if a == b:
            same += 1
        else:
            diffs.append({"script": name, "zip": a, "pyc": b,
                          "zip_ms": with_zip[name].get("ms"),
                          "pyc_ms": without_zip[name].get("ms")})
    print("identical %d / %d" % (same, len(with_zip)))
    for d in diffs[:10]:
        print("  DIFF", d["script"], d["zip"], "!=", d["pyc"])
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fp:
            json.dump({"same": same, "total": len(with_zip), "diffs": diffs},
                      fp, ensure_ascii=False, indent=1)
    return 0 if not diffs else 1


if __name__ == "__main__":
    raise SystemExit(main())
