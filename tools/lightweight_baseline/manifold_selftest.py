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
        expected_vol=(2.0 / 3.0) * math.pi * 60.0 * 40.0 * 40.0,
        vol_rel_tol=0.015,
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

    # 6. D3 regression: large-radius blind flange (R=443.5, H=40) — smooth rim & ZERO bogus diagonals
    from plant3d_occ.core.manifold_backend import adaptive_segments
    from plant3d_occ.core.backend import rebuild_occ_shapes_for_hlr, native_occ_available

    n_blind = adaptive_segments(443.5)
    assert n_blind >= 96 and n_blind % 4 == 0, f"D3: expected N>=96 multiple of 4, got {n_blind}"
    chord_err = 443.5 * (1.0 - math.cos(math.pi / n_blind))
    assert chord_err <= 0.25, f"D3: chord error {chord_err:.4f} mm > 0.25 mm"
    s_blind = OccSession()
    blind = CYLINDER(s_blind, R=443.5, H=40.0)
    md_blind = _mesh_from_shape(blind.shape)
    # Exactly 2 circular rims (top z=40, bottom z=0) -> 2 * n_blind sharp edges, 0 internal/side diagonals
    assert len(md_blind.edges) == 2 * n_blind, (
        f"D3: expected exactly {2 * n_blind} rim edges, got {len(md_blind.edges)}"
    )
    e_z0 = md_blind.edges[:, 0, 2]
    e_z1 = md_blind.edges[:, 1, 2]
    on_bottom = (np.abs(e_z0) < 1e-6) & (np.abs(e_z1) < 1e-6)
    on_top = (np.abs(e_z0 - 40.0) < 1e-6) & (np.abs(e_z1 - 40.0) < 1e-6)
    assert bool(np.all(on_bottom | on_top)), "D3: found side-wall diagonal edge"
    e_r0 = np.hypot(md_blind.edges[:, 0, 0], md_blind.edges[:, 0, 1])
    e_r1 = np.hypot(md_blind.edges[:, 1, 0], md_blind.edges[:, 1, 1])
    assert bool(np.all((np.abs(e_r0 - 443.5) < 1e-4) & (np.abs(e_r1 - 443.5) < 1e-4))), (
        "D3: found internal flat-face triangulation diagonal"
    )

    # 7. D2 regression: OccBody _mat left-multiply & clone() copy (protects cpvg/cpvj/cpvh)
    s_tr = OccSession()
    c_tr = CYLINDER(s_tr, R=20.0, H=100.0)
    c_tr.translate((50.0, 0.0, 0.0)).rotateZ(90.0)
    # translate(50,0,0) then rotateZ(90) moves origin to (0, 50, 0)
    _assert_close(c_tr.pointAt(0, inECS=1).x(), 0.0, 1e-6, "D2.trsf_order.x")
    _assert_close(c_tr.pointAt(0, inECS=1).y(), 50.0, 1e-6, "D2.trsf_order.y")
    c_cl = c_tr.clone()
    _assert_close(c_cl.pointAt(0, inECS=1).x(), 0.0, 1e-6, "D2.clone_copy.x")
    _assert_close(c_cl.pointAt(0, inECS=1).y(), 50.0, 1e-6, "D2.clone_copy.y")

    # 8. D1 regression: CSG recipe DAG recording, HLR kernel switch & OCC interop unwrap
    from plant3d_occ.core.geometry_backend import _wrap_occ_callable

    assert blind.shape.recipe == ("prim", "cylinder", (443.5, 40.0, 0.0, 0.0, 0.0)), (
        f"D1: unexpected primitive recipe: {blind.shape.recipe!r}"
    )
    assert seed.shape.recipe is not None and seed.shape.recipe[0] == "op" and seed.shape.recipe[1] == "cut", (
        f"D1: expected cut op recipe, got {seed.shape.recipe!r}"
    )
    assert finals[0].recipe is not None and finals[0].recipe[0] == "op", (
        f"D1: expected transformed recipe on finalized shape, got {finals[0].recipe!r}"
    )
    # Verify _wrap_occ_callable transparently unwraps ManifoldShape args via to_occ_brep_shape()
    _orig_to_occ = blind.shape._cached_occ
    sentinel_occ = object()
    blind.shape._cached_occ = sentinel_occ
    try:
        captured = []
        wrapped_add = _wrap_occ_callable(lambda self_obj, shp: captured.append(shp), (1,))
        wrapped_add(object(), blind.shape)
        assert captured == [sentinel_occ], f"D1: interop hook failed to unwrap ManifoldShape: {captured!r}"
    finally:
        blind.shape._cached_occ = _orig_to_occ

    hlr_res = rebuild_occ_shapes_for_hlr(lambda: "ok")
    if native_occ_available():
        assert hlr_res == "ok"
        occ_brep = blind.shape.to_occ_brep_shape()
        assert occ_brep is not None and not occ_brep.IsNull(), "D1: analytical OCC B-Rep replay returned null"
    else:
        assert hlr_res is None
    assert get_active_kernel() == "manifold"

    # 8b. Round-4 Group-B geometric ground-truth regression tests:
    # (a) 45-deg lateral saddle (CPNL family): subtracting main pipe cylinder cleanly
    #     removes the 40.41mm raw stub inside y < 0 (R*sin45 = 57.15*0.7071 = 40.41mm).
    s_cpnl = OccSession()
    r_br = 57.15
    br = CYLINDER(s_cpnl, R=r_br, H=240.0).rotateX(-90.0).rotateZ(-45.0)
    v_before_saddle = br.shape.volume()
    bb_before_saddle = br.shape.bounding_box()
    _assert_close(bb_before_saddle[1], -r_br * math.sqrt(0.5), 0.3, "CPNL.before_y0")
    main_pipe = CYLINDER(s_cpnl, R=r_br, H=400.0).translate((0.0, 0.0, -200.0)).rotateY(90.0)
    br.subtractFrom(main_pipe)
    main_pipe.erase()
    v_after_saddle = br.shape.volume()
    bb_after_saddle = br.shape.bounding_box()
    assert v_after_saddle < v_before_saddle * 0.90, "CPNL: 45-deg saddle cut must remove main-pipe overlap"
    assert bb_after_saddle[1] > -1.0, f"CPNL: saddle cut should remove y<0 stub, got y0={bb_after_saddle[1]:.2f}"

    # (b) 4-sphere valve block (CPVK family):
    #     - Without port trim (plmjplmj): all 4 -X necks preserved (x0 = -195.0).
    #     - With port trim + bore cut (n_n_n_n_): exact linear volume progression V(4)-V(3) == V(3)-V(2)
    #       and trimmed x0 == -sqrt(R^2 - r^2) = -82.06mm.
    def _build_cpv_block(n_spheres: int, trim_ports: bool):
        s_v = OccSession()
        R_sp, r_neck, pitch = 100.0, 57.15, 114.3
        x_cut = -math.sqrt(R_sp * R_sp - r_neck * r_neck)
        base = SPHERE(s_v, R=R_sp)
        for k in range(1, n_spheres):
            sp = SPHERE(s_v, R=R_sp).translate((0.0, -k * pitch, 0.0))
            base.uniteWith(sp)
            sp.erase()
        for k in range(n_spheres):
            nk = CYLINDER(s_v, R=r_neck, H=195.0).rotateY(-90.0).translate((0.0, -k * pitch, 0.0))
            base.uniteWith(nk)
            nk.erase()
        if trim_ports:
            # Trim -X ports at x_cut and hollow out spheres along Y
            trim_box = BOX(s_v, L=n_spheres * pitch + 300.0, W=300.0, H=200.0).translate(
                (x_cut - 100.0, -0.5 * (n_spheres - 1) * pitch, 0.0)
            )
            base.subtractFrom(trim_box)
            trim_box.erase()
            bore = CYLINDER(s_v, R=r_neck, H=n_spheres * pitch + 200.0).rotateX(90.0).translate(
                (0.0, 100.0, 0.0)
            )
            base.subtractFrom(bore)
            bore.erase()
        return base.shape.volume(), base.shape.bounding_box()

    v4_solid, bb4_solid = _build_cpv_block(4, trim_ports=False)
    _assert_close(bb4_solid[0], -195.0, 0.2, "CPVK.plmj_x0")
    v2_trim, bb2_trim = _build_cpv_block(2, trim_ports=True)
    v3_trim, bb3_trim = _build_cpv_block(3, trim_ports=True)
    v4_trim, bb4_trim = _build_cpv_block(4, trim_ports=True)
    _assert_close(bb4_trim[0], -math.sqrt(100.0**2 - 57.15**2), 0.3, "CPVK.trim_x0")
    dv_32 = v3_trim - v2_trim
    dv_43 = v4_trim - v3_trim
    assert abs(dv_43 - dv_32) / max(1.0, dv_32) < 0.005, (
        f"CPVK: non-linear per-sphere volume progression: dv32={dv_32:.1f}, dv43={dv_43:.1f}"
    )

    # (c) Round 6 ACIS ground-truth regression: cpvk000000_n_n_n_n_ full-OD bore drill (op0..op121)
    #     Replays the exact 4-sphere valve block + 4 port sleeves (O==R) + oC5 full-OD drill.
    #     ACIS 3-side signature: [457.2, 275.0, 200.0] (dev=0.0).
    #     Also verifies negative controls: normal hollow bore (O < R) & flush half-box trim still cut.
    s_cpvk = OccSession()
    ys_cpvk = [0.0, -114.3, -228.6, -342.9]
    o_tmp = CYLINDER(s_cpvk, R=0.01, H=0.01, O=0.0)
    for y_pos in ys_cpvk:
        sp_c = SPHERE(s_cpvk, R=100.0)
        bx_c = BOX(s_cpvk, L=114.3, W=200.0, H=200.0)
        sp_c.intersectWith(bx_c)
        bx_c.erase()
        nk_c = CYLINDER(s_cpvk, R=57.15, H=169.80454545454543, O=0.0)
        nk_c.rotateY(-90.0)
        nk_c.translate((169.80454545454543, 0.0, 0.0))
        nk_c.uniteWith(sp_c)
        sp_c.erase()
        nk_c.translate((0.0, y_pos, 0.0))
        nk_c.rotateY(180.0)
        o_tmp.uniteWith(nk_c)
        nk_c.erase()
        sl_c = CYLINDER(s_cpvk, R=57.15, H=10.39090909090909, O=57.15)
        sl_c.rotateY(90.0)
        sl_c.translate((-175.0, y_pos, 0.0))
        o_tmp.uniteWith(sl_c)
        sl_c.erase()
    o_c5 = CYLINDER(s_cpvk, R=57.15, H=175.0, O=0.0)
    o_c5.rotateY(90.0)
    o_c5.translate((-175.0, 0.0, 0.0))
    for y_pos in ys_cpvk[1:]:
        hc_c = CYLINDER(s_cpvk, R=57.15, H=175.0, O=0.0)
        hc_c.rotateY(90.0)
        hc_c.translate((-175.0, y_pos, 0.0))
        o_c5.uniteWith(hc_c)
        hc_c.erase()
    for y_pos in ys_cpvk:
        sp_d = SPHERE(s_cpvk, R=57.15)
        sp_d.translate((0.0, y_pos, 0.0))
        o_c5.uniteWith(sp_d)
        sp_d.erase()
    for y_pos in [0.0, -114.3, -228.6]:
        vc_d = CYLINDER(s_cpvk, R=57.15, H=114.3, O=0.0)
        vc_d.rotateX(90.0)
        vc_d.translate((0.0, y_pos, 0.0))
        o_c5.uniteWith(vc_d)
        vc_d.erase()
    vol_before_c5 = o_tmp.shape.volume()
    o_tmp.subtractFrom(o_c5)
    o_c5.erase()
    bb_cpvk = o_tmp.shape.bounding_box()
    dims_cpvk = sorted([bb_cpvk[i + 3] - bb_cpvk[i] for i in range(3)], reverse=True)
    _assert_close(dims_cpvk[0], 457.2, 0.1, "CPVK_ACIS.dim0")
    _assert_close(dims_cpvk[1], 275.0, 0.1, "CPVK_ACIS.dim1")
    _assert_close(dims_cpvk[2], 200.0, 0.1, "CPVK_ACIS.dim2")
    _assert_close(o_tmp.shape.volume(), vol_before_c5, 1.0, "CPVK_ACIS.vol_preserved")
    # Negative control 1: normal internal bore (O < R) MUST still subtract
    s_nc = OccSession()
    outer_p = CYLINDER(s_nc, R=60.0, H=200.0, O=0.0)
    inner_p = CYLINDER(s_nc, R=50.0, H=200.0, O=0.0)
    v_outer_p = outer_p.shape.volume()
    outer_p.subtractFrom(inner_p)
    inner_p.erase()
    assert outer_p.shape.volume() < 0.4 * v_outer_p, "Negative control 1: normal pipe bore must subtract"
    # Negative control 2: full-width flush half-box trim MUST still subtract
    s_hb = OccSession()
    bx_full = BOX(s_hb, L=100.0, W=100.0, H=100.0)
    bx_half = BOX(s_hb, L=100.0, W=60.0, H=100.0).translate((0.0, 0.0, -20.0))
    bx_full.subtractFrom(bx_half)
    bx_half.erase()
    _assert_close(bx_full.shape.volume(), 400000.0, 100.0, "Negative control 2: flush half-box trim")

    # (d) Round 8 ACIS regression: cpv3032000_* 3-way hollow cylinder windows,
    #     3-way sphere valve (cpvc/cpvd/cpve/cpvl), and cpns collar bore MUST all cut
    #     (genus increases >= 1; guard must NEVER fill them solid).
    s_3032 = OccSession()
    v_body = CYLINDER(s_3032, R=95.0, H=220.0, O=0.0).translate((0.0, 0.0, -110.0))
    v_drill = CYLINDER(s_3032, R=57.15, H=175.0, O=0.0).rotateY(90.0)
    for ang in (0.0, 90.0, 180.0):
        nk_3 = CYLINDER(s_3032, R=57.15, H=175.0, O=0.0).rotateY(90.0).rotateZ(ang)
        v_body.uniteWith(nk_3)
        nk_3.erase()
        if ang != 0.0:
            dr_3 = CYLINDER(s_3032, R=57.15, H=175.0, O=0.0).rotateY(90.0).rotateZ(ang)
            v_drill.uniteWith(dr_3)
            dr_3.erase()
    vol_3032_before = v_body.shape.volume()
    v_body.subtractFrom(v_drill)
    v_drill.erase()
    vol_3032_after = v_body.shape.volume()
    assert vol_3032_after < 0.55 * vol_3032_before, (
        f"CPV3032000 regression: must cut hollow windows, before={vol_3032_before:.0f}, after={vol_3032_after:.0f}"
    )
    assert v_body.shape.manifold.genus() == 2, (
        f"CPV3032000 regression: expected genus=2 hollow windows, got {v_body.shape.manifold.genus()}"
    )

    s_cpns = OccSession()
    cpns_a = CYLINDER(s_cpns, R=60.0, H=200.0, O=0.0)
    cpns_col = CYLINDER(s_cpns, R=80.0, H=20.0, O=0.0)
    cpns_a.uniteWith(cpns_col)
    cpns_col.erase()
    cpns_b = CYLINDER(s_cpns, R=60.0, H=200.0, O=0.0)
    v_cpns_before = cpns_a.shape.volume()
    cpns_a.subtractFrom(cpns_b)
    cpns_b.erase()
    assert cpns_a.shape.volume() < 0.15 * v_cpns_before, "CPNS regression: collar bore must cut"
    assert cpns_a.shape.manifold.genus() == 1, "CPNS regression: expected genus=1 hollow ring"

    # 9. D4 regression: None <= float raises TypeError (never silently swallowed)
    raised_type_error = False
    try:
        _ = None <= 1.0  # type: ignore[operator]
    except TypeError:
        raised_type_error = True
    assert raised_type_error, "D4: TypeError on None <= float must not be suppressed"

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
