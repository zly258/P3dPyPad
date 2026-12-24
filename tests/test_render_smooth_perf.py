# -*- coding: utf-8 -*-
"""Regression tests for smooth fast-mode shading, cached silhouettes, bg prep, and async viewer."""

from __future__ import annotations

import numpy as np
import pytest

from plant3d_manifold.core import backend
from plant3d_manifold.core.geometry_backend import ManifoldShape


def _reference_extract_silhouette_edges(
    verts: np.ndarray, tris: np.ndarray, view_vec: np.ndarray
) -> np.ndarray:
    """Original uncached silhouette implementation for exact edge-set regression checks."""
    if len(tris) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)
    tv = verts[tris]
    normals = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
    n_len = np.linalg.norm(normals, axis=1, keepdims=True)
    valid = n_len[:, 0] > 1e-10
    normals[valid] /= n_len[valid]
    ndv = normals @ view_vec

    q = np.rint(verts * 100.0).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    qt = inv[tris]

    e0 = np.sort(qt[:, [0, 1]], axis=1)
    e1 = np.sort(qt[:, [1, 2]], axis=1)
    e2 = np.sort(qt[:, [2, 0]], axis=1)
    all_edges_q = np.vstack([e0, e1, e2])
    orig_v0 = np.concatenate([tris[:, 0], tris[:, 1], tris[:, 2]])
    orig_v1 = np.concatenate([tris[:, 1], tris[:, 2], tris[:, 0]])
    tri_idx = np.tile(np.arange(len(tris)), 3)

    keys = all_edges_q[:, 0] * 1000000 + all_edges_q[:, 1]
    order = np.argsort(keys)
    keys_s = keys[order]
    tri_s = tri_idx[order]
    v0_s = orig_v0[order]
    v1_s = orig_v1[order]

    same = keys_s[:-1] == keys_s[1:]
    idx_same = np.where(same)[0]
    if len(idx_same) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)

    t_a = tri_s[idx_same]
    t_b = tri_s[idx_same + 1]
    dot_n = np.sum(normals[t_a] * normals[t_b], axis=1)
    sil = (dot_n > 0.65) & (dot_n < 0.9995) & (ndv[t_a] * ndv[t_b] <= 0.0)
    chosen = idx_same[sil]
    if len(chosen) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)
    return np.stack([verts[v0_s[chosen]], verts[v1_s[chosen]]], axis=1)


def _make_shapes():
    import manifold3d as m3d

    cyl = ManifoldShape(m3d.Manifold.cylinder(120.0, 35.0, 35.0, 48))
    sph = ManifoldShape(m3d.Manifold.sphere(40.0, 48))
    box = ManifoldShape(m3d.Manifold.cube([60.0, 40.0, 30.0], center=True))
    return cyl, sph, box


def test_fast_mode_uses_smooth_normals_and_phong():
    """Cold fast-mode renders must use smooth corner normals (never flat facets)."""
    cyl, sph, _ = _make_shapes()
    for shape in (cyl, sph):
        v_fast = backend.Viewer3d()
        v_fast.SetSize(240, 180)
        v_fast.SetFastMode(True)
        v_fast.DisplayShape(shape)
        img_fast_cold = np.asarray(v_fast._render_image((245, 247, 250), (235, 238, 242)))
        mesh = v_fast._shapes[0][0]
        assert mesh._smooth_shading_cache is not None

        # Pre-warmed fast render at the same resolution must match pixel-for-pixel.
        v_fast2 = backend.Viewer3d()
        v_fast2.SetSize(240, 180)
        v_fast2.SetFastMode(True)
        v_fast2.DisplayShape(shape)
        img_fast_warm = np.asarray(v_fast2._render_image((245, 247, 250), (235, 238, 242)))
        np.testing.assert_array_equal(img_fast_cold, img_fast_warm)

        # Full render (ss=2) downsampled to 240x180 with edges off should agree closely
        # with fast smooth Phong (no flat-facet stepping).
        v_full = backend.Viewer3d()
        v_full.SetSize(240, 180)
        v_full.SetFastMode(False)
        v_full.Context.DefaultDrawer().SetFaceBoundaryDraw(False)
        v_full.DisplayShape(shape)
        img_full = np.asarray(v_full._render_image((245, 247, 250), (235, 238, 242)))
        diff = np.abs(img_fast_cold.astype(np.int16) - img_full.astype(np.int16))
        assert float(diff.mean()) < 2.0


def test_box_creases_stay_sharp_under_smooth_cache():
    """Sharp box corners must remain face-aligned (<=0.80 coherence gate preserved)."""
    _, _, box = _make_shapes()
    mesh = backend.prepare_shape_for_display(box)
    normals, _, _ = backend._get_static_face_cache(mesh)
    blend_n, _ = backend._get_smooth_shading_cache(mesh)
    expected = np.repeat(normals[:, None, :], 3, axis=1)
    np.testing.assert_allclose(blend_n, expected, atol=1e-12)


