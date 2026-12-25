"""Manifold-3D CAD kernel + software renderer (single, OCC-free backend).

Modelling is executed by lightweight `manifold3d` (guaranteed 2-manifold
solids) only — the former OpenCASCADE (pythonocc-core) dependency has been
completely removed. When manifold3d is missing the import fails loudly.

The rendering side is a high-resolution supersampled Z-buffer software
renderer (numba accelerated, with a NumPy reference path) used by the desktop
viewport, plus a thin adapter that turns Manifold meshes into triangles and
feature edges (incl. mesh hidden-line for the 640 engineering drawing).
"""

from __future__ import annotations

import math
import os
import sys
import threading
import time
import types
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

import numpy as np
from PIL import Image

def _resolve_numba_cache() -> bool:
    """Enable numba's on-disk cache when a writable cache directory exists.

    Frozen builds ship the real backend.py under ``_internal`` and may live in a
    read-only install dir (Program Files), so point NUMBA_CACHE_DIR at
    %LOCALAPPDATA%. Without the cache every launch would recompile the kernels
    for 5-10 seconds, during which interactive frames fall back to slow NumPy.
    """
    if not getattr(sys, "frozen", False):
        if os.environ.get("NUMBA_CACHE_DIR"):
            return True
        try:
            return bool(os.access(os.path.dirname(os.path.abspath(__file__)), os.W_OK))
        except Exception:
            return False
    try:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        cache_dir = os.path.join(base, "P3dPyPad", "numba_cache")
        os.makedirs(cache_dir, exist_ok=True)
        probe = os.path.join(cache_dir, ".write_test")
        with open(probe, "w") as fp:
            fp.write("ok")
        try:
            os.remove(probe)
        except OSError:
            pass
        os.environ.setdefault("NUMBA_CACHE_DIR", cache_dir)
        return True
    except Exception:
        return False


_NUMBA_CACHE = _resolve_numba_cache()

_LIGHT1 = np.array([0.35, -0.45, 0.82], dtype=np.float64)
_LIGHT1 /= np.linalg.norm(_LIGHT1)
_LIGHT2 = np.array([-0.55, 0.30, 0.25], dtype=np.float64)
_LIGHT2 /= np.linalg.norm(_LIGHT2)


def _smooth_corner_normals(verts, tris, normals):
    """Weight incident faces by corner angle so splitting a quad cannot bias lighting."""
    points = verts[tris]
    edges = np.roll(points, -1, axis=1) - points
    other = -np.roll(edges, 1, axis=1)
    angles = np.arctan2(np.linalg.norm(np.cross(edges, other), axis=2),
                        np.sum(edges * other, axis=2))
    angles[~np.any(normals, axis=1)] = 0.0
    weighted = normals[:, None, :] * angles[:, :, None]
    del points, edges, other
    # 1) Average normals by topological vertex index (where caps and walls are already separated)
    idx_norm_sum = np.zeros((len(verts), 3), dtype=np.float64)
    idx_count = np.zeros(len(verts), dtype=np.float64)
    for k_c in range(3):
        np.add.at(idx_norm_sum, tris[:, k_c], weighted[:, k_c])
        np.add.at(idx_count, tris[:, k_c], angles[:, k_c])
    idx_len = np.linalg.norm(idx_norm_sum, axis=1, keepdims=True)
    idx_coh = (idx_len[:, 0] / np.maximum(idx_count, 1e-12)) > 0.88
    idx_ok = idx_len[:, 0] > 1e-10
    idx_norm_sum[idx_ok] /= idx_len[idx_ok]

    # 2) 按量化坐标合并相邻顶点（放宽至 1e4 以便焊接旋转布尔缝处微小浮漂顶点，且仅保留一致性 > 0.90 的平滑内点）
    q_pos = np.rint(verts * 1e4).astype(np.int64)
    _, q_inv = np.unique(q_pos, axis=0, return_inverse=True)
    n_uniq = int(np.max(q_inv)) + 1 if len(q_inv) > 0 else 0
    v_norm_sum = np.zeros((n_uniq, 3), dtype=np.float64)
    v_count = np.zeros(n_uniq, dtype=np.float64)
    for k_c in range(3):
        np.add.at(v_norm_sum, q_inv[tris[:, k_c]], weighted[:, k_c])
        np.add.at(v_count, q_inv[tris[:, k_c]], angles[:, k_c])
    vn_len = np.linalg.norm(v_norm_sum, axis=1, keepdims=True)
    vn_coh = (vn_len[:, 0] / np.maximum(v_count, 1e-12)) > 0.90
    vn_ok = vn_len[:, 0] > 1e-10
    v_norm_sum[vn_ok] /= vn_len[vn_ok]

    # 折痕阈值对齐特征边提取角 30°（cos(30°)≈0.866），杜绝倒角/薄壁端面跨折痕插值产生暗褶皱
    crease_cos = 0.866
    blend_n = np.empty((len(tris), 3, 3), dtype=np.float64)
    unresolved = np.zeros((len(tris), 3), dtype=np.bool_)
    for k_c in range(3):
        vi = tris[:, k_c]
        qi = q_inv[vi]
        sn_q = v_norm_sum[qi]
        sn_i = idx_norm_sum[vi]
        use_q = vn_coh[qi] & (np.sum(normals * sn_q, axis=1) > crease_cos)
        use_i = idx_coh[vi] & (np.sum(normals * sn_i, axis=1) > crease_cos)
        blend_n[:, k_c, :] = np.where(use_q[:, None], sn_q, np.where(use_i[:, None], sn_i, normals))
        unresolved[:, k_c] = ~(use_q | use_i)

    # 3) 对水密网格（如圆柱端盖与侧壁共享顶点的棱边），仅平均同折痕组（> crease_cos）内的相邻面法线，
    #    使曲面保持平滑的同时锐边零溢色、零暗斑。
    if np.any(unresolved):
        n_tris = len(tris)
        corner_q = q_inv[tris].ravel()
        corner_t = np.repeat(np.arange(n_tris, dtype=np.int32), 3)
        corner_k = np.tile(np.arange(3, dtype=np.int32), n_tris)
        c_order = np.argsort(corner_q, kind="mergesort")
        sq = corner_q[c_order]
        st = corner_t[c_order]
        sk = corner_k[c_order]
        uniq_q, idx_start, counts = np.unique(sq, return_index=True, return_counts=True)
        unres_q = set(q_inv[tris[unresolved]].tolist())
        for q_id, s0, cnt in zip(uniq_q.tolist(), idx_start.tolist(), counts.tolist()):
            if cnt <= 1 or q_id not in unres_q:
                continue
            ts = st[s0 : s0 + cnt]
            ks = sk[s0 : s0 + cnt]
            sub_n = normals[ts]
            mask = (sub_n @ sub_n.T) > crease_cos
            avg = mask.astype(np.float64) @ weighted[ts, ks]
            alen = np.linalg.norm(avg, axis=1, keepdims=True)
            ok = alen[:, 0] > 1e-10
            avg[ok] /= alen[ok]
            for j in range(cnt):
                if unresolved[ts[j], ks[j]] and ok[j]:
                    blend_n[ts[j], ks[j]] = avg[j]

    blend_n = np.ascontiguousarray(blend_n, dtype=np.float64)
    return blend_n


