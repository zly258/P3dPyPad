#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standalone self-test for P3dPyPad's optional Manifold3D modelling backend.

Runs completely without ``pythonocc-core`` by enabling ``P3D_KERNEL=manifold``.
Verifies volume, bounding box, watertightness, triangle counts, transforms,
booleans, port ECS/local semantics, session finalization, and mesh/edge adapters.

Usage (from repository root):
    python tools/lightweight_baseline/manifold_selftest.py
"""

from __future__ import annotations

import math
import os
import sys

# Ensure repository root is importable and Manifold kernel is selected before imports.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

os.environ["P3D_KERNEL"] = "manifold"

import numpy as np  # noqa: E402

from plant3d_occ.core.backend import (  # noqa: E402
    _mesh_from_shape,
    get_active_kernel,
    install_backend,
)
from plant3d_occ.core.geometry_backend import is_manifold_shape  # noqa: E402
from plant3d_occ.core.math3d import mPoint, mTransform, mVector  # noqa: E402
from plant3d_occ.core.session import OccSession  # noqa: E402
from plant3d_occ.primitives.extended import (  # noqa: E402
    ARC3D,
    ARC3D2,
    ARC3DS,
    ELLIPSOIDHEAD,
    ELLIPSOIDSEGMENT,
    PYRAMID,
    ROUNDRECT,
    SPHERE,
    SPHERESEGMENT,
    TORISPHERICHEAD,
)
from plant3d_occ.primitives.native import (  # noqa: E402
    BOX,
    CONE,
    CYLINDER,
    HALFSPHERE,
    TORUS,
)
from plant3d_occ.renderer.mesher import extract_mesh_and_bounds  # noqa: E402


def _assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(
            f"{label}: expected {expected:.6f} +/- {tol}, got {actual:.6f} (diff={abs(actual - expected):.6f})"
        )


def _assert_bbox(actual, expected, tol: float, label: str) -> None:
    for i, axis in enumerate(("xmin", "ymin", "zmin", "xmax", "ymax", "zmax")):
        _assert_close(actual[i], expected[i], tol, f"{label}.{axis}")


def run_selftest() -> int:
    assert install_backend(kernel="manifold") is True
    assert get_active_kernel() == "manifold"

    s = OccSession()
    rows = []

    def check_body(name: str, body, expected_vol=None, vol_rel_tol=0.02, expected_bbox=None, bbox_tol=0.05):
        sh = body.shape
        assert is_manifold_shape(sh), f"{name}: shape is not ManifoldShape"
        assert sh.is_valid(), f"{name}: shape is not valid manifold"
        vol = sh.volume()
        bb = sh.bounding_box()
        ntri = sh.num_tri()
        assert vol > 0.0 and ntri > 0, f"{name}: empty geometry"

        err_pct = 0.0
        if expected_vol is not None:
            err_pct = abs(vol - expected_vol) / max(expected_vol, 1e-9) * 100.0
            if err_pct > vol_rel_tol * 100.0:
                raise AssertionError(
                    f"{name}: volume error {err_pct:.3f}% > {vol_rel_tol * 100:.2f}% "
                    f"(actual={vol:.2f}, expected={expected_vol:.2f})"
                )
        if expected_bbox is not None:
            _assert_bbox(bb, expected_bbox, bbox_tol, name)
        rows.append((name, vol, err_pct, bb, ntri))
        body.erase()

    # 1. Native primitives
    check_body(
        "BOX(100,80,60)",
        BOX(s, L=100.0, W=80.0, H=60.0),
        expected_vol=100.0 * 80.0 * 60.0,
        vol_rel_tol=1e-6,
        expected_bbox=(-30.0, -50.0, -40.0, 30.0, 50.0, 40.0),
        bbox_tol=1e-6,
    )
    check_body(
        "CYLINDER(R=50,H=100)",
        CYLINDER(s, R=50.0, H=100.0),
        expected_vol=math.pi * 50.0**2 * 100.0,
        vol_rel_tol=0.015,
        expected_bbox=(-50.0, -50.0, 0.0, 50.0, 50.0, 100.0),
        bbox_tol=1e-4,
    )
    check_body(
        "CYLINDER_BORE(R=50,H=100,O=30)",
        CYLINDER(s, R=50.0, H=100.0, O=30.0),
        expected_vol=math.pi * (50.0**2 - 30.0**2) * 100.0,
        vol_rel_tol=0.02,
        expected_bbox=(-50.0, -50.0, 0.0, 50.0, 50.0, 100.0),
        bbox_tol=1e-4,
    )
    # Elliptical cylinder regression (locks X=R1, Y=R2, Z=H as in test_primitives_geometry.py)
    check_body(
        "CYLINDER_ELLIPSE(R1=60,R2=110,H=22)",
        CYLINDER(s, R1=60.0, R2=110.0, H=22.0),
        expected_vol=math.pi * 60.0 * 110.0 * 22.0,
        vol_rel_tol=0.015,
        expected_bbox=(-60.0, -110.0, 0.0, 60.0, 110.0, 22.0),
        bbox_tol=1e-4,
    )
    check_body(
        "CONE_CONCENTRIC(R1=60,R2=30,H=120)",
        CONE(s, R1=60.0, R2=30.0, H=120.0, E=0.0),
        expected_vol=(math.pi * 120.0 / 3.0) * (60.0**2 + 60.0 * 30.0 + 30.0**2),
        vol_rel_tol=0.015,
        expected_bbox=(-60.0, -60.0, 0.0, 60.0, 60.0, 120.0),
        bbox_tol=1e-4,
    )
    # Eccentric cone (Cavalieri's principle: exact volume equals concentric frustum!)
    check_body(
        "CONE_ECCENTRIC(R1=100,R2=50,H=200,E=40)",
        CONE(s, R1=100.0, R2=50.0, H=200.0, E=40.0),
        expected_vol=(math.pi * 200.0 / 3.0) * (100.0**2 + 100.0 * 50.0 + 50.0**2),
        vol_rel_tol=0.015,
        expected_bbox=(-100.0, -100.0, 0.0, 100.0, 100.0, 200.0),
        bbox_tol=1e-4,
    )
    check_body(
        "TORUS(R1=100,R2=20)",
        TORUS(s, R1=100.0, R2=20.0),
        expected_vol=2.0 * (math.pi**2) * 100.0 * (20.0**2),
        vol_rel_tol=0.03,
        expected_bbox=(-120.0, -120.0, -20.0, 120.0, 120.0, 20.0),
        bbox_tol=1e-4,
    )
    check_body(
        "HALFSPHERE(R=50)",
        HALFSPHERE(s, R=50.0),
        expected_vol=(2.0 / 3.0) * math.pi * 50.0**3,
        vol_rel_tol=0.02,
        expected_bbox=(-50.0, -50.0, 0.0, 50.0, 50.0, 50.0),
        bbox_tol=1e-4,
    )

    # 2. Extended primitives
    check_body(
        "SPHERE(R=50)",
        SPHERE(s, R=50.0),
        expected_vol=(4.0 / 3.0) * math.pi * 50.0**3,
        vol_rel_tol=0.02,
        expected_bbox=(-50.0, -50.0, -50.0, 50.0, 50.0, 50.0),
        bbox_tol=1e-4,
    )
    check_body(
        "SPHERESEGMENT(R=50,P=30,Q=10)",
        SPHERESEGMENT(s, R=50.0, P=30.0, Q=10.0),
        expected_bbox=(-math.sqrt(50.0**2 - 10.0**2), -math.sqrt(50.0**2 - 10.0**2), 0.0,
                       math.sqrt(50.0**2 - 10.0**2), math.sqrt(50.0**2 - 10.0**2), 30.0),
        bbox_tol=0.2,
    )
    check_body(
        "ELLIPSOIDHEAD(R=100,H=50)",
        ELLIPSOIDHEAD(s, R=100.0, H=50.0),
        expected_vol=(2.0 / 3.0) * math.pi * 100.0 * 100.0 * 50.0,
        vol_rel_tol=0.02,
        expected_bbox=(-100.0, -100.0, 0.0, 100.0, 100.0, 50.0),
        bbox_tol=1e-4,
    )
    check_body(
        "ELLIPSOIDSEGMENT(RX=60,RY=40,A1=180)",
        ELLIPSOIDSEGMENT(s, RX=60.0, RY=40.0, A1=180.0, A2=0.0, A3=0.0, A4=180.0),
    )
    check_body(
        "TORISPHERICHEAD(R=80)",
        TORISPHERICHEAD(s, R=80.0),
        expected_bbox=(-80.0, -80.0, 0.0, 80.0, 80.0, 80.0 * 0.3872),
        bbox_tol=0.05,
    )
    check_body(
        "ARC3D(D=30,R=120,A=90)",
        ARC3D(s, D=30.0, R=120.0, A=90.0),
        expected_vol=120.0 * (math.pi / 2.0) * math.pi * 30.0**2,
        vol_rel_tol=0.025,
    )
    check_body(
        "ARC3D2(D=60,D2=40,R=150,A=90)",
        ARC3D2(s, D=60.0, D2=40.0, R=150.0, A=90.0),
        expected_vol=150.0 * (math.pi / 2.0) * math.pi * (60.0**2 + 60.0 * 40.0 + 40.0**2) / 3.0,
        vol_rel_tol=0.025,
    )
    check_body(
        "ARC3DS(D=40,R=120,A=90,S=3)",
        ARC3DS(s, D=40.0, R=120.0, A=90.0, S=3),
    )
    check_body(
        "PYRAMID(L=100,W=80,H=60,HT=120)",
        PYRAMID(s, L=100.0, W=80.0, H=60.0, HT=120.0),
        expected_vol=(60.0 / 3.0) * (100.0 * 80.0 + 50.0 * 40.0 + math.sqrt(8000.0 * 2000.0)),
        vol_rel_tol=1e-6,
        expected_bbox=(-50.0, -40.0, 0.0, 50.0, 40.0, 60.0),
        bbox_tol=1e-6,
    )
    check_body(
        "ROUNDRECT(L=200,W=160,H=150,R2=50,E=20)",
        ROUNDRECT(s, L=200.0, W=160.0, H=150.0, R2=50.0, E=20.0),
        expected_bbox=(-100.0, -80.0, 0.0, 100.0, 80.0, 150.0),
        bbox_tol=1e-4,
    )

    # 3. Structural & Divsub (optional if var_basic is present in full checkout)
    try:
        from plant3d_occ.primitives.divsub import (
            CBOLT6_001,
            CBOLT_001,
            CNUT6_001,
            CSTE_C,
            CSTE_H,
            CSTE_L,
            CSTE_O,
            CSTE_T,
            CSTE_U,
            NUT_BOLT_HEAD_6_001,
        )

        check_body("CSTE_H(100,100,8,300)", CSTE_H(s, W=100.0, H=100.0, T=8.0, L=300.0),
                   expected_bbox=(-50.0, -50.0, 0.0, 50.0, 50.0, 300.0), bbox_tol=1e-4)
        check_body("CSTE_U(100,50,6,300)", CSTE_U(s, W=100.0, H=50.0, T=6.0, L=300.0),
                   expected_bbox=(-50.0, -25.0, 0.0, 50.0, 25.0, 300.0), bbox_tol=1e-4)
        check_body("CSTE_L(60,60,6,200)", CSTE_L(s, W=60.0, H=60.0, T=6.0, L=200.0),
                   expected_bbox=(-30.0, -30.0, 0.0, 30.0, 30.0, 200.0), bbox_tol=1e-4)
        check_body("CSTE_T(80,60,8,200)", CSTE_T(s, W=80.0, H=60.0, T=8.0, L=200.0))
        check_body("CSTE_C(100,50,20,5,200)", CSTE_C(s, W=100.0, H=50.0, B=20.0, T=5.0, L=200.0))
        check_body("CSTE_O(80,60,5,200)", CSTE_O(s, W=80.0, H=60.0, T=5.0, L=200.0),
                   expected_vol=(80.0 * 60.0 - 70.0 * 50.0) * 200.0, vol_rel_tol=1e-6)
        check_body("NUT_BOLT_HEAD_6_001(W=24,H=12)", NUT_BOLT_HEAD_6_001(s, W=24.0, H=12.0))
        check_body("CNUT6_001(D=16)", CNUT6_001(s, D=16.0))
        check_body("CBOLT6_001(D=16,L=60)", CBOLT6_001(s, D=16.0, L=60.0))
        check_body("CBOLT_001(D=16,L=60)", CBOLT_001(s, D=16.0, L=60.0))
    except ImportError as exc:
        print(f"[INFO] 跳过 structural/divsub 检查（缺少依赖模块: {exc}）")

    # 4. Booleans (coplanar touching union + 0.01mm placeholder seed + cut + intersect)
    seed = CYLINDER(s, R=0.01, H=0.01)
    a = BOX(s, L=100.0, W=100.0, H=100.0)
    b = BOX(s, L=100.0, W=100.0, H=100.0).translate((100.0, 0.0, 0.0))  # exact coplanar touch at x=50
    seed.uniteWith(a)
    a.erase()
    seed.uniteWith(b)
    b.erase()
    hole = CYLINDER(s, R=20.0, H=200.0).translate((50.0, 0.0, -100.0))
    seed.subtractFrom(hole)
    hole.erase()
    expected_bool_vol = 2.0 * (100.0**3) - math.pi * (20.0**2) * 100.0
    check_body(
        "BOOL_SEED_COPLANAR_CUT",
        seed,
        expected_vol=expected_bool_vol,
        vol_rel_tol=0.015,
        expected_bbox=(-50.0, -50.0, -50.0, 150.0, 50.0, 50.0),
        bbox_tol=1e-4,
    )

    # 5. Transforms, mTransform, local vs ECS port semantics & large coordinates (>50,000 mm)
    s2 = OccSession()
    cyl = CYLINDER(s2, R=50.0, H=200.0)
    t = mTransform().rotateY(math.pi / 2.0).translate((50000.0, 20000.0, -10000.0))
    cyl.setTransformationMatrix(t)
    # Local port 1 stays (0, 0, 200); ECS port 1 becomes (50200, 20000, -10000)
    p_local = cyl.pointAt(1, inECS=0)
    p_ecs = cyl.pointAt(1, inECS=1)
    _assert_close(p_local.z(), 200.0, 1e-6, "port.local.z")
    _assert_close(p_ecs.x(), 50200.0, 1e-4, "port.ecs.x")
    _assert_close(p_ecs.y(), 20000.0, 1e-4, "port.ecs.y")
    _assert_close(p_ecs.z(), -10000.0, 1e-4, "port.ecs.z")

    # Session finalization + _mesh_from_shape + extract_mesh_and_bounds
    finals = s2.get_final_shapes()
    assert len(finals) == 1 and is_manifold_shape(finals[0])
    bb_large = finals[0].bounding_box()
    _assert_bbox(bb_large, (50000.0, 19950.0, -10050.0, 50200.0, 20050.0, -9950.0), 1e-4, "LARGE_COORD_50000")

    md = _mesh_from_shape(finals[0])
    assert not md.IsNull() and len(md.verts) > 0 and len(md.tris) > 0 and len(md.edges) > 0
    assert md.verts.dtype == np.float64 and md.tris.dtype == np.int32 and md.edges.dtype == np.float64

    tris, bounds = extract_mesh_and_bounds(finals)
    assert len(tris) == len(md.tris)
    _assert_bbox(bounds, bb_large, 1e-4, "MESHER_BOUNDS")

    # Print summary table
    print(f"{'Primitive':40s} | {'Volume':>12s} | {'Err%':>6s} | {'Tris':>6s} | BBox")
    print("-" * 115)
    for name, vol, err_pct, bb, ntri in rows:
        bb_str = "(" + ", ".join(f"{v:.1f}" for v in bb) + ")"
        print(f"{name:40s} | {vol:12.2f} | {err_pct:5.2f}% | {ntri:6d} | {bb_str}")
    print("-" * 115)
    print(f"ALL {len(rows)} PRIMITIVES + BOOLEANS + TRANSFORMS + LARGE_COORD + MESHER PASSED (kernel={get_active_kernel()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_selftest())