def test_silhouette_topology_cache_matches_reference():
    """Cached silhouette topology must match legacy _extract_silhouette_edges edge-for-edge."""
    views = [
        np.array([1.0, -1.15, 0.82], dtype=np.float64),
        np.array([1.0, 0.0, 0.0], dtype=np.float64),
        np.array([0.0, -1.0, 0.0], dtype=np.float64),
        np.array([0.0, 0.0, 1.0], dtype=np.float64),
        np.array([-0.37, 0.81, 0.45], dtype=np.float64),
    ]
    views = [v / np.linalg.norm(v) for v in views]

    for shape in _make_shapes():
        mesh = backend._mesh_from_shape(shape)
        topo = backend._build_silhouette_topology(mesh.verts, mesh.tris)
        for v in views:
            ref = _reference_extract_silhouette_edges(mesh.verts, mesh.tris, v)
            got = backend._extract_silhouette_from_topology(topo, v)
            np.testing.assert_array_equal(got, ref)
            via_pub = backend._extract_silhouette_edges(mesh.verts, mesh.tris, v)
            np.testing.assert_array_equal(via_pub, ref)


def test_prepare_shape_for_display_avoids_gui_recompute(monkeypatch):
    """After prepare_shape_for_display, DisplayShape + first/orbit renders recompute nothing."""
    cyl, _, _ = _make_shapes()
    mesh = backend.prepare_shape_for_display(cyl)
    assert mesh is not None and not mesh.IsNull()
    assert mesh._static_face_cache is not None
    assert mesh._smooth_shading_cache is not None
    assert mesh._silhouette_topology is not None

    calls = {"smooth": 0, "topo": 0}
    orig_smooth = backend._smooth_corner_normals
    orig_topo = backend._build_silhouette_topology

    def _spy_smooth(*args, **kwargs):
        calls["smooth"] += 1
        return orig_smooth(*args, **kwargs)

    def _spy_topo(*args, **kwargs):
        calls["topo"] += 1
        return orig_topo(*args, **kwargs)

    monkeypatch.setattr(backend, "_smooth_corner_normals", _spy_smooth)
    monkeypatch.setattr(backend, "_build_silhouette_topology", _spy_topo)

    viewer = backend.Viewer3d()
    viewer.SetSize(320, 240)
    viewer.Context.DefaultDrawer().SetFaceBoundaryDraw(True)
    viewer.DisplayShape(cyl)
    viewer.SetFastMode(False)
    viewer._render_image((245, 247, 250), (235, 238, 242))
    viewer.Orbit(25, 10)
    viewer.SetFastMode(True)
    viewer._render_image((245, 247, 250), (235, 238, 242))
    viewer.Orbit(25, -15)
    viewer.SetFastMode(False)
    viewer._render_image((245, 247, 250), (235, 238, 242))

    assert calls["smooth"] == 0
    assert calls["topo"] == 0


def test_numba_numpy_pixel_parity_smooth_fast_and_full():
    """numba and NumPy fallback must produce identical pixels for both fast and full."""
    if not backend.wait_for_rasterizer(timeout=60.0):
        pytest.skip("numba unavailable")

    cyl, _, _ = _make_shapes()
    original_state = backend._RASTER_NUMBA_STATE
    try:
        for fast in (True, False):
            imgs = []
            for state in (False, True):
                backend._RASTER_NUMBA_STATE = state
                v = backend.Viewer3d()
                v.SetSize(220, 160)
                v.SetFastMode(fast)
                v.Context.DefaultDrawer().SetFaceBoundaryDraw(False)
                v.DisplayShape(cyl)
                imgs.append(np.asarray(v._render_image((245, 247, 250), (235, 238, 242))))
            np.testing.assert_array_equal(imgs[0], imgs[1])
    finally:
        backend._RASTER_NUMBA_STATE = original_state


def test_fallback_viewer_async_render_and_clean_shutdown():
    """FallbackQtViewer3d renders off-thread with latest-wins coalescing and shuts down cleanly."""
    from PySide6 import QtWidgets
    from plant3d_manifold.gui.fallback_viewer import FallbackQtViewer3d

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    cyl, _, _ = _make_shapes()
    backend.prepare_shape_for_display(cyl)

    widget = FallbackQtViewer3d()
    widget.resize(320, 240)
    widget.InitDriver()
    widget._viewer.DisplayShape(cyl)

    # Trigger burst of orbit updates (latest-wins).
    for _ in range(5):
        widget._viewer.Orbit(12, 4)
        widget.request_render(fast=True)
    widget._render_now()
    assert widget.wait_for_render(timeout_ms=5000)
    assert widget._pixmap is not None and not widget._pixmap.isNull()

    # Full quality render also finishes asynchronously without blocking GUI.
    widget.request_render(fast=False)
    widget._render_now()
    assert widget.wait_for_render(timeout_ms=5000)
    assert widget._pixmap is not None and not widget._pixmap.isNull()

    widget.shutdown(timeout=2.0)
    assert widget._worker_thread is None
    widget.deleteLater()
    app.processEvents()