def _build_numba_kernel():
    """Import numba lazily and JIT-compile the rasterizer (never on the GUI thread)."""
    global _NB_PRANGE, _NB_SPAN_BOUND, _NB_RASTER_TILE

    from numba import njit as _njit, prange as _prange

    # Numba hashes the raw closure cells of a jitted function into its disk
    # cache key (cloudpickle of each cell's contents). A cell holding another
    # dispatcher serializes differently in every process, so every launch turns
    # into a full 5-10s recompile. Routing helpers through module globals keeps
    # the hot kernels closure-free, which keeps their caches stable.
    _NB_PRANGE = _prange

    @_njit(cache=_NUMBA_CACHE, inline="always")
    def _span_bound(ix_min, inv_k, w):
        """x where a linear barycentric w(x) crosses -1e-4 (clamped to sane ints)."""
        t = (-1e-4 - w) * inv_k
        if t > 1e9:
            t = 1e9
        elif t < -1e9:
            t = -1e9
        return ix_min + t

    _NB_SPAN_BOUND = _span_bound

    @_njit(cache=_NUMBA_CACHE)
    def _rasterize_tile(
        px, py, pz, tris, tri_int, face_int, tri_nrm,
        light1, light2, view_v, use_phong, base_rgb,
        zbuf, bg, order, valid, facing, cull_faces,
        hlr_col, hlr_mode, z_eps, x_lo, x_hi, y_lo, y_hi,
    ):
        l1x = light1[0]
        l1y = light1[1]
        l1z = light1[2]
        l2x = light2[0]
        l2y = light2[1]
        l2z = light2[2]
        vx = view_v[0]
        vy = view_v[1]
        vz = view_v[2]
        br0 = base_rgb[0]
        br1 = base_rgb[1]
        br2 = base_rgb[2]

        for oi in range(len(order)):
            idx = order[oi]
            if not valid[idx]:
                continue
            if cull_faces and facing[idx] <= 0.0:
                continue

            t0 = tris[idx, 0]
            t1 = tris[idx, 1]
            t2 = tris[idx, 2]
            u0 = px[t0]
            u1 = px[t1]
            u2 = px[t2]
            v0 = py[t0]
            v1 = py[t1]
            v2 = py[t2]
            z0 = pz[t0]
            z1 = pz[t1]
            z2 = pz[t2]
            i0 = tri_int[idx, 0]
            i1 = tri_int[idx, 1]
            i2 = tri_int[idx, 2]
            n0x = tri_nrm[idx, 0, 0]
            n0y = tri_nrm[idx, 0, 1]
            n0z = tri_nrm[idx, 0, 2]
            n1x = tri_nrm[idx, 1, 0]
            n1y = tri_nrm[idx, 1, 1]
            n1z = tri_nrm[idx, 1, 2]
            n2x = tri_nrm[idx, 2, 0]
            n2y = tri_nrm[idx, 2, 1]
            n2z = tri_nrm[idx, 2, 2]

            ix_min = int(np.floor(min(u0, min(u1, u2))))
            if ix_min < x_lo:
                ix_min = x_lo
            ix_max = int(np.ceil(max(u0, max(u1, u2))))
            if ix_max > x_hi - 1:
                ix_max = x_hi - 1
            iy_min = int(np.floor(min(v0, min(v1, v2))))
            if iy_min < y_lo:
                iy_min = y_lo
            iy_max = int(np.ceil(max(v0, max(v1, v2))))
            if iy_max > y_hi - 1:
                iy_max = y_hi - 1
            if ix_min > ix_max or iy_min > iy_max:
                continue

            denom = (v1 - v2) * (u0 - u2) + (u2 - u1) * (v0 - v2)
            if abs(denom) < 1e-5:
                mx = int(round((u0 + u1 + u2) / 3.0))
                my = int(round((v0 + v1 + v2) / 3.0))
                mz = (z0 + z1 + z2) / 3.0
                if x_lo <= mx < x_hi and y_lo <= my < y_hi and mz >= zbuf[my, mx]:
                    zbuf[my, mx] = mz
                    if hlr_mode:
                        bg[my, mx, 0] = hlr_col[0]
                        bg[my, mx, 1] = hlr_col[1]
                        bg[my, mx, 2] = hlr_col[2]
                    else:
                        for c in range(3):
                            val = face_int[idx] * base_rgb[c]
                            if val < 0.0:
                                val = 0.0
                            if val > 255.0:
                                val = 255.0
                            bg[my, mx, c] = np.uint8(val)
                continue

            # Incremental scanline: one division per row instead of two per pixel.
            inv_denom = 1.0 / denom
            k0 = (v1 - v2) * inv_denom
            k1 = (v2 - v0) * inv_denom
            m0 = (u2 - u1) * inv_denom
            m1 = (u0 - u2) * inv_denom
            k2 = -(k0 + k1)
            # Reciprocals are triangle-constant; rows only need multiplies.
            ik0 = 1.0 / k0 if k0 != 0.0 else 0.0
            ik1 = 1.0 / k1 if k1 != 0.0 else 0.0
            ik2 = 1.0 / k2 if k2 != 0.0 else 0.0
            gx0 = ix_min + 0.5
            for y in range(iy_min, iy_max + 1):
                gy = y + 0.5
                w0 = k0 * (gx0 - u2) + m0 * (gy - v2)
                w1 = k1 * (gx0 - u2) + m1 * (gy - v2)

                # Clip this row to where all three barycentrics can be >= -1e-4.
                # Bounds are backed off one pixel on each side, so the per-pixel
                # test below stays the sole authority on inclusion.
                xf = float(ix_min) - 1.0
                xt = float(ix_max) + 1.0
                if k0 > 0.0:
                    xf = max(xf, _NB_SPAN_BOUND(ix_min, ik0, w0))
                elif k0 < 0.0:
                    xt = min(xt, _NB_SPAN_BOUND(ix_min, ik0, w0))
                elif w0 < -1e-4:
                    continue
                if k1 > 0.0:
                    xf = max(xf, _NB_SPAN_BOUND(ix_min, ik1, w1))
                elif k1 < 0.0:
                    xt = min(xt, _NB_SPAN_BOUND(ix_min, ik1, w1))
                elif w1 < -1e-4:
                    continue
                w2_row = 1.0 - w0 - w1
                if k2 > 0.0:
                    xf = max(xf, _NB_SPAN_BOUND(ix_min, ik2, w2_row))
                elif k2 < 0.0:
                    xt = min(xt, _NB_SPAN_BOUND(ix_min, ik2, w2_row))
                elif w2_row < -1e-4:
                    continue

                x_from = int(np.ceil(xf))
                x_to = int(np.floor(xt))
                if x_from < ix_min:
                    x_from = ix_min
                if x_to > ix_max:
                    x_to = ix_max
                if x_from > x_to:
                    continue
                if x_from > ix_min:
                    shift = x_from - ix_min
                    w0 += shift * k0
                    w1 += shift * k1

                for x in range(x_from, x_to + 1):
                    w2 = 1.0 - w0 - w1
                    b0 = w0
                    b1 = w1
                    w0 += k0
                    w1 += k1
                    if b0 < -1e-4 or b1 < -1e-4 or w2 < -1e-4:
                        continue
                    gz = b0 * z0 + b1 * z1 + w2 * z2
                    # 严格深度测试（仅当新片元更靠前时更新深度与颜色），杜绝薄壁背面与共面内衬穿透引发破面褶皱
                    if gz > zbuf[y, x] + z_eps:
                        zbuf[y, x] = gz
                        if hlr_mode:
                            bg[y, x, 0] = hlr_col[0]
                            bg[y, x, 1] = hlr_col[1]
                            bg[y, x, 2] = hlr_col[2]
                        else:
                            if use_phong:
                                nx = b0 * n0x + b1 * n1x + w2 * n2x
                                ny = b0 * n0y + b1 * n1y + w2 * n2y
                                nz = b0 * n0z + b1 * n1z + w2 * n2z
                                n_len = math.sqrt(nx * nx + ny * ny + nz * nz)
                                if n_len > 1e-12:
                                    inv_nl = 1.0 / n_len
                                    nx *= inv_nl
                                    ny *= inv_nl
                                    nz *= inv_nl
                                    ndl1 = abs(nx * l1x + ny * l1y + nz * l1z)
                                    ndl2 = abs(nx * l2x + ny * l2y + nz * l2z)
                                    ndv = abs(nx * vx + ny * vy + nz * vz)
                                    g_int = 0.36 + 0.46 * ndl1 + 0.14 * ndl2 + 0.08 * ndv
                                    if g_int < 0.22:
                                        g_int = 0.22
                                    elif g_int > 1.06:
                                        g_int = 1.06
                                else:
                                    g_int = face_int[idx]
                            else:
                                g_int = b0 * i0 + b1 * i1 + w2 * i2
                            val = g_int * br0
                            if val < 0.0:
                                val = 0.0
                            elif val > 255.0:
                                val = 255.0
                            bg[y, x, 0] = np.uint8(val)
                            val = g_int * br1
                            if val < 0.0:
                                val = 0.0
                            elif val > 255.0:
                                val = 255.0
                            bg[y, x, 1] = np.uint8(val)
                            val = g_int * br2
                            if val < 0.0:
                                val = 0.0
                            elif val > 255.0:
                                val = 255.0
                            bg[y, x, 2] = np.uint8(val)

    _NB_RASTER_TILE = _rasterize_tile

    @_njit(cache=_NUMBA_CACHE)
    def _rasterize_serial(
        px, py, pz, tris, tri_int, face_int, tri_nrm,
        light1, light2, view_v, use_phong, base_rgb,
        W, H, zbuf, bg, order, valid, facing, cull_faces,
        hlr_col, hlr_mode, z_eps, tile_w, tile_h, tile_cols, n_tiles,
    ):
        _NB_RASTER_TILE(
            px, py, pz, tris, tri_int, face_int, tri_nrm,
            light1, light2, view_v, use_phong, base_rgb,
            zbuf, bg, order, valid, facing, cull_faces,
            hlr_col, hlr_mode, z_eps, 0, W, 0, H,
        )

    @_njit(cache=_NUMBA_CACHE, parallel=True)
    def _rasterize_parallel(
        px, py, pz, tris, tri_int, face_int, tri_nrm,
        light1, light2, view_v, use_phong, base_rgb,
        W, H, zbuf, bg, order, valid, facing, cull_faces,
        hlr_col, hlr_mode, z_eps, tile_w, tile_h, tile_cols, n_tiles,
    ):
        # Disjoint screen tiles -> bit-identical per-pixel results to the serial
        # scanline, because each pixel still sees triangles in back-to-front order.
        for tile in _NB_PRANGE(n_tiles):
            ty = tile // tile_cols
            tx = tile - ty * tile_cols
            x_lo = tx * tile_w
            x_hi = min(x_lo + tile_w, W)
            y_lo = ty * tile_h
            y_hi = min(y_lo + tile_h, H)
            if x_lo >= x_hi or y_lo >= y_hi:
                continue
            _NB_RASTER_TILE(
                px, py, pz, tris, tri_int, face_int, tri_nrm,
                light1, light2, view_v, use_phong, base_rgb,
                zbuf, bg, order, valid, facing, cull_faces,
                hlr_col, hlr_mode, z_eps, x_lo, x_hi, y_lo, y_hi,
            )

    def _rasterize_triangles_numba(
        px, py, pz, tris, tri_int, face_int, tri_nrm,
        light1, light2, view_v, use_phong, base_rgb,
        W, H, zbuf, bg, order, valid, facing, cull_faces,
        hlr_col, hlr_mode, z_eps, tile_w=0, tile_h=0, tile_cols=1, n_tiles=1,
    ):
        if n_tiles > 1:
            _rasterize_parallel(
                px, py, pz, tris, tri_int, face_int, tri_nrm,
                light1, light2, view_v, use_phong, base_rgb,
                W, H, zbuf, bg, order, valid, facing, cull_faces,
                hlr_col, hlr_mode, z_eps, tile_w, tile_h, tile_cols, n_tiles,
            )
        else:
            _rasterize_serial(
                px, py, pz, tris, tri_int, face_int, tri_nrm,
                light1, light2, view_v, use_phong, base_rgb,
                W, H, zbuf, bg, order, valid, facing, cull_faces,
                hlr_col, hlr_mode, z_eps, 0, 0, 1, 1,
            )

    @_njit(cache=_NUMBA_CACHE)
    def _draw_edges_numba(
        e0, e1, r, u, vv, cx, cy, scale, W, H, pan_x, pan_y,
        zbuf, bg, edge_rgb, z_bias, check_depth, thicken,
    ):
        """Rasterizes projected feature edges in one pass.

        Sampling, rounding and the 4-neighbour depth test mirror the NumPy
        implementation exactly (same order, same expressions), so pixels match.
        """
        max_x = W - 1
        max_y = H - 1
        for i in range(len(e0)):
            p0x = e0[i, 0]
            p0y = e0[i, 1]
            p0z = e0[i, 2]
            p1x = e1[i, 0]
            p1y = e1[i, 1]
            p1z = e1[i, 2]
            u0 = (p0x * r[0] + p0y * r[1] + p0z * r[2] - cx) * scale + W * 0.5 + pan_x
            v0 = H * 0.5 - (p0x * u[0] + p0y * u[1] + p0z * u[2] - cy) * scale + pan_y
            z0 = p0x * vv[0] + p0y * vv[1] + p0z * vv[2]
            u1 = (p1x * r[0] + p1y * r[1] + p1z * r[2] - cx) * scale + W * 0.5 + pan_x
            v1 = H * 0.5 - (p1x * u[0] + p1y * u[1] + p1z * u[2] - cy) * scale + pan_y
            z1 = p1x * vv[0] + p1y * vv[1] + p1z * vv[2]

            count = int(math.ceil(math.hypot(u1 - u0, v1 - v0))) + 1
            if count < 2:
                count = 2
            elif count > 2000:
                count = 2000
            denom = count - 1
            if denom < 1:
                denom = 1
            du = u1 - u0
            dv = v1 - v0
            dz = z1 - z0
            for k in range(count):
                t = k / denom
                ux = int(np.rint(u0 + t * du))
                vy = int(np.rint(v0 + t * dv))
                zz = z0 + t * dz
                if ux < 0 or ux > max_x or vy < 0 or vy > max_y:
                    continue
                if check_depth:
                    xm = ux - 1
                    if xm < 0:
                        xm = 0
                    xp = ux + 1
                    if xp > max_x:
                        xp = max_x
                    ym = vy - 1
                    if ym < 0:
                        ym = 0
                    yp = vy + 1
                    if yp > max_y:
                        yp = max_y
                    zc = zbuf[vy, ux]
                    zn = zc
                    # 仅对深度相近的邻域像素放宽遮挡（抑制薄壁背面棱边借背景/下层底板穿透到正面）
                    neigh_gap = max(1.0, z_bias * 12.0)
                    t2 = zbuf[vy, xm]
                    if t2 < zn and (zc - t2) <= neigh_gap:
                        zn = t2
                    t2 = zbuf[vy, xp]
                    if t2 < zn and (zc - t2) <= neigh_gap:
                        zn = t2
                    t2 = zbuf[ym, ux]
                    if t2 < zn and (zc - t2) <= neigh_gap:
                        zn = t2
                    t2 = zbuf[yp, ux]
                    if t2 < zn and (zc - t2) <= neigh_gap:
                        zn = t2
                    if zz < zn - z_bias:
                        continue
                bg[vy, ux, 0] = edge_rgb[0]
                bg[vy, ux, 1] = edge_rgb[1]
                bg[vy, ux, 2] = edge_rgb[2]
                if thicken:
                    # 2x 超采样下铺满 2x2 像素：降采样后正好是完整覆盖的 1px 实线。
                    # 只补 (x+1, y)/(x, y+1) 会让线条覆盖率不足 75%，降采样后被白底
                    # 稀释成与面色接近的浅灰，看起来像没有边线。
                    x1 = ux + 1
                    if x1 > max_x:
                        x1 = max_x
                    y1 = vy + 1
                    if y1 > max_y:
                        y1 = max_y
                    bg[y1, x1, 0] = edge_rgb[0]
                    bg[y1, x1, 1] = edge_rgb[1]
                    bg[y1, x1, 2] = edge_rgb[2]
                    bg[vy, x1, 0] = edge_rgb[0]
                    bg[vy, x1, 1] = edge_rgb[1]
                    bg[vy, x1, 2] = edge_rgb[2]
                    bg[y1, ux, 0] = edge_rgb[0]
                    bg[y1, ux, 1] = edge_rgb[1]
                    bg[y1, ux, 2] = edge_rgb[2]

    @_njit(cache=_NUMBA_CACHE, parallel=True, nogil=True)
    def _downsample2_bilinear_numba(src, dst):
        """2x BILINEAR downsample, bit-identical to PIL's resize at ratio 2.

        PIL scales the triangle filter by 1/2 because the ratio is 2, giving
        4 taps [1,3,3,1]/8 for interior pixels and 3 taps [3,3,1]/7 at the
        borders. Coefficients use PIL's 22-bit fixed point, and the horizontal
        pass is quantized to uint8 before the vertical pass, so every output
        byte matches Image.resize(..., BILINEAR) exactly.
        """
        _PREC = 22
        _SH = 1 << (_PREC - 1)
        _C1 = 524288
        _C3 = 1572864
        _E1 = 599186
        _E3 = 1797559

        h, w, _ = src.shape
        oh = h // 2
        ow = w // 2
        for oy in _NB_PRANGE(oh):
            rows = np.empty((4, ow, 3), dtype=np.uint8)
            for t in range(4):
                sy = 2 * oy - 1 + t
                if sy < 0:
                    sy = 0
                elif sy > h - 1:
                    sy = h - 1
                for ox in range(ow):
                    if ox == 0:
                        x0 = 0
                        for c in range(3):
                            s = (src[sy, x0, c] * _E3 + src[sy, x0 + 1, c] * _E3
                                 + src[sy, x0 + 2, c] * _E1 + _SH) >> _PREC
                            if s > 255:
                                s = 255
                            rows[t, ox, c] = s
                    elif ox == ow - 1:
                        x0 = w - 3
                        for c in range(3):
                            s = (src[sy, x0, c] * _E1 + src[sy, x0 + 1, c] * _E3
                                 + src[sy, x0 + 2, c] * _E3 + _SH) >> _PREC
                            if s > 255:
                                s = 255
                            rows[t, ox, c] = s
                    else:
                        x0 = 2 * ox - 1
                        for c in range(3):
                            s = (src[sy, x0, c] * _C1 + src[sy, x0 + 1, c] * _C3
                                 + src[sy, x0 + 2, c] * _C3 + src[sy, x0 + 3, c] * _C1
                                 + _SH) >> _PREC
                            if s > 255:
                                s = 255
                            rows[t, ox, c] = s
            if oy == 0:
                v0, v1, v2, v3 = 0, _E3, _E3, _E1
            elif oy == oh - 1:
                v0, v1, v2, v3 = _E1, _E3, _E3, 0
            else:
                v0, v1, v2, v3 = _C1, _C3, _C3, _C1
            for ox in range(ow):
                for c in range(3):
                    s = (rows[0, ox, c] * v0 + rows[1, ox, c] * v1
                         + rows[2, ox, c] * v2 + rows[3, ox, c] * v3
                         + _SH) >> _PREC
                    if s > 255:
                        s = 255
                    dst[oy, ox, c] = s

    # Compile the tile helper (and its inline helper) up front with exactly the
    # argument types the serial/parallel wrappers use, so the first frame never
    # pays for it and the helper's cache entry exists before its callers build
    # their own keys.
    _span_bound(0.0, 1.0, 0.0)
    _rasterize_tile(
        np.zeros(1),
        np.zeros(1),
        np.zeros(1),
        np.zeros((1, 3), dtype=np.int32),
        np.zeros((1, 3), dtype=np.float64),
        np.zeros(1, dtype=np.float64),
        np.zeros((1, 3, 3), dtype=np.float64),
        np.zeros(3, dtype=np.float64),
        np.zeros(3, dtype=np.float64),
        np.zeros(3, dtype=np.float64),
        True,
        np.zeros(3, dtype=np.float64),
        np.zeros((2, 2), dtype=np.float64),
        np.zeros((2, 2, 3), dtype=np.uint8),
        np.zeros(1, dtype=np.int64),
        np.zeros(1, dtype=np.bool_),
        np.zeros(1, dtype=np.float64),
        False,
        np.zeros(1, dtype=np.uint8),
        False,
        1e-4,
        0, 2, 0, 2,
    )

    return (
        _rasterize_triangles_numba,
        _draw_edges_numba,
        _downsample2_bilinear_numba,
    )


