# -*- coding: utf-8 -*-
"""Plant 3D Extended Primitives (`varmain.primitiv` curved, head, transition & elbow primitives).

Pure Manifold (`manifold3d`) solid modelling backend — zero OpenCASCADE dependency.
"""

import math

from ..core.body import ManifoldBody
from ..core.geometry_backend import get_geometry_backend
from .native import HALFSPHERE, CONE


def SPHERE(s, R=50.0, **kw):
    """Full sphere centered at (0, 0, 0) with radius R."""
    R = max(1e-3, float(R or 0.0))
    shape = get_geometry_backend("manifold").make_sphere(R)
    return ManifoldBody(s, shape, params={"R": R, "H": 2.0 * R})


def SPHERESEGMENT(s, R=50.0, P=25.0, Q=0.0, **kw):
    """Plant 3D SPHERESEGMENT(s, R, P, Q):
    Base point (0, 0, 0) is the center of the lower plane of the segment (Z in [0, P]).
    """
    R = max(1e-3, float(R or 0.0))
    Q = float(Q or 0.0)
    P = max(1e-3, float(P or 0.0))
    z0 = max(-R + 1e-4, min(R - 1e-4, Q))
    z1 = max(z0 + 1e-4, min(R, Q + P))
    theta_min = math.asin(max(-1.0, min(1.0, z0 / R)))
    theta_max = math.asin(max(-1.0, min(1.0, z1 / R)))
    shape = get_geometry_backend("manifold").make_sphere_segment(
        (0.0, 0.0, -z0), R, theta_min, theta_max, phi_sweep=2.0 * math.pi
    )
    return ManifoldBody(s, shape, params={"R": R, "P": P, "Q": Q, "H": z1 - z0})


def ELLIPSOIDHEAD(s, R=50.0, H=None, **kw):
    """Plant 3D ELLIPSOIDHEAD(s, R):
    Normalized ellipsoid head with base center at (0, 0, 0), height H along +Z.
    """
    R = max(1e-3, float(R or 0.0))
    h_real = float(H) if (H is not None and float(H) > 0.0) else R * 0.5
    shape = get_geometry_backend("manifold").make_ellipsoid_head(R, h_real)
    return ManifoldBody(s, shape, params={"R": R, "H": h_real})


def ELLIPSOIDHEAD2(s, R=50.0, **kw):
    return ELLIPSOIDHEAD(s, R=R, H=float(R or 0.0) * 0.5, **kw)


def ELLIPSOIDSEGMENT(s, RX=50.0, RY=30.0, A1=360.0, A2=0.0, A3=0.0, A4=180.0, **kw):
    RX = max(1e-3, float(RX or 0.0))
    RY = max(1e-3, float(RY or 0.0))
    A1 = float(A1 if A1 is not None else 360.0)
    A2 = float(A2 or 0.0)
    A3 = float(A3 or 0.0)
    A4 = float(A4 if A4 is not None else 180.0)
    t_min = math.radians(90.0 - max(A3, A4))
    t_max = math.radians(90.0 - min(A3, A4))
    phi = math.radians(max(1.0, min(360.0, A1)))
    shape = get_geometry_backend("manifold").make_sphere_segment(
        (0.0, 0.0, 0.0), 1.0, t_min, t_max, phi_sweep=phi, ref_radius=max(RX, RY)
    )
    body = ManifoldBody(s, shape, params={"RX": RX, "RY": RY, "H": 2.0 * RY})
    if abs(A2) > 1e-5:
        body.rotateZ(A2)
    body.rotateY(90.0)
    body.scaleXYZ(RX, RY, RY)
    return body


def TORISPHERICHEAD(s, R=50.0, **kw):
    R = max(1e-3, float(R or 0.0))
    h_real = R * 0.3872
    body = HALFSPHERE(s, R=R)
    body.scaleXYZ(1.0, 1.0, h_real / R)
    body.setParameters({"R": R, "H": h_real})
    return body


