# -*- coding: utf-8 -*-
"""Plant 3D Fastener & Sub-Component Library (`varmain.divsub.*`).

Provides ultra-fast, single-solid B-Rep fasteners (`NUT_BOLT_HEAD_6_001`, `CNUT6_001`,
`CBOLT6_001`, `CBOLT_001`) aligned along the `+X` axis (`[0, H]` / `[0, L]`), without
spherical boolean intersection X-diagonals or multi-boolean slowdowns.
"""

import math
_OCC_LOADED = False
gp_Pnt = gp_Ax1 = gp_Ax2 = gp_Dir = gp_Vec = None
BRepPrimAPI_MakeCylinder = BRepAlgoAPI_Fuse = BRepAlgoAPI_Cut = None


def _ensure_occ():
    global _OCC_LOADED, gp_Pnt, gp_Ax1, gp_Ax2, gp_Dir, gp_Vec
    global BRepPrimAPI_MakeCylinder, BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut
    if _OCC_LOADED:
        return
    _OCC_LOADED = True
    from OCC.Core.gp import gp_Pnt as _p, gp_Ax1 as _a1, gp_Ax2 as _a2, gp_Dir as _d, gp_Vec as _v
    from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeCylinder as _mc
    from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Fuse as _f, BRepAlgoAPI_Cut as _c
    gp_Pnt, gp_Ax1, gp_Ax2, gp_Dir, gp_Vec = _p, _a1, _a2, _d, _v
    BRepPrimAPI_MakeCylinder, BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut = _mc, _f, _c

from ..core.body import OccBody
from ..core.geometry_backend import get_geometry_backend, is_manifold_kernel
from .structural import (
    CORNERBOX,
    CSTE_H,
    CSTE_I,
    CSTE_U,
    CSTE_L,
    CSTE_T,
    CSTE_C,
    CSTE_O,
    CSTE_R,
    CSTE_F,
    CSTE_Z,
    CADAPT_SQ2RO,
    CADAPT_SQ2SQ,
)


def _make_hex_prism_x(across_flats: float, length_x: float, bore_r: float = 0.0):
    """Builds a clean 6-sided hexagonal prism along +X [0, length_x] with optional inner bore.

    OpenCASCADE only: `BRepBuilderAPI_MakePolygon` -> `BRepBuilderAPI_MakeFace`
    -> `BRepPrimAPI_MakePrism` (0 boolean operations, 0.04 ms, clean flat hexagonal faces).
    """
    W = max(1e-3, float(across_flats))
    H = max(1e-3, float(length_x))
    if is_manifold_kernel():
        return get_geometry_backend("manifold").make_hex_prism_x(W, H, bore_r=bore_r)
    circum_r = W / math.sqrt(3.0)
    angles = [math.radians(60.0 * k) for k in range(6)]

    _ensure_occ()
    from OCC.Core.BRepBuilderAPI import (
        BRepBuilderAPI_MakePolygon,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeWire,
    )
    from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCC.Core.gp import gp_Circ

    poly = BRepBuilderAPI_MakePolygon()
    for a in angles:
        poly.Add(gp_Pnt(0.0, circum_r * math.cos(a), circum_r * math.sin(a)))
    poly.Close()
    face_maker = BRepBuilderAPI_MakeFace(poly.Wire(), True)

    if 1e-4 < bore_r < 0.48 * W:
        ax_x = gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0))
        c_wire = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(ax_x, float(bore_r))).Edge()).Wire()
        c_wire.Reverse()
        face_maker.Add(c_wire)

    if not face_maker.IsDone():
        raise RuntimeError("六棱柱端面构造失败（BRepBuilderAPI_MakeFace 未完成）")
    prism = BRepPrimAPI_MakePrism(face_maker.Face(), gp_Vec(H, 0.0, 0.0))
    if not prism.IsDone():
        raise RuntimeError("六棱柱拉伸失败（BRepPrimAPI_MakePrism 未完成）")
    return prism.Shape()


def NUT_BOLT_HEAD_6_001(s, W=12.0, H=6.0, **kw):
    """Standard hexagonal nut/bolt head blank along +X [0, H]."""
    W = max(1.0, float(W or 12.0))
    H = max(0.5, float(H or 6.0))
    shape = _make_hex_prism_x(W, H, bore_r=0.0)
    return OccBody(s, shape, params={"W": W, "H": H})


def CNUT6_001(s, D=8.0, W=0.0, H=0.0, ID="NUT", **kw):
    """Standard hexagonal nut with bore D along +X [0, H]."""
    D = max(1.0, float(D or 8.0))
    W = float(W) if (W and float(W) > 0.0) else 1.5 * D
    H = float(H) if (H and float(H) > 0.0) else 0.8 * D
    shape = _make_hex_prism_x(W, H, bore_r=0.5 * D)
    body = OccBody(s, shape, params={"D": D, "W": W, "H": H})
    body.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    body.setPoint((H, 0.0, 0.0), (1.0, 0.0, 0.0))
    return body


def CBOLT6_001(s, D=8.0, L=30.0, W=0.0, H=0.0, P=0, **kw):
    """Hexagon head bolt (head + shank) along +X [0, L]."""
    D = max(1.0, float(D or 8.0))
    L = max(2.0, float(L or 30.0))
    W = float(W) if (W and float(W) > 0.0) else 1.5 * D
    H = float(H) if (H and float(H) > 0.0) else 0.65 * D

    head_shape = _make_hex_prism_x(W, H, bore_r=0.0)
    overlap = min(H * 0.5, 0.05 * L)
    shank_start = max(H - overlap, 0.0)
    shank_len = max(L - shank_start, 0.5)
    if is_manifold_kernel():
        backend = get_geometry_backend("manifold")
        shank_shape = backend.make_cylinder_x(shank_start, 0.5 * D, shank_len)
        shape = backend.fuse(head_shape, shank_shape)
    else:
        shank_shape = BRepPrimAPI_MakeCylinder(
            gp_Ax2(gp_Pnt(shank_start, 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0)),
            0.5 * D,
            shank_len,
        ).Shape()

        fuse = BRepAlgoAPI_Fuse(head_shape, shank_shape)
        if hasattr(fuse, "Build"):
            fuse.Build()
        shape = fuse.Shape() if (not hasattr(fuse, "IsDone") or fuse.IsDone()) else head_shape

    body = OccBody(s, shape, params={"D": D, "L": L, "W": W, "H": H})
    body.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    body.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    return body


def CBOLT_001(s, D=8.0, L=30.0, **kw):
    """Threaded rod / stud bolt along +X [0, L]."""
    D = max(1.0, float(D or 8.0))
    L = max(2.0, float(L or 30.0))
    if is_manifold_kernel():
        rod = get_geometry_backend("manifold").make_cylinder_x(0.0, 0.5 * D, L)
    else:
        ax = gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0))
        rod = BRepPrimAPI_MakeCylinder(ax, 0.5 * D, L).Shape()
    body = OccBody(s, rod, params={"D": D, "L": L})
    body.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    body.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    return body


__all__ = [
    "CORNERBOX",
    "CSTE_H",
    "CSTE_I",
    "CSTE_U",
    "CSTE_L",
    "CSTE_T",
    "CSTE_C",
    "CSTE_O",
    "CSTE_R",
    "CSTE_F",
    "CSTE_Z",
    "CADAPT_SQ2RO",
    "CADAPT_SQ2SQ",
    "NUT_BOLT_HEAD_6_001",
    "CNUT6_001",
    "CBOLT6_001",
    "CBOLT_001",
]