_rasterize_triangles_numba = None
_draw_edges_numba = None
_downsample2_bilinear_numba = None

# Dispatcher globals used inside the jitted kernels. They are assigned by
# _build_numba_kernel(); referencing them as module globals (instead of closure
# cells) keeps numba's disk-cache keys stable across processes.
_NB_PRANGE = None
_NB_SPAN_BOUND = None
_NB_RASTER_TILE = None


# Rasterizer acceleration state:
#   None  -> not warmed up yet (render with NumPy, warm up in background)
#   True  -> compiled and ready (use the numba kernel)
#   False -> unavailable / failed (permanently use the NumPy path)
_RASTER_NUMBA_STATE: Optional[bool] = None
_RASTER_WARMUP_LOCK = threading.Lock()
_RASTER_WARMUP_STARTED = False
_RASTER_THREADS = 1


def _warmup_rasterizer() -> None:
    """Compiles the numba kernel off the GUI thread so the first pan/zoom is fast."""
    global _rasterize_triangles_numba, _draw_edges_numba, _downsample2_bilinear_numba
    global _RASTER_NUMBA_STATE, _RASTER_THREADS
    try:
        import numba as _numba

        _RASTER_THREADS = max(1, int(_numba.get_num_threads()))
        kernel, edge_kernel, down_kernel = _build_numba_kernel()
        tris = np.array([[0, 1, 2]], dtype=np.int32)
        dummy_nrm = np.array([[[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.0]]], dtype=np.float64)
        dummy_vec = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        kernel(
            np.array([0.0, 4.0, 0.0], dtype=np.float64),
            np.array([0.0, 0.0, 4.0], dtype=np.float64),
            np.array([0.0, 0.0, 0.0], dtype=np.float64),
            tris,
            np.array([[1.0, 1.0, 1.0]], dtype=np.float64),
            np.array([1.0], dtype=np.float64),
            dummy_nrm,
            dummy_vec, dummy_vec, dummy_vec, True,
            np.array([1.0, 1.0, 1.0], dtype=np.float64),
            8, 8,
            np.full((8, 8), -1e18, dtype=np.float64),
            np.zeros((8, 8, 3), dtype=np.uint8),
            np.array([0], dtype=np.int64),
            np.array([True]),
            np.array([1.0], dtype=np.float64),
            False,
            np.array([0, 0, 0], dtype=np.uint8),
            False,
            1e-4,
        )
        _rasterize_triangles_numba = kernel
        # The default call above only compiles the serial scanline. Real frames
        # on any non-tiny viewport go through the tiled parallel variant, which
        # is a separate specialization (and a multi-second compile), so warm it
        # up here instead of stalling the first frame after startup.
        kernel(
            np.array([0.0, 4.0, 0.0], dtype=np.float64),
            np.array([0.0, 0.0, 4.0], dtype=np.float64),
            np.array([0.0, 0.0, 0.0], dtype=np.float64),
            tris,
            np.array([[1.0, 1.0, 1.0]], dtype=np.float64),
            np.array([1.0], dtype=np.float64),
            dummy_nrm,
            dummy_vec, dummy_vec, dummy_vec, True,
            np.array([1.0, 1.0, 1.0], dtype=np.float64),
            8, 8,
            np.full((8, 8), -1e18, dtype=np.float64),
            np.zeros((8, 8, 3), dtype=np.uint8),
            np.array([0], dtype=np.int64),
            np.array([True]),
            np.array([1.0], dtype=np.float64),
            False,
            np.array([0, 0, 0], dtype=np.uint8),
            False,
            1e-4,
            4, 8, 2, 2,
        )
        edge_kernel(
            np.array([[0.0, 0.0, 0.0]]),
            np.array([[4.0, 4.0, 0.0]]),
            np.array([1.0, 0.0, 0.0]),
            np.array([0.0, 1.0, 0.0]),
            np.array([0.0, 0.0, 1.0]),
            0.0, 0.0, 1.0, 8, 8, 0.0, 0.0,
            np.full((8, 8), -1e18, dtype=np.float64),
            np.zeros((8, 8, 3), dtype=np.uint8),
            np.array([0, 0, 0], dtype=np.uint8),
            0.1, True, False,
        )
        _draw_edges_numba = edge_kernel
        down_kernel(
            np.zeros((8, 8, 3), dtype=np.uint8),
            np.zeros((4, 4, 3), dtype=np.uint8),
        )
        _downsample2_bilinear_numba = down_kernel
        _RASTER_NUMBA_STATE = True
    except Exception:  # pragma: no cover - cache dir may be read-only
        _RASTER_NUMBA_STATE = False