def TORISPHERICHEAD2(s, R=50.0, **kw):
    R = max(1e-3, float(R or 0.0))
    r2 = min(25.0, 0.45 * R)
    r1 = 2.0 * R
    term = max(0.0, (r1 - r2) ** 2 - (R - r2) ** 2)
    h_real = max(0.2 * R, r1 - math.sqrt(term))
    body = HALFSPHERE(s, R=R)
    body.scaleXYZ(1.0, 1.0, h_real / R)
    body.setParameters({"R": R, "H": h_real})
    return body


def TORISPHERICHEADH(s, R=50.0, H=20.0, **kw):
    R = max(1e-3, float(R or 0.0))
    h_real = float(H) if float(H or 0.0) > 0.0 else R * 0.3872
    body = HALFSPHERE(s, R=R)
    body.scaleXYZ(1.0, 1.0, h_real / R)
    body.setParameters({"R": R, "H": h_real})
    return body


TORISPERICHEAD = TORISPHERICHEAD
TORISPERICHEAD2 = TORISPHERICHEAD2
TORISPERICHEADH = TORISPHERICHEADH


def ARC3D2(s, D=25.0, D2=0.0, R=100.0, A=90.0, **kw):
    """Plant 3D ARC3D2(s, D, D2, R, A):
    D: first 1/2 diameter (pipe radius at port 0)
    D2: second 1/2 diameter (pipe radius at port 1; if <= 0, D is used)
    R: bend radius
    A: bend angle in degrees (0 < A <= 180)
    """
    r1 = max(1e-3, float(D or 0.0))
    r2 = float(D2) if (D2 is not None and float(D2) > 1e-4) else r1
    R = max(max(r1, r2) + 1e-3, float(R or 0.0))
    A = max(1.0, min(180.0, float(A if A is not None else 90.0)))
    rad = math.radians(A)

    if abs(A - 180.0) < 1e-4:
        mX = R
        cx, cy = R, R
        p0 = (R, 0.0, 0.0)
        d0 = (1.0, 0.0, 0.0)
        p1 = (R, 2.0 * R, 0.0)
        d1 = (1.0, 0.0, 0.0)
    else:
        mX = R * math.tan(rad / 2.0)
        cx, cy = mX, R
        p0 = (mX, 0.0, 0.0)
        d0 = (1.0, 0.0, 0.0)
        p1 = (-mX * math.cos(rad), mX * math.sin(rad), 0.0)
        d1 = (-math.cos(rad), math.sin(rad), 0.0)

    start_ang = math.radians(-90.0 - A)
    shape = get_geometry_backend("manifold").make_elbow(
        cx, cy, R, r2, r1, start_ang, rad, n_seg=0
    )
    body = ManifoldBody(s, shape, params={"D": r1, "D2": r2, "R": R, "A": A})
    body._arc_local_endpoints = ((p0, d0), (p1, d1))
    body.addPoint(p0, d0)
    body.addPoint(p1, d1)
    return body


def ARC3D(s, D=25.0, R=100.0, A=90.0, **kw):
    return ARC3D2(s, D=D, D2=D, R=R, A=A, **kw)


