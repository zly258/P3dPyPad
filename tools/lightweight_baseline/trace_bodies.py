# -*- coding: utf-8 -*-
"""操作级 A/B 追踪：monkey-patch ManifoldBody 的建模方法，记录每个脚本在指定内核下
每次图元构造/变换/布尔后的体积与 bbox，用于定位 OCC↔Manifold 的第一分叉操作。

用法: python tools/lightweight_baseline/trace_bodies.py <kernel> <script.py> > trace_<kernel>.json
"""
import json
import os
import sys

kernel = sys.argv[1]
script = sys.argv[2]
os.environ["P3D_KERNEL"] = kernel
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from plant3d_manifold.core.backend import install_backend
install_backend(kernel=kernel)

from plant3d_manifold.core import body as body_mod
from plant3d_manifold.catalog.model import inspect_script
from plant3d_manifold.runner.sandbox import run_script_in_sandbox

LOG = []


def _meas(b):
    sh = b.shape if hasattr(b, "shape") else b
    if sh is None:
        return None, None
    try:
        if hasattr(sh, "volume"):
            return round(float(sh.volume()), 2), [round(x, 2) for x in sh.bounding_box()]
        from OCC.Core.GProp import GProp_GProps
        from OCC.Core.BRepGProp import brepgprop
        from OCC.Core.Bnd import Bnd_Box
        from OCC.Core.BRepBndLib import brepbndlib
        p = GProp_GProps()
        brepgprop.VolumeProperties(sh, p)
        bx = Bnd_Box()
        brepbndlib.Add(sh, bx)
        return round(p.Mass(), 2), [round(x, 2) for x in bx.Get()]
    except Exception as e:
        return "ERR:" + str(e)[:60], None


ManifoldBody = body_mod.ManifoldBody
_orig = {}


def wrap(name):
    orig = getattr(ManifoldBody, name)
    _orig[name] = orig

    def wrapper(self, *a, **kw):
        r = orig(self, *a, **kw)
        v, bb = _meas(self)
        LOG.append({"op": name, "args": repr(a)[:120], "vol": v, "bbox": bb})
        return r
    return wrapper


for m in ("uniteWith", "subtractFrom", "intersectWith", "translate", "rotateX", "rotateY",
          "rotateZ", "scale", "scaleXYZ", "erase", "clone"):
    if hasattr(ManifoldBody, m):
        setattr(ManifoldBody, m, wrap(m))

# 图元构造层：包 primitives 模块函数
from plant3d_manifold.primitives import native as native_mod
for fn in ("BOX", "CYLINDER", "CONE", "TORUS", "HALFSPHERE"):
    if hasattr(native_mod, fn):
        def mk(f=fn):
            orig = getattr(native_mod, f)

            def w(*a, **kw):
                r = orig(*a, **kw)
                v, bb = _meas(r)
                LOG.append({"op": "PRIM:" + f, "args": repr(kw or a)[:120], "vol": v, "bbox": bb})
                return r
            return w
        setattr(native_mod, fn, mk())

job = inspect_script(script, auto_generate_sizes=True)
sizes = job.get("sizes") or []
call = dict(sizes[len(sizes) // 2].get("call") or {}) if sizes else dict(job.get("defaults") or {})
session, entry, shapes = run_script_in_sandbox(script, call)
final = []
for sh in shapes:
    v, bb = _meas(sh)
    final.append({"vol": v, "bbox": bb})
print(json.dumps({"kernel": kernel, "script": script, "preset": sizes[len(sizes)//2].get("preset") if sizes else None,
                  "ops": LOG, "final": final}, ensure_ascii=False, indent=1))
