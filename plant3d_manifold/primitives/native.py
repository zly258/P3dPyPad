# -*- coding: utf-8 -*-
"""Plant 3D Core Primitives (`varmain.primitiv` native primitives).

Pure Manifold (`manifold3d`) solid modelling backend — zero OpenCASCADE dependency.
"""

from ..core.body import ManifoldBody
from ..core.geometry_backend import get_geometry_backend


def _make_native_eccentric_cone(r1: float, r2: float, h: float, ecc_x: float):
    """Builds an eccentric cone/frustum via the Manifold loft backend."""
    return get_geometry_backend("manifold").make_cone(r1, r2, h, E=ecc_x)


def BOX(s, L=100.0, W=100.0, H=100.0, **kw):
    """Plant 3D BOX(s, L, W, H):
    Centered at origin (0, 0, 0):
      - X extent is H: [-H/2, +H/2]
      - Y extent is L: [-L/2, +L/2]
      - Z extent is W: [-W/2, +W/2]
    """
    L = max(1e-3, float(L or 0.0))
    W = max(1e-3, float(W or 0.0))
    H = max(1e-3, float(H or 0.0))
    shape = get_geometry_backend("manifold").make_box(L, W, H)
    return ManifoldBody(s, shape, params={"L": L, "W": W, "H": H})


def CYLINDER(s, *args, R=0.0, R1=0.0, R2=0.0, H=0.0, O=0.0, **kw):
    """Plant 3D CYLINDER(s, R, H, O=0.0) or CYLINDER(s, R1, R2, H, O=0.0).
    Base center at (0, 0, 0), height H along +Z [0, H], inner bore radius O.
    """
    if len(args) == 2:
        R, H = float(args[0]), float(args[1])
    elif len(args) == 3:
        R, H, O = float(args[0]), float(args[1]), float(args[2])
    elif len(args) >= 4:
        R1, R2, H, O = float(args[0]), float(args[1]), float(args[2]), float(args[3])

    R = float(R or 0.0)
    R1 = float(R1 or 0.0)
    R2 = float(R2 or 0.0)
    raw_H = float(H or 0.0)
    O = float(O or 0.0)

    is_elliptical = (R1 > 0.0 and R2 > 0.0 and abs(R1 - R2) > 1e-5)
    raw_R = R1 if (R1 > 0.0 and R <= 0.0) else R
    risks = getattr(s, "acis_risks", None)
    if isinstance(risks, list):
        if raw_R <= 0.0 or raw_H <= 0.0:
            risks.append({
                "kind": "cylinder_nonpositive",
                "severity": "error",
                "R": raw_R, "H": raw_H, "O": O,
                "message": "CYLINDER 存在非正尺寸 (R=%.3f, H=%.3f, O=%.3f)，Plant 3D 真机 ACIS 会报 RuntimeError: eInvalidInput" % (raw_R, raw_H, O),
            })
        elif O > 0.0 and O >= raw_R:
            risks.append({
                "kind": "cylinder_bore_ge_outer",
                "severity": "error",
                "R": raw_R, "H": raw_H, "O": O,
                "message": "CYLINDER 内孔半径 O=%.3f >= 外径 R=%.3f (H=%.3f)，Plant 3D 真机 ACIS 会报 RuntimeError: eInvalidInput" % (O, raw_R, raw_H),
            })
        elif O > 0.0 and raw_H <= 3.5:
            risks.append({
                "kind": "cylinder_thin_hollow",
                "severity": "warning",
                "R": raw_R, "H": raw_H, "O": O,
                "message": "极薄空心圆柱 CYLINDER(R=%.2f, H=%.2f, O=%.2f)：部分尺寸下 ACIS 可能报 eInvalidInput，建议改用实心 CYLINDER(O=0.0) + subtractFrom 挖孔" % (raw_R, raw_H, O),
            })

    H = max(1e-3, raw_H)
    if R1 > 0.0 and R <= 0.0:
        R = R1
    R = max(1e-3, R)

    outer = get_geometry_backend("manifold").make_cylinder(
        R=R, H=H, O=O, R1=R1 if is_elliptical else 0.0, R2=R2 if is_elliptical else 0.0
    )
    body = ManifoldBody(s, outer, params={"R": R, "R1": R1 or R, "R2": R2 or R, "H": H, "O": O})
    body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    body.addPoint((0.0, 0.0, H), (0.0, 0.0, 1.0))
    return body


def CONE(s, R1=50.0, R2=25.0, H=100.0, E=0.0, **kw):
    """Plant 3D CONE(s, R1, R2, H, E=0.0):
    Base at (0, 0, 0) with radius R1 (Z=0), top at (E, 0, H) with radius R2 (Z=H).
    """
    R1 = max(0.0, float(R1 or 0.0))
    R2 = max(0.0, float(R2 or 0.0))
    H = max(1e-3, float(H or 0.0))
    E = float(E or 0.0)
    if R1 < 1e-4 and R2 < 1e-4:
        R1 = 1e-3

    shape = get_geometry_backend("manifold").make_cone(R1, R2, H, E=E)
    body = ManifoldBody(s, shape, params={"R1": R1, "R2": R2, "H": H, "E": E})
    body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    body.addPoint((E, 0.0, H), (0.0, 0.0, 1.0))
    return body


def TORUS(s, R1=100.0, R2=15.0, **kw):
    """Plant 3D TORUS(s, R1, R2):
    Centered at (0, 0, 0) in XY plane, revolution axis along Z.
    """
    R1 = max(1e-3, float(R1 or 0.0))
    R2 = max(1e-3, float(R2 or 0.0))
    if R1 <= R2:
        R1 = R2 + 1e-3
    shape = get_geometry_backend("manifold").make_torus(R1, R2)
    return ManifoldBody(s, shape, params={"R1": R1, "R2": R2})


def HALFSPHERE(s, R=50.0, **kw):
    """Plant 3D HALFSPHERE(s, R):
    Base center at (0, 0, 0), dome extending [0, R] along +Z.
    """
    R = max(1e-3, float(R or 0.0))
    shape = get_geometry_backend("manifold").make_halfsphere(R)
    return ManifoldBody(s, shape, params={"R": R, "H": R})