def warmup_rasterizer_async() -> None:
    """Starts a one-shot background compilation of the numba rasterizer."""
    global _RASTER_NUMBA_STATE, _RASTER_WARMUP_STARTED
    with _RASTER_WARMUP_LOCK:
        if _RASTER_WARMUP_STARTED or _RASTER_NUMBA_STATE is not None:
            return
        _RASTER_WARMUP_STARTED = True
    threading.Thread(
        target=_warmup_rasterizer, name="plant3d-raster-warmup", daemon=True
    ).start()


def wait_for_rasterizer(timeout: float = 5.0) -> bool:
    """Block until the background JIT warmup settles; True when numba is usable.

    Publish/preview workers render once and exit, so paying the warmup wait is
    much cheaper than rendering that single frame through the NumPy fallback.
    """
    if _RASTER_NUMBA_STATE is not None:
        return bool(_RASTER_NUMBA_STATE)
    warmup_rasterizer_async()
    deadline = time.monotonic() + max(0.0, float(timeout))
    while _RASTER_NUMBA_STATE is None and time.monotonic() < deadline:
        time.sleep(0.01)
    return _RASTER_NUMBA_STATE is True


# ============================================================================
# 7b. Manifold shape -> renderable mesh adapter
# ============================================================================


class _MeshData:
    """Triangles + feature edges + precomputed shading/silhouette caches of a Manifold shape."""

    def __init__(self, verts: np.ndarray, tris: np.ndarray, edges: np.ndarray):
        self.verts = verts
        self.tris = tris
        self.tris_i32 = np.ascontiguousarray(tris, dtype=np.int32)
        self.edges = edges
        self._empty = len(verts) == 0 or len(tris) == 0
        self._cache_lock = threading.Lock()
        self._static_face_cache = None
        self._smooth_shading_cache = None
        self._silhouette_topology = None
        self._face_shading_cache = {}
        self._silhouette_cache = {}

    def IsNull(self) -> bool:
        return self._empty


def _get_static_face_cache(mesh: _MeshData):
    """Return view-independent (normals, valid, base_face_int) cached on *mesh*."""
    cached = mesh._static_face_cache
    if cached is not None:
        return cached
    with mesh._cache_lock:
        if mesh._static_face_cache is not None:
            return mesh._static_face_cache
        tv3 = mesh.verts[mesh.tris]  # (M, 3, 3)
        e1 = tv3[:, 1] - tv3[:, 0]
        e2 = tv3[:, 2] - tv3[:, 0]
        normals = np.cross(e1, e2)
        n_len = np.linalg.norm(normals, axis=1, keepdims=True)
        valid = n_len[:, 0] > 1e-10
        normals[valid] /= n_len[valid]
        normals = np.ascontiguousarray(normals, dtype=np.float64)
        base_face_int = (
            0.36
            + 0.46 * np.abs(normals @ _LIGHT1)
            + 0.14 * np.abs(normals @ _LIGHT2)
        )
        mesh._static_face_cache = (normals, valid, base_face_int)
        return mesh._static_face_cache


def _get_smooth_shading_cache(mesh: _MeshData, normals: Optional[np.ndarray] = None):
    """Return view-independent (blend_n, base_int) cached on *mesh*."""
    cached = mesh._smooth_shading_cache
    if cached is not None:
        return cached
    with mesh._cache_lock:
        if mesh._smooth_shading_cache is not None:
            return mesh._smooth_shading_cache
        if normals is None:
            normals, _, _ = _get_static_face_cache(mesh)
        blend_n = _smooth_corner_normals(mesh.verts, mesh.tris, normals)
        base_int = (
            0.36
            + 0.46 * np.abs(blend_n @ _LIGHT1)
            + 0.14 * np.abs(blend_n @ _LIGHT2)
        )
        mesh._smooth_shading_cache = (blend_n, base_int)
        return mesh._smooth_shading_cache


def _get_silhouette_topology(mesh: _MeshData, normals: Optional[np.ndarray] = None):
    """Return view-independent silhouette adjacency topology cached on *mesh*."""
    cached = mesh._silhouette_topology
    if cached is not None:
        return cached
    with mesh._cache_lock:
        if mesh._silhouette_topology is not None:
            return mesh._silhouette_topology
        if normals is None:
            normals, _, _ = _get_static_face_cache(mesh)
        topo = _build_silhouette_topology(mesh.verts, mesh.tris, normals=normals)
        mesh._silhouette_topology = topo
        return topo


def _mesh_from_shape(shape, deflection: float = 0.4, angular: float = 0.25) -> _MeshData:
    """Extracts float64 vertices, triangles, and dihedral feature edges from a ManifoldShape."""
    from .geometry_backend import is_manifold_shape

    if isinstance(shape, _MeshData):
        return shape
    if is_manifold_shape(shape):
        cached = getattr(shape, "_cached_mesh", None)
        if cached is not None:
            return cached
        v_arr, t_arr, e_arr = shape.to_mesh_arrays_with_edges(crease_angle_deg=30.0)
        mesh = _MeshData(v_arr, t_arr, e_arr)
        shape._cached_mesh = mesh
        return mesh
    return _MeshData(
        np.zeros((0, 3), dtype=np.float64),
        np.zeros((0, 3), dtype=np.int32),
        np.zeros((0, 2, 3), dtype=np.float64),
    )


def prepare_shape_for_display(shape) -> Optional[_MeshData]:
    """Precompute mesh, static face lighting, smooth normals, and silhouette topology.

    Safe to call from a background build thread on freshly constructed shapes so
    the GUI thread's DisplayShape + first frame never stalls on normal smoothing.
    """
    mf_shape = getattr(shape, "shape", shape)
    if mf_shape is None:
        return None
    try:
        if mf_shape.IsNull():
            return None
    except Exception:
        return None
    mesh = _mesh_from_shape(mf_shape)
    if mesh.IsNull():
        return mesh
    normals, _, _ = _get_static_face_cache(mesh)
    _get_smooth_shading_cache(mesh, normals=normals)
    _get_silhouette_topology(mesh, normals=normals)
    return mesh


# ============================================================================
# 7. Supersampled Z-Buffer 3D CAD Offscreen Renderer (Viewer3d)
# ============================================================================

Aspect_TOL_SOLID = 0
Graphic3d_TypeOfShadingModel_Unlit = 0
# 模型面灰色基准：
# - MODEL_FACE_RGB 用于离屏预览/软件光栅（配合自研光照），呈现参考图的中性钢灰。
# - VIEWPORT_FACE_RGB 用于视口着色（配合塑料材质感），避免高光过曝。
MODEL_FACE_RGB = (0.75, 0.78, 0.83)
VIEWPORT_FACE_RGB = (0.62, 0.65, 0.70)
Quantity_NOC_GRAY50 = VIEWPORT_FACE_RGB
Quantity_NOC_BLACK = (0.08, 0.08, 0.08)


class Quantity_Color:
    def __init__(self, *args):
        if len(args) == 1 and isinstance(args[0], tuple):
            self.rgb = args[0]
        elif len(args) >= 3:
            self.rgb = (float(args[0]), float(args[1]), float(args[2]))
        else:
            self.rgb = (0.58, 0.62, 0.66)


def _as_rgb(color):
    """把内部 _Quasi 颜色或 (r,g,b) 序列统一成 (r, g, b) 浮点元组。"""
    if color is None:
        return None
    # 面边界线色等内部属性会以 (r, g, b) 浮点元组保存，二次读取时必须原样返回，
    # 否则会掉进下面的兜底默认色，导致边线被渲染成与面色接近的浅灰而“看不见”。
    if isinstance(color, (tuple, list)) and len(color) >= 3:
        try:
            return (float(color[0]), float(color[1]), float(color[2]))
        except (TypeError, ValueError):
            pass
    rgb = getattr(color, "rgb", None)
    if isinstance(rgb, (tuple, list)) and len(rgb) == 3:
        return tuple(float(x) for x in rgb)
    try:
        return (float(color.Red()), float(color.Green()), float(color.Blue()))
    except Exception:
        pass
    try:
        vec = color.Rgb()
        data = vec.GetData() if hasattr(vec, "GetData") else vec
        return (float(data[0]), float(data[1]), float(data[2]))
    except Exception:
        return (0.58, 0.62, 0.66)


class _Prs3d_LineAspect:
    def __init__(self):
        self.color = Quantity_NOC_BLACK
        self.width = 1.0

    def SetColor(self, c) -> None:
        self.color = _as_rgb(c)

    def SetWidth(self, w: float) -> None:
        self.width = float(w)

    def SetTypeOfLine(self, tol: int) -> None:
        pass


class _Prs3d_Drawer:
    def __init__(self, inherit: bool = False):
        # None = 跟随视口全局 drawer；True/False = 该实体显式开关边线。
        self.face_boundary_draw = None if inherit else False
        self.shading_model = Graphic3d_TypeOfShadingModel_Unlit
        self.line_aspect = _Prs3d_LineAspect()

    def SetFaceBoundaryDraw(self, on: bool) -> None:
        self.face_boundary_draw = bool(on)

    def FaceBoundaryAspect(self) -> _Prs3d_LineAspect:
        return self.line_aspect

    def SetShadingModel(self, model: int) -> None:
        self.shading_model = model


class _AIS_Shape:
    """AIS_Shape 的轻量替身，供无 OpenGL 时的软件光栅视口使用。

    Qt 窗口层用 `_ais_objects` 记录每个已显示实体，并按实体切换边线样式。
    软件光栅器视口返回可显示的句柄列表，早期后备视口曾恒返回空列表，
    导致 `_ais_objects` 永远为空、按实体开关边线全部空转。
    这里只实现窗口层用到的那部分接口（属性抽屉 / 颜色 / 透明度）。
    """

    def __init__(self, viewer: "Viewer3d", mesh: "_MeshData", rgb):
        self._viewer = viewer
        self.mesh = mesh
        self.color = rgb
        self._drawer = _Prs3d_Drawer(inherit=True)
        mesh.ais = self

    def Attributes(self) -> _Prs3d_Drawer:
        drawer = _Prs3d_Drawer(inherit=True)
        drawer.face_boundary_draw = self._drawer.face_boundary_draw
        drawer.shading_model = self._drawer.shading_model
        drawer.line_aspect.color = self._drawer.line_aspect.color
        drawer.line_aspect.width = self._drawer.line_aspect.width
        return drawer

    def SetAttributes(self, drawer) -> None:
        self._drawer = drawer

    def SetColor(self, color) -> None:
        rgb = _as_rgb(color)
        if rgb is None:
            return
        self.color = rgb
        for index, (mesh, _old) in enumerate(self._viewer._shapes):
            if mesh is self.mesh:
                self._viewer._shapes[index] = (mesh, rgb)
                break

    def SetTransparency(self, *args, **kwargs) -> None:
        pass

    def SetMaterial(self, *args, **kwargs) -> None:
        pass

    def SetDisplayMode(self, *args, **kwargs) -> None:
        pass

    def IsNull(self) -> bool:
        return self.mesh.IsNull()

    def Shape(self):
        return self.mesh