def ARC3DS(s, D=25.0, D2=0.0, R=100.0, A=90.0, S=3, **kw):
    """Plant 3D ARC3DS(s, D, D2, R, A, S) segmented miter elbow."""
    r1 = max(1e-3, float(D or 0.0))
    r2 = float(D2) if (D2 is not None and float(D2) > 1e-4) else r1
    R = max(max(r1, r2) + 1e-3, float(R or 0.0))
    A = max(1.0, min(180.0, float(A if A is not None else 90.0)))
    n_seg = max(1, int(S or 3))
    rad = math.radians(A)
    mX = R if abs(A - 180.0) < 1e-4 else R * math.tan(rad / 2.0)
    cx, cy = mX, R
    start_ang = math.radians(-90.0 - A)
    shape = get_geometry_backend("manifold").make_elbow(
        cx, cy, R, r2, r1, start_ang, rad, n_seg=n_seg
    )
    body = ManifoldBody(s, shape, params={"D": r1, "D2": r2, "R": R, "A": A, "S": n_seg})
    p0 = (mX, 0.0, 0.0)
    d0 = (1.0, 0.0, 0.0)
    if abs(A - 180.0) < 1e-4:
        p1 = (R, 2.0 * R, 0.0)
        d1 = (1.0, 0.0, 0.0)
    else:
        p1 = (-mX * math.cos(rad), mX * math.sin(rad), 0.0)
        d1 = (-math.cos(rad), math.sin(rad), 0.0)
    body._arc_local_endpoints = ((p0, d0), (p1, d1))
    body.addPoint(p0, d0)
    body.addPoint(p1, d1)
    return body


def PYRAMID(s, L=100.0, W=100.0, H=100.0, HT=0.0, **kw):
    """Plant 3D PYRAMID(s, L, W, H, HT=0.0)."""
    L = max(1e-3, float(L or 0.0))
    W = max(1e-3, float(W or 0.0))
    H = max(1e-3, float(H or 0.0))
    HT = float(HT or 0.0)
    shape = get_geometry_backend("manifold").make_pyramid(L, W, H, HT=HT)
    return ManifoldBody(s, shape, params={"L": L, "W": W, "H": H, "HT": HT if HT > 0 else H})


def ROUNDRECT(s, L=100.0, W=100.0, H=100.0, R2=30.0, E=0.0, **kw):
    """Plant 3D ROUNDRECT(s, L, W, H, R2, E=0.0):
    Smooth transition from LxW rectangle at Z=0 to circle R2 at (E, 0, H).
    """
    L = max(1e-3, float(L or 0.0))
    W = max(1e-3, float(W or 0.0))
    H = max(1e-3, float(H or 0.0))
    R2 = max(1e-3, float(R2 or 0.0))
    E = float(E or 0.0)
    shape = get_geometry_backend("manifold").make_roundrect(L, W, H, R2, E=E)
    body = ManifoldBody(s, shape, params={"L": L, "W": W, "H": H, "R2": R2, "E": E})
    body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    body.addPoint((E, 0.0, H), (0.0, 0.0, 1.0))
    return body


def ELLIPSE(s, R1=50.0, R2=30.0, A1=0.0, A2=6.283185307179586, H=0.05, **kw):
    """Plant 3D 兼容 ELLIPSE(s, R1, R2, A1, A2)：薄椭圆截面体，供 LOFT(s, e1, e2) 放样使用。"""
    from .native import CYLINDER
    h_val = max(0.05, float(H if H is not None else 0.05))
    return CYLINDER(s, R1=R1, R2=R2, H=h_val, O=0.0)


def LOFT(s, p1=None, p2=None, profiles=None, **kw):
    """Plant 3D 兼容 LOFT(s, e1, e2)：基于两个凸截面形体的 batch_hull() 实现精确双截面放样。"""
    e1 = p1
    e2 = p2
    if e1 is None and profiles and len(profiles) >= 2:
        e1, e2 = profiles[0], profiles[1]
    if e1 is not None and e2 is not None:
        s1 = getattr(e1, "shape", None)
        s2 = getattr(e2, "shape", None)
        m1 = getattr(s1, "_manifold", s1)
        m2 = getattr(s2, "_manifold", s2)
        if m1 is not None and m2 is not None:
            try:
                import manifold3d as _m3d
                from ..core.geometry_backend import ManifoldShape
                lofted = _m3d.Manifold.batch_hull([m1, m2])
                return ManifoldBody(s, ManifoldShape(lofted), params=dict(kw))
            except Exception:
                pass
    return PYRAMID(s, L=float(kw.get("L", 100.0)), W=float(kw.get("W", 100.0)), H=float(kw.get("H", 100.0)))
