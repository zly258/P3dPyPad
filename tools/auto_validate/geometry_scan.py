# -*- coding: utf-8 -*-
"""全库几何质量扫描：用可量化指标找出"外形可疑"的脚本。

指标（任一超标即列入待查）：
  solids      实体数过多（>6）：大量碎块，通常是布尔并集没生效或碎片没归并
  aspect      长宽比过大（>40）：细长条，常见于半径被压成 0
  fill        体积 / 包围盒体积 过小（<0.02）：只有薄壳或几根筋
  span        包围盒最大边 / 最小边 > 200：极端扁平
  tiny        最大边 < 5 mm：整体退化成点
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib
from OCC.Core.BRepGProp import brepgprop
from OCC.Core.GProp import GProp_GProps
from OCC.Core.TopAbs import TopAbs_SOLID
from OCC.Core.TopExp import TopExp_Explorer

from plant3d_occ.runner.sandbox import run_script_in_sandbox


def analyze(path, params=None):
    session, entry, shapes = run_script_in_sandbox(path, params or {})
    box = Bnd_Box()
    box.SetGap(0.0)
    vol = 0.0
    solids = 0
    for item in shapes:
        shape = getattr(item, "shape", item)
        try:
            brepbndlib.AddOptimal(shape, box, False, False)
        except (AttributeError, TypeError):
            brepbndlib.Add(shape, box)
        props = GProp_GProps()
        brepgprop.VolumeProperties(shape, props)
        vol += abs(props.Mass())
        exp = TopExp_Explorer(shape, TopAbs_SOLID)
        while exp.More():
            solids += 1
            exp.Next()
    if box.IsVoid():
        return None
    x0, y0, z0, x1, y1, z1 = box.Get()
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    dims = sorted([max(dx, 1e-6), max(dy, 1e-6), max(dz, 1e-6)])
    bbox_vol = dims[0] * dims[1] * dims[2]
    return {
        "solids": solids,
        "dims": [round(dx, 1), round(dy, 1), round(dz, 1)],
        "vol": round(vol, 1),
        "aspect": round(dims[2] / dims[0], 1),
        "fill": round(vol / bbox_vol, 4) if bbox_vol > 0 else 0.0,
        "max_dim": round(dims[2], 1),
        "ports": len(getattr(session, "ports", []) or []),
    }


def main():
    scan_dirs = sys.argv[1:] or [os.path.join(ROOT, "pyscripts", "custom_scripts")]
    targets = []
    for d in scan_dirs:
        if os.path.isfile(d):
            targets.append(d)
            continue
        for cur, _dirs, files in os.walk(d):
            if "__pycache__" in cur:
                continue
            for name in sorted(files):
                if name.endswith(".py"):
                    targets.append(os.path.join(cur, name))
    targets.sort()

    rows = []
    for path in targets:
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            m = analyze(path)
            if m is None:
                rows.append((stem, "EMPTY", {}, path))
                continue
            flags = []
            if m["solids"] > 6:
                flags.append("solids=%d" % m["solids"])
            if m["aspect"] > 40:
                flags.append("aspect=%.0f" % m["aspect"])
            if m["fill"] < 0.02:
                flags.append("fill=%.4f" % m["fill"])
            if m["max_dim"] < 5.0:
                flags.append("tiny")
            rows.append((stem, "FLAG" if flags else "ok", m, path, flags))
        except Exception as exc:  # noqa: BLE001
            rows.append((stem, "ERROR", {"err": "%s: %s" % (type(exc).__name__, exc)}, path))

    flagged = [r for r in rows if r[1] == "FLAG"]
    errors = [r for r in rows if r[1] in ("ERROR", "EMPTY")]
    print("扫描 %d 个脚本：ok=%d  flagged=%d  error=%d"
          % (len(rows), len(rows) - len(flagged) - len(errors), len(flagged), len(errors)))
    print()
    if flagged:
        print("%-34s %-6s %-28s %s" % ("脚本", "实体", "包围盒 (mm)", "问题"))
        for r in sorted(flagged, key=lambda x: -x[2]["solids"]):
            m = r[2]
            print("%-34s %-6d %-28s %s"
                  % (r[0], m["solids"], "%.0fx%.0fx%.0f" % tuple(m["dims"]), ", ".join(r[4])))
    if errors:
        print()
        print("异常：")
        for r in errors:
            print("  %-32s %s" % (r[0], r[2].get("err", "")))

    out = os.path.join(ROOT, "test_output", "geometry_scan.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fp:
        json.dump([{"stem": r[0], "state": r[1], "metrics": r[2],
                    "flags": r[4] if len(r) > 4 else []} for r in rows],
                  fp, ensure_ascii=False, indent=1)
    print()
    print("明细已写入:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