class _AIS_InteractiveContext:
    def __init__(self, viewer=None):
        self._viewer = viewer
        self.drawer = _Prs3d_Drawer()

    def DefaultDrawer(self) -> _Prs3d_Drawer:
        return self.drawer

    def Remove(self, ais=None, *args, **kwargs) -> None:
        mesh = getattr(ais, "mesh", None)
        if self._viewer is None or mesh is None:
            return
        self._viewer._shapes = [
            entry for entry in self._viewer._shapes if entry[0] is not mesh
        ]

    def Redisplay(self, *args, **kwargs) -> None:
        pass

    def RemoveAll(self, *args, **kwargs) -> None:
        if self._viewer is not None:
            self._viewer.EraseAll()

    def UpdateCurrentViewer(self) -> None:
        pass


class _V3d_View:
    def __init__(self, viewer: "Viewer3d"):
        self._viewer = viewer
        self._bg_top = (38, 44, 54)
        self._bg_bot = (24, 28, 36)

    def SetBgGradientColors(self, c1: Quantity_Color, c2: Quantity_Color, *args) -> None:
        self._bg_top = tuple(int(max(0, min(255, x * 255))) for x in _as_rgb(c1))
        self._bg_bot = tuple(int(max(0, min(255, x * 255))) for x in _as_rgb(c2))

    def SetBackgroundColor(self, c: Quantity_Color) -> None:
        rgb = tuple(int(max(0, min(255, x * 255))) for x in _as_rgb(c))
        self._bg_top = rgb
        self._bg_bot = rgb

    def FitAll(self, margin: float = 0.08) -> None:
        pass

    def ZFitAll(self) -> None:
        pass

    def MustBeResized(self) -> None:
        pass

    def Redraw(self) -> None:
        pass

    def Dump(self, filename: str) -> bool:
        img = self._viewer._render_image(self._bg_top, self._bg_bot)
        os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
        img.save(filename)
        return True


class Viewer3d:
    """High-precision supersampled Z-buffer CAD renderer (Viewer3d)."""

    def __init__(self, *args, **kwargs):
        self._width = 800
        self._height = 600
        self._mode = "shaded"  # "shaded", "wireframe", "hlr"
        self._view_dir = "iso"  # "iso", "front", "right", "top"
        self._custom_view = None
        self._zoom = 1.0
        self._pan_px = [0.0, 0.0]
        self._shapes: List[Tuple[_MeshData, Tuple[float, float, float]]] = []
        self._extra_pts_3d: Optional[np.ndarray] = None
        self._margin: float = 0.14
        self._fast_mode = False
        self._fast_edges = False
        self._use_stable_framing = False
        self._pan_scale: Optional[float] = None
        self._ports: List[dict] = []
        self._show_ports = True
        self._scene_bounds_cache = None
        # Always two-sided: mesh-CSG results are not guaranteed to be watertight
        # or consistently wound, and back-face culling would punch see-through
        # holes into bores (one in five shipped scripts are affected).  |N.L|
        # lighting keeps the back side lit instead of black.
        # Frame buffers are reused across renders: a 2400x2000 z-buffer is 38 MB,
        # and re-faulting it every pan/zoom frame costs more than the raster itself.
        self._zbuf_cache: dict = {}
        self._bg_cache: dict = {}
        self.Context = _AIS_InteractiveContext(self)
        self.View = _V3d_View(self)
        warmup_rasterizer_async()

    def SetExtraFramingPoints(self, pts_3d: Optional[np.ndarray], margin: float = 0.12) -> None:
        self._extra_pts_3d = np.asarray(pts_3d, dtype=np.float64) if pts_3d is not None and len(pts_3d) > 0 else None
        self._margin = float(margin)
        self._scene_bounds_cache = None

    def SetStableFraming(self, enabled: bool = True) -> None:
        """启用固定 3D 包围球取景与旋转中心，消除长条构件旋转时的呼吸缩放与漂移。"""
        self._use_stable_framing = bool(enabled)

    def SetPanScale(self, scale: Optional[float]) -> None:
        """设置渲染缓冲区相对控件逻辑像素的缩放比，消除快帧与高清帧切换时的平移跳位。"""
        self._pan_scale = float(scale) if scale is not None else None

    def SetPorts(self, ports: Optional[List[dict]]) -> None:
        """设置当前模型端口列表（[{point, dir, ...}]），供交互视口叠加方向箭头。"""
        cleaned = []
        for idx, p in enumerate(ports or (), 1):
            if not isinstance(p, dict):
                continue
            pt = p.get("point")
            dv = p.get("dir", p.get("direction"))
            if pt is None or dv is None or len(pt) < 3 or len(dv) < 3:
                continue
            cleaned.append({
                "name": str(p.get("name") or f"S{idx}"),
                "point": (float(pt[0]), float(pt[1]), float(pt[2])),
                "dir": (float(dv[0]), float(dv[1]), float(dv[2])),
            })
        self._ports = cleaned

    def GetPorts(self) -> List[dict]:
        return self._ports

    def SetShowPorts(self, visible: bool) -> None:
        self._show_ports = bool(visible)

    def GetShowPorts(self) -> bool:
        return bool(self._show_ports)

    def Create(self, *args, **kwargs) -> None:
        pass

    def SetSize(self, w: int, h: int) -> None:
        self._width = max(16, int(w))
        self._height = max(16, int(h))

    def SetModeShaded(self) -> None:
        self._mode = "shaded"

    def SetModeWireFrame(self) -> None:
        self._mode = "wireframe"

    def SetModeHLR(self) -> None:
        self._mode = "hlr"

    def SetFastMode(self, enabled: bool = True) -> None:
        """交互期快速渲染：1x 采样、跳过边线，仍保持平滑角点法线着色。"""
        self._fast_mode = bool(enabled)

    def clone_snapshot(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        fast_mode: Optional[bool] = None,
        zbuf_cache: Optional[dict] = None,
        bg_cache: Optional[dict] = None,
        pan_scale: Optional[float] = None,
    ) -> "Viewer3d":
        """Create a lightweight, thread-isolated view snapshot for off-thread rendering."""
        snap = Viewer3d.__new__(Viewer3d)
        snap._width = max(16, int(self._width if width is None else width))
        snap._height = max(16, int(self._height if height is None else height))
        snap._mode = self._mode
        snap._view_dir = self._view_dir
        if self._custom_view is not None:
            snap._custom_view = tuple(np.array(vec, dtype=np.float64, copy=True) for vec in self._custom_view)
        else:
            snap._custom_view = None
        snap._zoom = float(self._zoom)
        snap._pan_px = [float(self._pan_px[0]), float(self._pan_px[1])]
        snap._shapes = list(self._shapes)
        snap._extra_pts_3d = self._extra_pts_3d
        snap._margin = float(self._margin)
        snap._fast_mode = bool(self._fast_mode if fast_mode is None else fast_mode)
        snap._fast_edges = bool(self._fast_edges)
        snap._use_stable_framing = bool(self._use_stable_framing)
        snap._pan_scale = float(pan_scale) if pan_scale is not None else self._pan_scale
        snap._ports = list(self._ports)
        snap._show_ports = bool(self._show_ports)
        snap._scene_bounds_cache = self._scene_bounds_cache
        snap._zbuf_cache = zbuf_cache if zbuf_cache is not None else {}
        snap._bg_cache = bg_cache if bg_cache is not None else {}

        default_src = self.Context.DefaultDrawer()
        default_copy = _Prs3d_Drawer(inherit=False)
        default_copy.face_boundary_draw = default_src.face_boundary_draw
        default_copy.shading_model = default_src.shading_model
        default_copy.line_aspect.color = default_src.line_aspect.color
        default_copy.line_aspect.width = default_src.line_aspect.width
        ctx = _AIS_InteractiveContext(snap)
        ctx.drawer = default_copy
        snap.Context = ctx

        snap._drawer_snapshot = {}
        for mesh, _rgb in snap._shapes:
            ais = getattr(mesh, "ais", None)
            if ais is not None and ais._drawer is not None:
                d = ais._drawer
                d_copy = _Prs3d_Drawer(inherit=True)
                d_copy.face_boundary_draw = d.face_boundary_draw
                d_copy.shading_model = d.shading_model
                d_copy.line_aspect.color = d.line_aspect.color
                d_copy.line_aspect.width = d.line_aspect.width
                snap._drawer_snapshot[id(mesh)] = d_copy

        view = _V3d_View(snap)
        view._bg_top = tuple(self.View._bg_top)
        view._bg_bot = tuple(self.View._bg_bot)
        snap.View = view
        return snap

    def EraseAll(self) -> None:
        self._shapes.clear()
        self._scene_bounds_cache = None

    def DisplayShape(self, shape, color=None, update: bool = False, **kwargs):
        rgb = _as_rgb(color) if color is not None else None


        ais_objects = []
        items = shape if isinstance(shape, (list, tuple)) else [shape]
        for item in items:
            mf_shape = getattr(item, "shape", item)
            if mf_shape is None:
                continue
            try:
                if mf_shape.IsNull():
                    continue
            except Exception:
                continue
            mesh = _mesh_from_shape(mf_shape)
            item_rgb = rgb or _as_rgb(getattr(item, "color", None)) or _as_rgb(getattr(mf_shape, "color", None)) or MODEL_FACE_RGB
            self._shapes.append((mesh, item_rgb))
            self._scene_bounds_cache = None
            ais_objects.append(_AIS_Shape(self, mesh, item_rgb))
        return ais_objects

    def FitAll(self) -> None:
        self._zoom = 1.0
        self._pan_px = [0.0, 0.0]

    def Repaint(self) -> None:
        pass

    def set_bg_gradient_color(self, c1, c2, *args) -> None:
        if isinstance(c1, (list, tuple)) and len(c1) >= 3:
            self.View._bg_top = (int(c1[0]), int(c1[1]), int(c1[2]))
        if isinstance(c2, (list, tuple)) and len(c2) >= 3:
            self.View._bg_bot = (int(c2[0]), int(c2[1]), int(c2[2]))

    def View_Iso(self) -> None:
        self._view_dir = "iso"
        self._custom_view = None

    def View_Front(self) -> None:
        self._view_dir = "front"
        self._custom_view = None

    def View_Rear(self) -> None:
        self._view_dir = "rear"
        self._custom_view = None

    def View_Left(self) -> None:
        self._view_dir = "left"
        self._custom_view = None

    def View_Right(self) -> None:
        self._view_dir = "right"
        self._custom_view = None

    def View_Top(self) -> None:
        self._view_dir = "top"
        self._custom_view = None

    def View_Bottom(self) -> None:
        self._view_dir = "bottom"
        self._custom_view = None

    def SetScale(self, scale: float) -> None:
        self._zoom = max(0.05, min(100.0, float(scale)))

    def Scale(self) -> float:
        return self._zoom

    def Zoom(self, factor: float) -> None:
        self._zoom = max(0.05, min(100.0, self._zoom * float(factor)))

    def ZoomAt(self, factor: float, cursor_x: float, cursor_y: float, view_w: float, view_h: float) -> None:
        """以控件逻辑像素 (cursor_x, cursor_y) 为不动点进行缩放。"""
        old_zoom = self._zoom
        new_zoom = max(0.05, min(100.0, old_zoom * float(factor)))
        ratio = new_zoom / max(old_zoom, 1e-12)
        mx = float(cursor_x) - float(view_w) * 0.5
        my = float(cursor_y) - float(view_h) * 0.5
        self._pan_px[0] = mx - (mx - self._pan_px[0]) * ratio
        self._pan_px[1] = my - (my - self._pan_px[1]) * ratio
        self._zoom = new_zoom

    def Pan(self, dx: float, dy: float) -> None:
        self._pan_px[0] += float(dx)
        self._pan_px[1] += float(dy)

    def Orbit(self, dx: float, dy: float) -> None:
        """无万向节死锁的 360° 自由轨迹球旋转（基于当前局部基矢连续正交旋转）。"""
        r, u, v = self.get_projection_basis()
        r = np.array(r, dtype=np.float64)
        u = np.array(u, dtype=np.float64)
        v = np.array(v, dtype=np.float64)
        # 统一横纵角速度；方向与常见 3D/Web 轨道一致（右拖绕屏幕 Up 向右拉、下拖绕屏幕 Right 向下拉）
        ax = -float(dx) * 0.007
        ay = -float(dy) * 0.007

        def rotate(vec, axis, angle):
            if abs(angle) < 1e-12:
                return vec
            axis = axis / max(np.linalg.norm(axis), 1e-12)
            c, s = math.cos(angle), math.sin(angle)
            return vec * c + np.cross(axis, vec) * s + axis * float(axis @ vec) * (1.0 - c)

        if abs(ax) > 1e-12:
            v = rotate(v, u, ax)
            r = rotate(r, u, ax)
        if abs(ay) > 1e-12:
            v = rotate(v, r, ay)
            u = rotate(u, r, ay)

        # Gram-Schmidt 正交归一化，杜绝连续拖动产生数值漂移与极点跳变
        v /= max(np.linalg.norm(v), 1e-12)
        r = r - float(r @ v) * v
        if np.linalg.norm(r) < 1e-8:
            fallback = np.array([1.0, 0.0, 0.0], dtype=np.float64)
            if abs(float(fallback @ v)) > 0.9:
                fallback = np.array([0.0, 1.0, 0.0], dtype=np.float64)
            r = np.cross(fallback, v)
        r /= max(np.linalg.norm(r), 1e-12)
        u = np.cross(v, r)
        u /= max(np.linalg.norm(u), 1e-12)
        self._custom_view = (r, u, v)

    def get_projection_basis(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Returns (right_vec, up_vec, view_vec_towards_camera) for the active view."""
        if self._custom_view is not None:
            return self._custom_view
        if self._view_dir == "front":
            # Looking along +Y (XZ plane: +X right, +Z up)
            r = np.array([1.0, 0.0, 0.0])
            u = np.array([0.0, 0.0, 1.0])
            v = np.array([0.0, -1.0, 0.0])
        elif self._view_dir == "rear":
            r = np.array([-1.0, 0.0, 0.0])
            u = np.array([0.0, 0.0, 1.0])
            v = np.array([0.0, 1.0, 0.0])
        elif self._view_dir == "left":
            r = np.array([0.0, -1.0, 0.0])
            u = np.array([0.0, 0.0, 1.0])
            v = np.array([-1.0, 0.0, 0.0])
        elif self._view_dir == "right":
            # Looking from +X (YZ plane: +Y right, +Z up)
            r = np.array([0.0, 1.0, 0.0])
            u = np.array([0.0, 0.0, 1.0])
            v = np.array([1.0, 0.0, 0.0])
        elif self._view_dir == "top":
            # Looking from +Z (XY plane: +X right, +Y up)
            r = np.array([1.0, 0.0, 0.0])
            u = np.array([0.0, 1.0, 0.0])
            v = np.array([0.0, 0.0, 1.0])
        elif self._view_dir == "bottom":
            r = np.array([1.0, 0.0, 0.0])
            u = np.array([0.0, -1.0, 0.0])
            v = np.array([0.0, 0.0, -1.0])
        else:
            # Standard AutoCAD Plant 3D SW/SE Isometric:
            # Camera at (1, -1, 0.85) -> +X goes down-right / up-right, +Z goes straight up
            v = np.array([1.0, -1.15, 0.82], dtype=np.float64)
            v = v / np.linalg.norm(v)
            world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            r = np.cross(world_up, v)
            r = r / np.linalg.norm(r)
            u = np.cross(v, r)
            u = u / np.linalg.norm(u)
        return r, u, v

    def _get_scene_bounds(self):
        if self._scene_bounds_cache is not None:
            return self._scene_bounds_cache
        all_verts = [s.verts for s, _ in self._shapes if not s.IsNull()]
        if not all_verts:
            return None
        if self._extra_pts_3d is not None and len(self._extra_pts_3d) > 0:
            all_verts.append(self._extra_pts_3d)
        scene_v = np.vstack(all_verts)
        bmin = np.min(scene_v, axis=0)
        bmax = np.max(scene_v, axis=0)
        center = 0.5 * (bmin + bmax)
        diam = max(float(np.linalg.norm(bmax - bmin)), 1e-3)
        self._scene_bounds_cache = (scene_v, center, diam)
        return self._scene_bounds_cache

    def _compute_framing(self, r, u, v, W: float, H: float, margin: float):
        bounds = self._get_scene_bounds()
        if bounds is None:
            return None
        scene_v, center3d, diam = bounds
        if self._use_stable_framing:
            # 固定 3D 包围球中心与直径：自由旋转任意角度都不会出现缩放呼吸或中心漂移
            eff_margin = min(margin, 0.08)
            cx = float(center3d @ r)
            cy = float(center3d @ u)
            scale = min(W, H) * (1.0 - 2.0 * eff_margin) / diam * self._zoom
            return cx, cy, scale, scene_v
        sx = scene_v @ r
        sy = scene_v @ u
        xmin, xmax = float(np.min(sx)), float(np.max(sx))
        ymin, ymax = float(np.min(sy)), float(np.max(sy))
        cx = 0.5 * (xmin + xmax)
        cy = 0.5 * (ymin + ymax)
        span_x = max(xmax - xmin, 1e-3)
        span_y = max(ymax - ymin, 1e-3)
        scale = min(W * (1.0 - 2.0 * margin) / span_x, H * (1.0 - 2.0 * margin) / span_y) * self._zoom
        return cx, cy, scale, scene_v

    def project_points(self, pts_3d: np.ndarray, width: Optional[int] = None, height: Optional[int] = None, margin: float = 0.14):
        """Projects 3D points to 2D pixel coordinates (px, py, depth) using the current fitted view."""
        W = width or self._width
        H = height or self._height
        r, u, v = self.get_projection_basis()
        eff_margin = self._margin if self._extra_pts_3d is not None else margin
        framing = self._compute_framing(r, u, v, W, H, eff_margin)
        if framing is None:
            return np.zeros((len(pts_3d), 2)), np.zeros(len(pts_3d))
        cx, cy, scale, _ = framing
        px = (pts_3d @ r - cx) * scale + W * 0.5 + self._pan_px[0]
        py = H * 0.5 - (pts_3d @ u - cy) * scale + self._pan_px[1]
        depth = pts_3d @ v
        return np.column_stack([px, py]), depth

    def _get_bg_gradient(self, W: int, H: int, bg_top, bg_bot) -> np.ndarray:
        """Returns a cached vertical gradient; callers must copy before writing."""
        key = (W, H, tuple(bg_top), tuple(bg_bot))
        grad = self._bg_cache.get(key)
        if grad is None:
            if len(self._bg_cache) >= 4:
                self._bg_cache.clear()
            t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
            grad = np.empty((H, W, 3), dtype=np.uint8)
            for c in range(3):
                col = (1.0 - t) * bg_top[c] + t * bg_bot[c]
                grad[:, :, c] = np.clip(col, 0, 255).astype(np.uint8)
            self._bg_cache[key] = grad
        return grad

    def _get_zbuf(self, W: int, H: int) -> np.ndarray:
        """Returns a reusable, cleared depth buffer."""
        key = (W, H)
        zbuf = self._zbuf_cache.get(key)
        if zbuf is None:
            if len(self._zbuf_cache) >= 3:
                self._zbuf_cache.clear()
            zbuf = np.empty((H, W), dtype=np.float64)
            self._zbuf_cache[key] = zbuf
        zbuf.fill(-1e18)
        return zbuf

    def _render_image(self, bg_top: Tuple[int, int, int], bg_bot: Tuple[int, int, int]) -> Image.Image:
        ss = 1 if self._fast_mode else (2 if max(self._width, self._height) <= 1200 else 1)
        W = self._width * ss
        H = self._height * ss

        # Vertical gradient background (cached, then copied so the returned image
        # never aliases a buffer that the next frame will overwrite).
        grad = self._get_bg_gradient(W, H, bg_top, bg_bot)
        bg = np.empty_like(grad)
        np.copyto(bg, grad)

        if not self._shapes:
            if ss > 1:
                return _downscale2_image(bg, self._width, self._height)
            return _attach_rgb_buffer(Image.fromarray(bg), bg)

        r, u, v = self.get_projection_basis()
        margin = self._margin if self._extra_pts_3d is not None else 0.14
        framing = self._compute_framing(r, u, v, W, H, margin)
        if framing is None:
            if ss > 1:
                return _downscale2_image(bg, self._width, self._height)
            return _attach_rgb_buffer(Image.fromarray(bg), bg)
        cx, cy, scale, all_verts = framing
        sz = all_verts @ v
        zmin, zmax = float(np.min(sz)), float(np.max(sz))
        z_span = max(zmax - zmin, 1.0)
        # _pan_scale 是渲染逻辑尺寸相对控件逻辑尺寸的比例；_render_image 在超采样缓冲 W=width*ss 上绘制，必须再乘以 ss，
        # 否则从快帧(ss=1)切换到高清帧(ss=2)时平移量少一半导致松手跳位抖动
        eff_pan_scale = (self._pan_scale * ss) if self._pan_scale is not None else float(ss)
        pan_x = self._pan_px[0] * eff_pan_scale
        pan_y = self._pan_px[1] * eff_pan_scale

        # Depth buffer (larger depth = closer to camera)
        zbuf = self._get_zbuf(W, H)

        light1 = _LIGHT1
        light2 = _LIGHT2
        xs_all = np.arange(W, dtype=np.float64) + 0.5
        ys_all = np.arange(H, dtype=np.float64) + 0.5

        # Screen tiles for the parallel numba rasterizer. Tiles are disjoint, so
        # every pixel still sees triangles in the same back-to-front order.
        n_tiles = 1
        tile_w, tile_h, tile_cols = W, H, 1
        if (
            _RASTER_NUMBA_STATE is True
            and _rasterize_triangles_numba is not None
            and _RASTER_THREADS > 1
            and W * H >= 256 * 256
        ):
            n_tiles = min(_RASTER_THREADS, max(1, (W * H) // (192 * 192)))
            tile_cols = max(1, int(round(math.sqrt(n_tiles * W / float(max(H, 1))))))
            tile_cols = min(tile_cols, n_tiles)
            tile_rows = (n_tiles + tile_cols - 1) // tile_cols
            n_tiles = tile_cols * tile_rows
            tile_w = (W + tile_cols - 1) // tile_cols
            tile_h = (H + tile_rows - 1) // tile_rows

        if self._mode in ("shaded", "hlr"):
            for shape, base_rgb in self._shapes:
                if shape.IsNull():
                    continue
                verts = shape.verts
                tris = shape.tris
                px = (verts @ r - cx) * scale + W * 0.5 + pan_x
                py = H * 0.5 - (verts @ u - cy) * scale + pan_y
                pz = verts @ v

                # Split static face normals / lighting from per-view dot product so
                # orbiting never recomputes cross products, norms, or static light terms.
                view_v = np.ascontiguousarray(v, dtype=np.float64)
                shading_key = (view_v.tobytes(), self._mode)
                shading_cache = getattr(shape, "_face_shading_cache", None)
                if shading_cache is None:
                    shading_cache = {}
                    shape._face_shading_cache = shading_cache
                shading = shading_cache.get(shading_key)
                if shading is None:
                    normals, valid, base_face_int = _get_static_face_cache(shape)
                    facing = normals @ view_v
                    ndv = np.abs(facing)
                    face_int = np.clip(base_face_int + 0.08 * ndv, 0.22, 1.06)
                    cull_faces = False
                    shading = (normals, face_int, facing, cull_faces, valid)
                    with shape._cache_lock:
                        if len(shading_cache) >= 8:
                            shading_cache.clear()
                        shading_cache[shading_key] = shading
                normals, face_int, facing, cull_faces, valid = shading

                # Always use smooth corner normals and per-pixel Phong in both fast
                # and full modes so curved surfaces never show flat triangle facets.
                blend_n, base_int = _get_smooth_shading_cache(shape, normals=normals)
                tri_v_int = np.clip(base_int + 0.08 * np.abs(blend_n @ view_v), 0.22, 1.06)
                tri_nrm = blend_n
                use_phong = True

                base_rgb_arr = np.array(base_rgb, dtype=np.float64) * 255.0
                hlr_col = np.array([bg_top[0], bg_top[1], bg_top[2]], dtype=np.uint8)

                tri_z_avg = np.mean(pz[tris], axis=1)
                order = np.argsort(tri_z_avg)

                if _RASTER_NUMBA_STATE is True and _rasterize_triangles_numba is not None:
                    # Numba fast path: identical z-buffer semantics, far less Python overhead.
                    tris_i32 = getattr(shape, "tris_i32", None)
                    if tris_i32 is None:
                        tris_i32 = np.ascontiguousarray(tris, dtype=np.int32)
                        shape.tris_i32 = tris_i32
                    _rasterize_triangles_numba(
                        px, py, pz,
                        tris_i32,
                        tri_v_int, face_int, tri_nrm,
                        light1, light2, view_v, use_phong, base_rgb_arr,
                        W, H, zbuf, bg, order, valid, facing, cull_faces,
                        hlr_col, self._mode == "hlr", 0.0,
                        tile_w, tile_h, tile_cols, n_tiles,
                    )
                    continue

                for idx in order:
                    if not valid[idx]:
                        continue
                    if cull_faces and facing[idx] <= 0.0:
                        continue
                    t = tris[idx]
                    u0, u1, u2 = px[t[0]], px[t[1]], px[t[2]]
                    v0, v1, v2 = py[t[0]], py[t[1]], py[t[2]]
                    z0, z1, z2 = pz[t[0]], pz[t[1]], pz[t[2]]

                    ix_min = max(0, int(math.floor(min(u0, u1, u2))))
                    ix_max = min(W - 1, int(math.ceil(max(u0, u1, u2))))
                    iy_min = max(0, int(math.floor(min(v0, v1, v2))))
                    iy_max = min(H - 1, int(math.ceil(max(v0, v1, v2))))
                    if ix_min > ix_max or iy_min > iy_max:
                        continue

                    denom = (v1 - v2) * (u0 - u2) + (u2 - u1) * (v0 - v2)
                    if abs(denom) < 1e-5:
                        mx, my = int(round((u0 + u1 + u2) / 3.0)), int(round((v0 + v1 + v2) / 3.0))
                        mz = (z0 + z1 + z2) / 3.0
                        if 0 <= mx < W and 0 <= my < H and mz >= zbuf[my, mx]:
                            zbuf[my, mx] = mz
                            bg[my, mx] = hlr_col if self._mode == "hlr" else np.clip(face_int[idx] * base_rgb_arr, 0, 255).astype(np.uint8)
                        continue

                    xs = xs_all[ix_min:ix_max + 1]
                    ys = ys_all[iy_min:iy_max + 1]
                    xg = xs[None, :]
                    yg = ys[:, None]

                    w0 = ((v1 - v2) * (xg - u2) + (u2 - u1) * (yg - v2)) / denom
                    w1 = ((v2 - v0) * (xg - u2) + (u0 - u2) * (yg - v2)) / denom
                    w2 = 1.0 - w0 - w1

                    inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
                    if not np.any(inside):
                        continue

                    gz = w0 * z0 + w1 * z1 + w2 * z2
                    sub_zbuf = zbuf[iy_min:iy_max + 1, ix_min:ix_max + 1]
                    # NumPy 路径同步改为严格深度测试，避免薄壁背面与共面内衬覆写前像素
                    vis = inside & (gz > sub_zbuf)
                    if np.any(vis):
                        sub_zbuf[vis] = gz[vis]
                        sub_img = bg[iy_min:iy_max + 1, ix_min:ix_max + 1]
                        if self._mode == "hlr":
                            sub_img[vis] = hlr_col
                        elif use_phong:
                            w0_v = w0[vis]
                            w1_v = w1[vis]
                            w2_v = w2[vis]
                            n0 = tri_nrm[idx, 0]
                            n1 = tri_nrm[idx, 1]
                            n2 = tri_nrm[idx, 2]
                            nx = w0_v * n0[0] + w1_v * n1[0] + w2_v * n2[0]
                            ny = w0_v * n0[1] + w1_v * n1[1] + w2_v * n2[1]
                            nz = w0_v * n0[2] + w1_v * n1[2] + w2_v * n2[2]
                            n_len = np.sqrt(nx * nx + ny * ny + nz * nz)
                            good = n_len > 1e-12
                            inv_nl = np.where(good, 1.0 / np.where(good, n_len, 1.0), 0.0)
                            nx = nx * inv_nl
                            ny = ny * inv_nl
                            nz = nz * inv_nl
                            ndl1 = np.abs(nx * light1[0] + ny * light1[1] + nz * light1[2])
                            ndl2 = np.abs(nx * light2[0] + ny * light2[1] + nz * light2[2])
                            ndv = np.abs(nx * view_v[0] + ny * view_v[1] + nz * view_v[2])
                            g_int = np.clip(
                                0.36 + 0.46 * ndl1 + 0.14 * ndl2 + 0.08 * ndv,
                                0.22,
                                1.06,
                            )
                            g_int = np.where(good, g_int, face_int[idx])
                            sub_img[vis] = np.clip(
                                g_int[:, None] * base_rgb_arr[None, :], 0, 255
                            ).astype(np.uint8)
                        else:
                            i0, i1, i2 = tri_v_int[idx]
                            g_int = w0[vis] * i0 + w1[vis] * i1 + w2[vis] * i2
                            sub_img[vis] = np.clip(g_int[:, None] * base_rgb_arr[None, :], 0, 255).astype(np.uint8)

        # Draw sharp feature edges + silhouette edges. Each solid may override the
        # global boundary switch through its own AIS attributes drawer.
        default_drawer = self.Context.DefaultDrawer()
        mode_edges = self._mode in ("wireframe", "hlr")
        edges_enabled = not (self._fast_mode and not self._fast_edges)
        if edges_enabled and mode_edges:
            mode_edge_rgb = np.array([235, 240, 248], dtype=np.uint8) if sum(bg_top) < 380 else np.array([20, 24, 30], dtype=np.uint8)

        if edges_enabled and self._mode == "hlr":
            # A foreground/background transition is a visible outline even if
            # the source mesh has split seam vertices or grazing triangles.
            covered = zbuf > -1e17
            inside = covered.copy()
            inside[1:] &= covered[:-1]
            inside[:-1] &= covered[1:]
            inside[:, 1:] &= covered[:, :-1]
            inside[:, :-1] &= covered[:, 1:]
            bg[covered & ~inside] = mode_edge_rgb

        if edges_enabled:
            # 限制边线深度容差上限（防止大跨距薄壁桥架背面边线穿透 1.2mm 槽壁）
            z_bias = min(max(0.08, 0.0005 * z_span), 1.8)
            for shape, _ in self._shapes:
                if shape.IsNull():
                    continue
                drawer = None
                drawer_snap = getattr(self, "_drawer_snapshot", None)
                if drawer_snap is not None:
                    drawer = drawer_snap.get(id(shape))
                if drawer is None:
                    ais = getattr(shape, "ais", None)
                    if ais is not None:
                        drawer = ais._drawer
                if not mode_edges:
                    want_edges = (
                        drawer.face_boundary_draw
                        if drawer is not None and drawer.face_boundary_draw is not None
                        else default_drawer.face_boundary_draw
                    )
                    if not want_edges:
                        continue
                edge_width = 1.0
                if mode_edges:
                    edge_rgb = mode_edge_rgb
                else:
                    aspect = (drawer or default_drawer).FaceBoundaryAspect()
                    ec = _as_rgb(aspect.color)
                    edge_width = float(getattr(aspect, "width", 1.0))
                    edge_rgb = np.array([int(ec[0] * 255), int(ec[1] * 255), int(ec[2] * 255)], dtype=np.uint8)
                edge_list = []
                if len(shape.edges) > 0:
                    edge_list.append(shape.edges)

                # Extract silhouette edges (adjacent triangles whose normals flip sign along view_vec).
                # Pan/zoom keeps the same view vector, so cache the result per shape.
                silhouette_cache = getattr(shape, "_silhouette_cache", None)
                if silhouette_cache is None:
                    silhouette_cache = {}
                    shape._silhouette_cache = silhouette_cache
                view_key = v.tobytes()
                silhouette = silhouette_cache.get(view_key)
                if silhouette is None:
                    topo = _get_silhouette_topology(shape)
                    silhouette = _extract_silhouette_from_topology(topo, v)
                    with shape._cache_lock:
                        if len(silhouette_cache) >= 8:
                            silhouette_cache.clear()
                        silhouette_cache[view_key] = silhouette
                if len(silhouette) > 0:
                    edge_list.append(silhouette)

                if not edge_list:
                    continue
                all_e = np.vstack(edge_list)
                p0 = all_e[:, 0, :]
                p1 = all_e[:, 1, :]

                if _RASTER_NUMBA_STATE is True and _draw_edges_numba is not None:
                    # Same sampling / rounding / depth test, but one JIT pass
                    # instead of dozens of NumPy temporaries per edge chunk.
                    _draw_edges_numba(
                        p0, p1, r, u, v, cx, cy, scale, W, H, pan_x, pan_y,
                        zbuf, bg, edge_rgb, z_bias,
                        self._mode != "wireframe",
                        ss > 1 and edge_width > 1.2,
                    )
                    continue

                u0 = (p0 @ r - cx) * scale + W * 0.5 + pan_x
                v0 = H * 0.5 - (p0 @ u - cy) * scale + pan_y
                z0 = p0 @ v
                u1 = (p1 @ r - cx) * scale + W * 0.5 + pan_x
                v1 = H * 0.5 - (p1 @ u - cy) * scale + pan_y
                z1 = p1 @ v

                # 全向量化采样：把一批边展开成 2~2000 个采样点一次性光栅化，
                # 避免逐边 Python + np.clip 调度开销（大模型边线绘制的主要成本）。
                # 分块处理以限制最坏情况下的临时内存（缩放到极限时单边可达 2000 点）。
                edge_count = len(all_e)
                chunk_edges = 512
                for c0 in range(0, edge_count, chunk_edges):
                    c1 = min(c0 + chunk_edges, edge_count)
                    cu0, cu1 = u0[c0:c1], u1[c0:c1]
                    cv0, cv1 = v0[c0:c1], v1[c0:c1]
                    cz0, cz1 = z0[c0:c1], z1[c0:c1]

                    dist_px = np.ceil(np.hypot(cu1 - cu0, cv1 - cv0))
                    counts = np.clip((dist_px * 2).astype(np.int64) + 1, 2, 8192)
                    total = int(counts.sum())
                    if total <= 0:
                        continue
                    starts = np.repeat(np.arange(c1 - c0, dtype=np.int64), counts)
                    offsets = np.repeat(np.cumsum(counts) - counts, counts)
                    ts = (np.arange(total, dtype=np.int64) - offsets) / np.maximum(
                        counts[starts] - 1, 1
                    )

                    ux = np.rint(cu0[starts] + ts * (cu1[starts] - cu0[starts])).astype(np.int32)
                    vy = np.rint(cv0[starts] + ts * (cv1[starts] - cv0[starts])).astype(np.int32)
                    zz = cz0[starts] + ts * (cz1[starts] - cz0[starts])

                    in_bounds = (ux >= 0) & (ux < W) & (vy >= 0) & (vy < H)
                    ux, vy, zz = ux[in_bounds], vy[in_bounds], zz[in_bounds]
                    if len(ux) == 0:
                        continue
                    if self._mode != "wireframe":
                        # Check 3x3 pixel neighborhood minimum depth so grazing cylinder/cone
                        # silhouette edges are never self-occluded while back-edges behind plates stay hidden
                        ux_m1 = np.clip(ux - 1, 0, W - 1)
                        ux_p1 = np.clip(ux + 1, 0, W - 1)
                        vy_m1 = np.clip(vy - 1, 0, H - 1)
                        vy_p1 = np.clip(vy + 1, 0, H - 1)
                        # 仅对深度相近的邻域像素放宽遮挡，防止薄壁背面棱边借背景穿透至正面
                        z_cen = zbuf[vy, ux]
                        neigh_gap = max(1.0, z_bias * 12.0)
                        z_l = zbuf[vy, ux_m1]
                        z_r = zbuf[vy, ux_p1]
                        z_u = zbuf[vy_m1, ux]
                        z_d = zbuf[vy_p1, ux]
                        z_neigh = z_cen
                        for z_nb in (z_l, z_r, z_u, z_d):
                            z_neigh = np.where((z_nb < z_neigh) & ((z_cen - z_nb) <= neigh_gap), z_nb, z_neigh)
                        vis = zz >= (z_neigh - z_bias)
                        ux, vy = ux[vis], vy[vis]
                    if len(ux) == 0:
                        continue
                    bg[vy, ux] = edge_rgb
                    if ss > 1 and edge_width > 1.2:
                        # 2x 超采样铺满 2x2 像素，降采样后得到完整覆盖的 1px 实线
                        ux1 = np.clip(ux + 1, 0, W - 1)
                        vy1 = np.clip(vy + 1, 0, H - 1)
                        bg[vy1, ux1] = edge_rgb
                        bg[vy, ux1] = edge_rgb
                        bg[vy1, ux] = edge_rgb

        if ss > 1:
            return _downscale2_image(bg, self._width, self._height)
        return _attach_rgb_buffer(Image.fromarray(bg), bg)


def _downscale2_image(arr: np.ndarray, width: int, height: int) -> Image.Image:
    """2x BILINEAR downsample; numba path is bit-identical to PIL's resize."""
    if (
        _RASTER_NUMBA_STATE is True
        and _downsample2_bilinear_numba is not None
        and width >= 3
        and height >= 3
        and arr.shape[0] == 2 * height
        and arr.shape[1] == 2 * width
    ):
        out = np.empty((height, width, 3), dtype=np.uint8)
        _downsample2_bilinear_numba(arr, out)
        return _attach_rgb_buffer(Image.fromarray(out), out)
    img = Image.fromarray(arr).resize((width, height), Image.Resampling.BILINEAR)
    return img


def _attach_rgb_buffer(img: Image.Image, arr: np.ndarray) -> Image.Image:
    """Expose the backing RGB buffer so the Qt viewer can skip a tobytes() copy."""
    img._p3d_rgb_array = arr
    return img


def _build_silhouette_topology(
    verts: np.ndarray,
    tris: np.ndarray,
    normals: Optional[np.ndarray] = None,
):
    """Precompute view-independent silhouette candidate edge pairs for a mesh."""
    if len(tris) == 0:
        empty_i = np.zeros(0, dtype=np.int32)
        empty_p = np.zeros((0, 3), dtype=np.float64)
        return (np.zeros((0, 3), dtype=np.float64), empty_i, empty_i, empty_p, empty_p)
    if normals is None:
        tv = verts[tris]
        normals = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
        n_len = np.linalg.norm(normals, axis=1, keepdims=True)
        valid = n_len[:, 0] > 1e-10
        normals[valid] /= n_len[valid]
        normals = np.ascontiguousarray(normals, dtype=np.float64)

    # Quantize vertex positions to weld shared edges across triangle strips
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

    # 精确编码边键（避免超过 1e6 顶点时发生哈希碰撞）
    n_q = max(int(np.max(inv)) + 1, 1)
    keys = all_edges_q[:, 0] * n_q + all_edges_q[:, 1]
    order = np.argsort(keys)
    keys_s = keys[order]
    tri_s = tri_idx[order]
    v0_s = orig_v0[order]
    v1_s = orig_v1[order]

    # Adjacent pairs with same key
    same = keys_s[:-1] == keys_s[1:]
    idx_same = np.where(same)[0]
    if len(idx_same) == 0:
        empty_i = np.zeros(0, dtype=np.int32)
        empty_p = np.zeros((0, 3), dtype=np.float64)
        return (normals, empty_i, empty_i, empty_p, empty_p)

    t_a = tri_s[idx_same]
    t_b = tri_s[idx_same + 1]
    dot_n = np.sum(normals[t_a] * normals[t_b], axis=1)
    # 仅提取光滑曲面地平轮廓边（保留 0.65~0.9995 与高分段圆柱/参考实现严格对齐）
    smooth_pair = (dot_n > 0.65) & (dot_n < 0.9995)
    if not np.any(smooth_pair):
        empty_i = np.zeros(0, dtype=np.int32)
        empty_p = np.zeros((0, 3), dtype=np.float64)
        return (normals, empty_i, empty_i, empty_p, empty_p)

    chosen_idx = idx_same[smooth_pair]
    cand_t_a = np.ascontiguousarray(t_a[smooth_pair], dtype=np.int32)
    cand_t_b = np.ascontiguousarray(t_b[smooth_pair], dtype=np.int32)
    cand_p0 = np.ascontiguousarray(verts[v0_s[chosen_idx]], dtype=np.float64)
    cand_p1 = np.ascontiguousarray(verts[v1_s[chosen_idx]], dtype=np.float64)
    return (normals, cand_t_a, cand_t_b, cand_p0, cand_p1)


def _extract_silhouette_from_topology(topo, view_vec: np.ndarray) -> np.ndarray:
    """Select horizon silhouette edges for *view_vec* from precomputed topology."""
    normals, cand_t_a, cand_t_b, cand_p0, cand_p1 = topo
    if len(cand_t_a) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)
    ndv = normals @ view_vec
    sil = (ndv[cand_t_a] * ndv[cand_t_b]) <= 0.0
    if not np.any(sil):
        return np.zeros((0, 2, 3), dtype=np.float64)
    return np.stack([cand_p0[sil], cand_p1[sil]], axis=1)


def _extract_silhouette_edges(verts: np.ndarray, tris: np.ndarray, view_vec: np.ndarray) -> np.ndarray:
    """Finds silhouette and sharp crease edges from triangle mesh."""
    if len(tris) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)
    return _extract_silhouette_from_topology(_build_silhouette_topology(verts, tris), view_vec)



# ============================================================================
# 8. Backend selection - sole manifold3d kernel (OCC completely removed)
# ============================================================================

USING_PYTHON_BACKEND = False
USING_MANIFOLD_BACKEND = True
ACTIVE_KERNEL = "manifold"


def manifold_available() -> bool:
    """True when ``manifold3d`` is importable."""
    try:
        import manifold3d  # noqa: F401
        return True
    except Exception:
        return False


def get_active_kernel() -> str:
    """Return active modelling kernel name (always ``'manifold'``)."""
    from .geometry_backend import get_active_kernel as _get_active_kernel

    return _get_active_kernel()


def install_backend(kernel=None) -> bool:
    """Activate the sole ``manifold3d`` modelling backend.

    ``kernel`` 仅接受 ``'manifold'``（或 None/空）；传入 ``'occ'`` 会由
    ``normalize_kernel_name`` 抛 ValueError（OCC 内核已彻底移除）。
    """
    global USING_MANIFOLD_BACKEND, ACTIVE_KERNEL
    from .geometry_backend import (
        normalize_kernel_name,
        set_active_kernel,
    )

    normalize_kernel_name(kernel)
    if not manifold_available():
        raise ImportError(
            "plant3d_manifold 需要 manifold3d 才能建模：请运行 pip install manifold3d"
        )
    USING_MANIFOLD_BACKEND = True
    ACTIVE_KERNEL = set_active_kernel("manifold")
    return True
