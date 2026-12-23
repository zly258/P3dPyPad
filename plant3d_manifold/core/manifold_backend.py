# -*- coding: utf-8 -*-
"""Manifold3D (4.x) lightweight solid modelling backend for P3dPyPad.

All parametric meshes are constructed in ``float64`` via ``manifold3d.Mesh64``
so large world coordinates (>10,000 mm) do not lose sub-millimeter precision.
Circular segment counts adapt to radius and are rounded to multiples of 4 so
axis-aligned bounding boxes match analytical OCC bounds exactly at 0/90/180/270 deg.
"""

from __future__ import annotations

import math
from typing import Any, List, Optional, Sequence, Tuple

import manifold3d as m
import numpy as np

from .geometry_backend import GeometryBackend, ManifoldShape


# Default chordal tolerance (mm): <= 0.25 mm so large-radius flanges/blinds show
# smooth rims without visible faceting and inscribed-polygon volume error stays < 0.7%.
DEFAULT_CHORD_TOL_MM = 0.12


def adaptive_segments(
    radius: float,
    chord_tol: float = DEFAULT_CHORD_TOL_MM,
    min_seg: int = 48,
    max_seg: int = 128,
) -> int:
    """Adaptive circular segment count rounded up to a multiple of 4.

    Formula: ``N = clamp(ceil(pi / arccos(1 - delta / R)), min_seg, max_seg)``.
    For large radii (``R > 100 mm``), enforces at least 96 segments to eliminate
    visible faceting on large blind flanges and vessels. Rounding to a multiple
    of 4 guarantees exact vertices at 0, 90, 180, 270 deg, aligning bounding
    boxes with analytical OCC bounds.
    """
    r = max(float(radius), 1e-3)
    eff_min = max(int(min_seg), 96) if r > 100.0 else int(min_seg)
    eff_max = max(int(max_seg), eff_min)
    delta = max(float(chord_tol), 1e-4)
    ratio = max(-1.0, min(1.0, 1.0 - delta / r))
    if ratio >= 1.0 - 1e-12:
        n = eff_max
    else:
        n = int(math.ceil(math.pi / math.acos(ratio)))
    n = max(eff_min, min(eff_max, n))
    # Round up to multiple of 4 while staying within [eff_min, eff_max]
    n4 = ((n + 3) // 4) * 4
    return min(eff_max, max(eff_min, n4))


def _manifold_from_mesh64(verts: np.ndarray, tris: np.ndarray) -> m.Manifold:
    """Construct a double-precision ``manifold3d.Manifold`` from vertices & triangles.

    Automatically flips winding if the signed volume is negative.
    """
    v = np.ascontiguousarray(np.asarray(verts, dtype=np.float64).reshape(-1, 3))
    t = np.ascontiguousarray(np.asarray(tris, dtype=np.uint32).reshape(-1, 3))
    if len(v) == 0 or len(t) == 0:
        return m.Manifold()

    # Check signed volume = (1/6) * sum(v0 . (v1 x v2))
    v0 = v[t[:, 0]]
    v1 = v[t[:, 1]]
    v2 = v[t[:, 2]]
    signed_vol6 = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if signed_vol6 < 0.0:
        t = np.ascontiguousarray(t[:, [0, 2, 1]])

    mesh64 = m.Mesh64(vert_properties=v, tri_verts=t)
    mf = m.Manifold(mesh64)
    if mf.status() != m.Error.NoError:
        mesh64.merge()
        mf = m.Manifold(mesh64)
    return mf


def _align_ring_phase(ring_prev: np.ndarray, ring_next: np.ndarray) -> np.ndarray:
    """Circularly shift *ring_next* to minimize sum of squared distances to *ring_prev*.

    Prevents twist/self-intersection during multi-section lofting (e.g. ROUNDRECT,
    eccentric cones, arbitrary multi-section transitions).
    """
    n = len(ring_prev)
    if n <= 1 or len(ring_next) != n:
        return ring_next

    # Evaluate both forward shifts and reversed shifts in case orientation differs
    best_cost = float("inf")
    best_ring = ring_next
    for candidate in (ring_next, ring_next[::-1]):
        for shift in range(n):
            rolled = np.roll(candidate, -shift, axis=0)
            diff = rolled - ring_prev
            cost = float(np.sum(diff * diff))
            if cost < best_cost:
                best_cost = cost
                best_ring = rolled
    return best_ring


def loft_sections(
    rings_3d: Sequence[np.ndarray],
    close_caps: bool = True,
    align_phase: bool = True,
) -> m.Manifold:
    """Multi-section closed-loop loft (Manifold equivalent of ``BRepOffsetAPI_ThruSections``).

    Each element of *rings_3d* must be an ``(M, 3)`` float64 array of ordered loop
    vertices with identical vertex count ``M >= 3``.
    """
    if len(rings_3d) < 2:
        return m.Manifold()

    rings: List[np.ndarray] = [
        np.asarray(rings_3d[0], dtype=np.float64).reshape(-1, 3)
    ]
    n_pts = len(rings[0])
    if n_pts < 3:
        return m.Manifold()

    for raw_ring in rings_3d[1:]:
        ring = np.asarray(raw_ring, dtype=np.float64).reshape(-1, 3)
        if len(ring) != n_pts:
            raise ValueError(
                f"loft_sections 要求所有截面顶点数一致，收到 {len(ring)} != {n_pts}"
            )
        if align_phase:
            ring = _align_ring_phase(rings[-1], ring)
        rings.append(ring)

    n_rings = len(rings)
    verts_list = list(rings)
    tris: List[Tuple[int, int, int]] = []

    # Side strip triangles between consecutive rings
    for r_idx in range(n_rings - 1):
        b0 = r_idx * n_pts
        b1 = (r_idx + 1) * n_pts
        for i in range(n_pts):
            j = (i + 1) % n_pts
            tris.append((b0 + i, b0 + j, b1 + j))
            tris.append((b0 + i, b1 + j, b1 + i))

    if close_caps:
        c_start = np.mean(rings[0], axis=0, keepdims=True)
        c_end = np.mean(rings[-1], axis=0, keepdims=True)
        idx_start = n_rings * n_pts
        idx_end = idx_start + 1
        verts_list.append(c_start)
        verts_list.append(c_end)

        last_base = (n_rings - 1) * n_pts
        for i in range(n_pts):
            j = (i + 1) % n_pts
            # Start cap (outward normal opposite to ring traversal)
            tris.append((idx_start, j, i))
            # End cap (outward normal along ring traversal)
            tris.append((idx_end, last_base + i, last_base + j))

    verts = np.vstack(verts_list)
    return _manifold_from_mesh64(verts, np.asarray(tris, dtype=np.uint32))


def _resample_rectangle_loop(
    hx: float, hy: float, z: float, total_pts: int
) -> np.ndarray:
    """Resample an axis-aligned rectangle ``[-hx, hx] x [-hy, hy]`` at *z* into *total_pts*.

    ``total_pts`` is rounded to a multiple of 4 so all 4 rectangle corners are
    preserved as exact vertices (preserving exact L x W bounding box).
    Starting at ``(+hx, 0)`` going CCW aligns naturally with a standard circle
    starting at angle 0.
    """
    n4 = max(4, ((int(total_pts) + 3) // 4) * 4)
    per_side = n4 // 4
    half_side = max(1, per_side // 2)

    # Corners CCW starting from (+hx, +hy) -> (-hx, +hy) -> (-hx, -hy) -> (+hx, -hy)
    # To start at angle 0 (+hx, 0) and keep all 4 corners exact, distribute per_side
    # segments along each edge starting from (+hx, -hy) -> (+hx, +hy) -> (-hx, +hy) -> (-hx, -hy).
    corners = [
        (hx, -hy),
        (hx, hy),
        (-hx, hy),
        (-hx, -hy),
    ]
    pts: List[Tuple[float, float, float]] = []
    for edge_idx in range(4):
        x0, y0 = corners[edge_idx]
        x1, y1 = corners[(edge_idx + 1) % 4]
        for k in range(per_side):
            t = k / float(per_side)
            pts.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0), float(z)))
    arr = np.asarray(pts, dtype=np.float64)
    # Shift by half_side so index 0 sits at (+hx, 0) when per_side is even
    if per_side % 2 == 0:
        arr = np.roll(arr, -half_side, axis=0)
    return arr


def extract_feature_edges(
    verts: np.ndarray,
    tris: np.ndarray,
    crease_angle_deg: float = 30.0,
) -> np.ndarray:
    """Extract sharp feature edges from a triangle mesh using dihedral angles.

    Returns an ``(K, 2, 3)`` float64 array matching ``_MeshData.edges`` in
    ``core/backend.py``. Only shared edges whose two adjacent valid faces satisfy
    BOTH dihedral angle > ``crease_angle_deg`` and adjacent normal jump >
    ``2*sin(crease_angle_deg/2)`` are emitted — internal coplanar triangulation
    diagonals and smooth cylindrical wall edges are never drawn.
    """
    if len(verts) == 0 or len(tris) == 0:
        return np.zeros((0, 2, 3), dtype=np.float64)

    p0 = verts[tris[:, 0]]
    p1 = verts[tris[:, 1]]
    p2 = verts[tris[:, 2]]
    normals = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    valid = lens[:, 0] > 1e-10
    safe_lens = np.where(lens > 1e-10, lens, 1.0)
    normals = normals / safe_lens

    n_tri = len(tris)
    # all_edges stacks [e0 (0..n-1), e1 (0..n-1), e2 (0..n-1)], so triangle IDs tile!
    tri_idx = np.tile(np.arange(n_tri, dtype=np.int32), 3)
    e0 = np.stack([tris[:, 0], tris[:, 1]], axis=1)
    e1 = np.stack([tris[:, 1], tris[:, 2]], axis=1)
    e2 = np.stack([tris[:, 2], tris[:, 0]], axis=1)
    all_edges = np.concatenate([e0, e1, e2], axis=0)

    u = np.minimum(all_edges[:, 0], all_edges[:, 1]).astype(np.int64)
    v = np.maximum(all_edges[:, 0], all_edges[:, 1]).astype(np.int64)
    n_verts = max(len(verts), 1)
    keys = u * n_verts + v

    order = np.argsort(keys, kind="mergesort")
    keys_s = keys[order]
    tri_s = tri_idx[order]
    u_s = u[order]
    v_s = v[order]

    rad = math.radians(float(crease_angle_deg))
    cos_thresh = math.cos(rad)
    norm_jump_sq_thresh = (2.0 * math.sin(0.5 * rad)) ** 2
    chosen_u: List[np.ndarray] = []
    chosen_v: List[np.ndarray] = []

    if len(keys_s) > 1:
        same = keys_s[:-1] == keys_s[1:]
        idx_same = np.where(same)[0]
        if len(idx_same) > 0:
            t_a = tri_s[idx_same]
            t_b = tri_s[idx_same + 1]
            n_a = normals[t_a]
            n_b = normals[t_b]
            dots = np.sum(n_a * n_b, axis=1)
            diff = n_a - n_b
            norm_jump_sq = np.sum(diff * diff, axis=1)
            sharp = (
                valid[t_a]
                & valid[t_b]
                & (dots < cos_thresh)
                & (norm_jump_sq > norm_jump_sq_thresh)
            )
            if np.any(sharp):
                sel = idx_same[sharp]
                chosen_u.append(u_s[sel])
                chosen_v.append(v_s[sel])

    if not chosen_u:
        return np.zeros((0, 2, 3), dtype=np.float64)

    cu = np.concatenate(chosen_u)
    cv = np.concatenate(chosen_v)
    return np.stack([verts[cu], verts[cv]], axis=1).astype(np.float64, copy=False)


class ManifoldShapeBackend(GeometryBackend):
    """Concrete ``GeometryBackend`` powered by ``manifold3d`` 4.x."""

    name: str = "manifold"

    def make_box(self, L: float, W: float, H: float) -> ManifoldShape:
        """Plant 3D BOX: X=[-H/2, H/2], Y=[-L/2, L/2], Z=[-W/2, W/2]."""
        L = max(1e-3, float(L))
        W = max(1e-3, float(W))
        H = max(1e-3, float(H))
        mf = m.Manifold.cube(np.array([H, L, W], dtype=np.float64), center=True)
        return ManifoldShape(mf, recipe=("prim", "box", (L, W, H)))

    def make_cylinder(
        self, R: float, H: float, O: float = 0.0, R1: float = 0.0, R2: float = 0.0
    ) -> ManifoldShape:
        """Plant 3D CYLINDER along +Z [0, H], circular or elliptical, with optional bore O."""
        H = max(1e-3, float(H))
        O = max(0.0, float(O))
        is_elliptical = R1 > 0.0 and R2 > 0.0 and abs(R1 - R2) > 1e-5
        if is_elliptical:
            rx = max(1e-3, float(R1))
            ry = max(1e-3, float(R2))
            n_seg = adaptive_segments(max(rx, ry))
            angles = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
            outer_2d = np.column_stack([rx * np.cos(angles), ry * np.sin(angles)])
            min_outer = min(rx, ry)
            if 1e-4 < O < min_outer - 1e-4:
                n_in = adaptive_segments(O)
                ang_in = np.linspace(0.0, 2.0 * math.pi, n_in, endpoint=False)
                inner_2d = np.column_stack([O * np.cos(ang_in), O * np.sin(ang_in)])
                cs = m.CrossSection.even_odd([outer_2d, inner_2d])
            else:
                cs = m.CrossSection([outer_2d])
            return ManifoldShape(cs.extrude(H), recipe=("prim", "cylinder", (float(R), H, O, float(R1), float(R2))))

        rad = max(1e-3, float(R if R > 0.0 else (R1 or 1e-3)))
        n_seg = adaptive_segments(rad)
        if 1e-4 < O < rad - 1e-4:
            angles_out = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
            outer_2d = np.column_stack([rad * np.cos(angles_out), rad * np.sin(angles_out)])
            n_in = adaptive_segments(O)
            angles_in = np.linspace(0.0, 2.0 * math.pi, n_in, endpoint=False)
            inner_2d = np.column_stack([O * np.cos(angles_in), O * np.sin(angles_in)])
            cs = m.CrossSection.even_odd([outer_2d, inner_2d])
            return ManifoldShape(cs.extrude(H), recipe=("prim", "cylinder", (rad, H, O, 0.0, 0.0)))

        mf = m.Manifold.cylinder(H, rad, rad, n_seg, False)
        return ManifoldShape(mf, recipe=("prim", "cylinder", (rad, H, O, 0.0, 0.0)))

    def make_cone(self, R1: float, R2: float, H: float, E: float = 0.0) -> ManifoldShape:
        """Plant 3D CONE: base (0,0,0) radius R1, top (E,0,H) radius R2."""
        r1 = max(0.0, float(R1))
        r2 = max(0.0, float(R2))
        h = max(1e-3, float(H))
        e = float(E)
        if r1 < 1e-4 and r2 < 1e-4:
            r1 = 1e-3
        n_seg = adaptive_segments(max(r1, r2, 1e-3))

        if abs(e) <= 1e-4:
            mf = m.Manifold.cylinder(h, r1, r2, n_seg, False)
            return ManifoldShape(mf, recipe=("prim", "cone", (r1, r2, h, e)))

        # Eccentric cone/frustum via 2-section loft (matching OCC _make_native_eccentric_cone)
        rb = max(0.05, r1)
        rt = max(0.05, r2)
        angles = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
        cos_a, sin_a = np.cos(angles), np.sin(angles)
        bot = np.column_stack([rb * cos_a, rb * sin_a, np.zeros(n_seg)])
        top = np.column_stack([e + rt * cos_a, rt * sin_a, np.full(n_seg, h)])
        mf = loft_sections([bot, top], close_caps=True, align_phase=False)
        return ManifoldShape(mf, recipe=("prim", "cone", (r1, r2, h, e)))

    def make_torus(self, R1: float, R2: float) -> ManifoldShape:
        """Plant 3D TORUS centered at (0,0,0) in XY plane, Z axis of revolution."""
        r_maj = max(1e-3, float(R1))
        r_min = max(1e-3, float(R2))
        if r_maj <= r_min:
            r_maj = r_min + 1e-3

        n_maj = adaptive_segments(r_maj + r_min)
        n_min = adaptive_segments(r_min)

        phi = np.linspace(0.0, 2.0 * math.pi, n_maj, endpoint=False)
        theta = np.linspace(0.0, 2.0 * math.pi, n_min, endpoint=False)
        cos_p, sin_p = np.cos(phi), np.sin(phi)
        cos_t, sin_t = np.cos(theta), np.sin(theta)

        # Grid shape (n_maj, n_min, 3)
        rr = r_maj + r_min * cos_t[None, :]
        xs = rr * cos_p[:, None]
        ys = rr * sin_p[:, None]
        zs = np.broadcast_to(r_min * sin_t[None, :], (n_maj, n_min))
        verts = np.stack([xs, ys, zs], axis=-1).reshape(-1, 3)

        tris: List[Tuple[int, int, int]] = []
        for i in range(n_maj):
            inext = (i + 1) % n_maj
            row0 = i * n_min
            row1 = inext * n_min
            for j in range(n_min):
                jnext = (j + 1) % n_min
                tris.append((row0 + j, row1 + j, row1 + jnext))
                tris.append((row0 + j, row1 + jnext, row0 + jnext))

        return ManifoldShape(
            _manifold_from_mesh64(verts, np.asarray(tris, dtype=np.uint32)),
            recipe=("prim", "torus", (r_maj, r_min)),
        )

    def make_sphere(self, R: float) -> ManifoldShape:
        rad = max(1e-3, float(R))
        sh = self.make_sphere_segment(
            (0.0, 0.0, 0.0), rad, -0.5 * math.pi, 0.5 * math.pi, 2.0 * math.pi
        )
        return sh.set_recipe(("prim", "sphere", (rad,)))

    def make_halfsphere(self, R: float) -> ManifoldShape:
        rad = max(1e-3, float(R))
        sh = self.make_sphere_segment(
            (0.0, 0.0, 0.0), rad, 0.0, 0.5 * math.pi, 2.0 * math.pi
        )
        return sh.set_recipe(("prim", "halfsphere", (rad,)))

    def make_sphere_segment(
        self,
        center: Sequence[float],
        R: float,
        theta_min: float,
        theta_max: float,
        phi_sweep: float = 2.0 * math.pi,
        ref_radius: Optional[float] = None,
    ) -> ManifoldShape:
        """Parametric UV sphere / zone / wedge in float64 with exact pole & cap handling."""
        r = max(1e-3, float(R))
        r_seg = max(r, float(ref_radius)) if ref_radius is not None else r
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        tmin = max(-0.5 * math.pi, min(0.5 * math.pi, float(theta_min)))
        tmax = max(tmin + 1e-5, min(0.5 * math.pi, float(theta_max)))
        sweep = max(1e-3, min(2.0 * math.pi, float(phi_sweep)))
        full_phi = sweep >= 2.0 * math.pi - 1e-4

        n_phi_full = adaptive_segments(r_seg)
        n_phi = n_phi_full if full_phi else max(24, int(math.ceil(n_phi_full * sweep / (2.0 * math.pi))))
        lat_span = tmax - tmin
        n_lat = max(32, int(math.ceil(n_phi_full * (lat_span / math.pi))))

        # Ensure equator theta=0 is included as a ring when tmin < 0 < tmax for exact XY bbox
        thetas = np.linspace(tmin, tmax, n_lat + 1)
        if tmin < -1e-6 and tmax > 1e-6:
            idx_zero = int(np.argmin(np.abs(thetas)))
            thetas[idx_zero] = 0.0

        has_south_pole = abs(thetas[0] + 0.5 * math.pi) < 1e-5
        has_north_pole = abs(thetas[-1] - 0.5 * math.pi) < 1e-5

        if full_phi:
            phis = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
            cos_p, sin_p = np.cos(phis), np.sin(phis)
            ring_thetas = thetas[1 if has_south_pole else 0 : (len(thetas) - 1) if has_north_pole else len(thetas)]
            if len(ring_thetas) == 0:
                ring_thetas = np.array([0.5 * (tmin + tmax)], dtype=np.float64)

            verts_list: List[np.ndarray] = []
            for th in ring_thetas:
                rr = r * math.cos(th)
                zz = cz + r * math.sin(th)
                verts_list.append(np.column_stack([cx + rr * cos_p, cy + rr * sin_p, np.full(n_phi, zz)]))

            n_rings = len(ring_thetas)
            idx_south = n_rings * n_phi
            idx_north = idx_south + 1
            z_south = cz + r * math.sin(thetas[0])
            z_north = cz + r * math.sin(thetas[-1])
            verts_list.append(np.array([[cx, cy, z_south], [cx, cy, z_north]], dtype=np.float64))

            tris: List[Tuple[int, int, int]] = []
            for k in range(n_rings - 1):
                b0 = k * n_phi
                b1 = (k + 1) * n_phi
                for i in range(n_phi):
                    j = (i + 1) % n_phi
                    tris.append((b0 + i, b0 + j, b1 + j))
                    tris.append((b0 + i, b1 + j, b1 + i))

            # South cap / pole fan
            for i in range(n_phi):
                j = (i + 1) % n_phi
                tris.append((idx_south, j, i))
            # North cap / pole fan
            last_base = (n_rings - 1) * n_phi
            for i in range(n_phi):
                j = (i + 1) % n_phi
                tris.append((idx_north, last_base + i, last_base + j))

            verts = np.vstack(verts_list)
            return ManifoldShape(
                _manifold_from_mesh64(verts, np.asarray(tris, dtype=np.uint32)),
                recipe=("prim", "sphere_segment", ((cx, cy, cz), r, tmin, tmax, sweep)),
            )

        # Partial phi_sweep wedge: build by revolving a 2D meridian polygon in RZ via CrossSection.revolve
        # CrossSection.revolve revolves an XY polygon (X>=0, Y=Z) around Y-axis -> maps to Z-axis!
        # Let's build the exact meridian profile in (r >= 0, z) and revolve by sweep degrees.
        prof_pts: List[Tuple[float, float]] = []
        z0 = cz + r * math.sin(thetas[0])
        z1 = cz + r * math.sin(thetas[-1])
        if not has_south_pole:
            prof_pts.append((0.0, z0))
        for th in thetas:
            rr = max(0.0, r * math.cos(th))
            zz = cz + r * math.sin(th)
            prof_pts.append((rr, zz))
        if not has_north_pole:
            prof_pts.append((0.0, z1))
        cs = m.CrossSection([np.asarray(prof_pts, dtype=np.float64)])
        mf = cs.revolve(n_phi, math.degrees(sweep))
        if abs(cx) > 1e-12 or abs(cy) > 1e-12:
            mf = mf.translate([cx, cy, 0.0])
        return ManifoldShape(
            mf,
            recipe=("prim", "sphere_segment", ((cx, cy, cz), r, tmin, tmax, sweep)),
        )

    def make_ellipsoid_head(self, R: float, H: float) -> ManifoldShape:
        """Analytical quarter-ellipse revolved 360 deg: base Z=0 radius R, apex Z=H."""
        r = max(1e-3, float(R))
        h = max(1e-3, float(H))
        n_phi = adaptive_segments(r)
        n_lat = max(12, n_phi // 3)
        phis = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
        cos_p, sin_p = np.cos(phis), np.sin(phis)

        # t from 0 (equator z=0, rad=R) to pi/2 (apex z=H, rad=0)
        ts = np.linspace(0.0, 0.5 * math.pi, n_lat + 1)[:-1]
        verts_list: List[np.ndarray] = []
        for t in ts:
            rr = r * math.cos(t)
            zz = h * math.sin(t)
            verts_list.append(np.column_stack([rr * cos_p, rr * sin_p, np.full(n_phi, zz)]))

        n_rings = len(ts)
        idx_bot = n_rings * n_phi
        idx_top = idx_bot + 1
        verts_list.append(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, h]], dtype=np.float64))

        tris: List[Tuple[int, int, int]] = []
        for k in range(n_rings - 1):
            b0 = k * n_phi
            b1 = (k + 1) * n_phi
            for i in range(n_phi):
                j = (i + 1) % n_phi
                tris.append((b0 + i, b0 + j, b1 + j))
                tris.append((b0 + i, b1 + j, b1 + i))
        for i in range(n_phi):
            j = (i + 1) % n_phi
            tris.append((idx_bot, j, i))
            tris.append((idx_top, (n_rings - 1) * n_phi + i, (n_rings - 1) * n_phi + j))

        verts = np.vstack(verts_list)
        return ManifoldShape(
            _manifold_from_mesh64(verts, np.asarray(tris, dtype=np.uint32)),
            recipe=("prim", "ellipsoid_head", (r, h)),
        )

    def make_elbow(
        self,
        cx: float,
        cy: float,
        r_major: float,
        r_start: float,
        r_end: float,
        start_ang: float,
        angle_sweep_rad: float,
        n_seg: int = 0,
    ) -> ManifoldShape:
        """Smooth or mitered 3D pipe elbow (equal or reducing radius) via multi-section loft."""
        r_maj = max(1e-3, float(r_major))
        r0 = max(0.1, float(r_start))
        r1 = max(0.1, float(r_end))
        sweep = max(1e-4, float(angle_sweep_rad))

        if n_seg > 0:
            steps = max(2, int(n_seg))
        else:
            steps = max(24, int(math.ceil(adaptive_segments(r_maj + max(r0, r1)) * sweep / (2.0 * math.pi))))

        ring_segs = adaptive_segments(max(r0, r1))
        phi = np.linspace(0.0, 2.0 * math.pi, ring_segs, endpoint=False)
        cos_p, sin_p = np.cos(phi), np.sin(phi)

        vx_x, vx_y = math.cos(start_ang), math.sin(start_ang)
        vy_x, vy_y = -vx_y, vx_x  # vz=(0,0,1) => vy = vz x vx

        rings: List[np.ndarray] = []
        for i in range(steps + 1):
            t = i / float(steps)
            u = t * sweep
            ru = r0 + t * (r1 - r0)
            cu, su = math.cos(u), math.sin(u)
            rad_x = cu * vx_x + su * vy_x
            rad_y = cu * vx_y + su * vy_y

            c_x = cx + r_maj * rad_x
            c_y = cy + r_maj * rad_y
            xs = c_x + ru * cos_p * rad_x
            ys = c_y + ru * cos_p * rad_y
            zs = ru * sin_p
            rings.append(np.column_stack([xs, ys, zs]))

        mf = loft_sections(rings, close_caps=True, align_phase=False)
        return ManifoldShape(
            mf,
            recipe=("prim", "elbow", (float(cx), float(cy), float(r_major), float(r_start), float(r_end), float(start_ang), float(angle_sweep_rad), int(n_seg))),
        )

    def make_pyramid(self, L: float, W: float, H: float, HT: float = 0.0) -> ManifoldShape:
        """Exact 6-face rectangular frustum/pyramid along +Z [0, H]."""
        L = max(1e-3, float(L))
        W = max(1e-3, float(W))
        H = max(1e-3, float(H))
        HT = float(HT or 0.0)
        ratio = (HT - H) / HT if HT > H else 0.02

        hx0, hy0 = 0.5 * L, 0.5 * W
        hx1, hy1 = max(0.05, hx0 * ratio), max(0.05, hy0 * ratio)

        bot = np.array(
            [[-hx0, -hy0, 0.0], [hx0, -hy0, 0.0], [hx0, hy0, 0.0], [-hx0, hy0, 0.0]],
            dtype=np.float64,
        )
        top = np.array(
            [[-hx1, -hy1, H], [hx1, -hy1, H], [hx1, hy1, H], [-hx1, hy1, H]],
            dtype=np.float64,
        )
        mf = loft_sections([bot, top], close_caps=True, align_phase=False)
        return ManifoldShape(mf, recipe=("prim", "pyramid", (float(L), float(W), float(H), float(HT))))

    def make_roundrect(
        self, L: float, W: float, H: float, R2: float, E: float = 0.0
    ) -> ManifoldShape:
        """Smooth transition from LxW rectangle at Z=0 to circle R2 at (E, 0, H)."""
        L = max(1e-3, float(L))
        W = max(1e-3, float(W))
        H = max(1e-3, float(H))
        R2 = max(1e-3, float(R2))
        E = float(E or 0.0)

        n_seg = adaptive_segments(max(R2, 0.5 * max(L, W)))
        bot = _resample_rectangle_loop(0.5 * L, 0.5 * W, 0.0, n_seg)
        n_actual = len(bot)
        angles = np.linspace(0.0, 2.0 * math.pi, n_actual, endpoint=False)
        top = np.column_stack(
            [E + R2 * np.cos(angles), R2 * np.sin(angles), np.full(n_actual, H)]
        )
        mf = loft_sections([bot, top], close_caps=True, align_phase=True)
        return ManifoldShape(mf, recipe=("prim", "roundrect", (float(L), float(W), float(H), float(R2), float(E))))

    def extrude_polygon_z(
        self,
        outer_pts_xy: Sequence[Sequence[float]],
        length_z: float,
        inner_pts_xy: Optional[Sequence[Sequence[float]]] = None,
    ) -> ManifoldShape:
        """Extrude a 2D XY polygon (with optional hole) along +Z [0, length_z]."""
        h = max(1e-3, float(length_z))
        outer = np.asarray([[float(p[0]), float(p[1])] for p in outer_pts_xy], dtype=np.float64)
        if inner_pts_xy:
            inner = np.asarray([[float(p[0]), float(p[1])] for p in inner_pts_xy], dtype=np.float64)
            cs = m.CrossSection.even_odd([outer, inner])
        else:
            cs = m.CrossSection([outer])
        outer_t = tuple((float(pt[0]), float(pt[1])) for pt in outer_pts_xy)
        inner_t = tuple((float(pt[0]), float(pt[1])) for pt in inner_pts_xy) if inner_pts_xy else None
        return ManifoldShape(cs.extrude(h), recipe=("prim", "extrude_polygon_z", (outer_t, h, inner_t)))

    def make_hex_prism_x(
        self, across_flats: float, length_x: float, bore_r: float = 0.0
    ) -> ManifoldShape:
        """6-sided hexagonal prism along +X [0, length_x] with optional inner bore."""
        W = max(1e-3, float(across_flats))
        H = max(1e-3, float(length_x))
        circum_r = W / math.sqrt(3.0)
        angles = [math.radians(60.0 * k) for k in range(6)]
        outer = np.asarray(
            [[circum_r * math.cos(a), circum_r * math.sin(a)] for a in angles],
            dtype=np.float64,
        )
        if 1e-4 < bore_r < 0.48 * W:
            n_bore = adaptive_segments(bore_r)
            ang_b = np.linspace(0.0, 2.0 * math.pi, n_bore, endpoint=False)
            inner = np.column_stack([bore_r * np.cos(ang_b), bore_r * np.sin(ang_b)])
            cs = m.CrossSection.even_odd([outer, inner])
        else:
            cs = m.CrossSection([outer])
        # Extruded along +Z [0, H] in (u, v, z); permute (u, v, z) -> (z, u, v) = (x, y, z)
        # Determinant = +1 (proper rotation), preserving outward normals!
        mf_z = cs.extrude(H)
        perm = np.array(
            [
                [0.0, 0.0, 1.0, 0.0],
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )
        return ManifoldShape(mf_z.transform(perm), recipe=("prim", "hex_prism_x", (W, H, float(bore_r))))

    def make_cylinder_x(self, start_x: float, radius: float, length_x: float) -> ManifoldShape:
        """Circular cylinder along +X [start_x, start_x + length_x]."""
        rad = max(1e-3, float(radius))
        length = max(1e-3, float(length_x))
        n_seg = adaptive_segments(rad)
        mf_z = m.Manifold.cylinder(length, rad, rad, n_seg, False)
        perm = np.array(
            [
                [0.0, 0.0, 1.0, float(start_x)],
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )
        return ManifoldShape(mf_z.transform(perm), recipe=("prim", "cylinder_x", (float(start_x), rad, length)))

    def fuse(self, a: ManifoldShape, b: ManifoldShape) -> ManifoldShape:
        if a is None or a.IsNull():
            return b
        if b is None or b.IsNull():
            return a
        rec = ("op", "fuse", (a.recipe, b.recipe)) if (a.recipe is not None and b.recipe is not None) else None
        return ManifoldShape(a.manifold + b.manifold, recipe=rec)

    def fuse_many(self, base: ManifoldShape, tools: Sequence[ManifoldShape]) -> ManifoldShape:
        items = []
        valid_shapes = []
        if base is not None and not base.IsNull():
            items.append(base.manifold)
            valid_shapes.append(base)
        for t in tools:
            if t is not None and not t.IsNull():
                items.append(t.manifold)
                valid_shapes.append(t)
        if not items:
            return ManifoldShape(m.Manifold())
        if len(items) == 1:
            return ManifoldShape(items[0], recipe=valid_shapes[0].recipe)
        rec = None
        if all(sh.recipe is not None for sh in valid_shapes):
            rec = ("op", "fuse_many", (valid_shapes[0].recipe, tuple(sh.recipe for sh in valid_shapes[1:])))
        return ManifoldShape(m.Manifold.batch_boolean(items, m.OpType.Add), recipe=rec)

    @staticmethod
    def _is_degenerate_full_od_bore_cut(a_mf, b_mf, res_mf) -> bool:
        """Detect degenerate zero-wall-thickness full-OD coaxial bore subtractions.

        In Plant 3D scripts with ``OF=-1.0`` (wall thickness == 0) such as
        ``cpvk000000_n_n_n_n_`` op121, a comb-shaped coaxial bore drill ``b``
        with ``R_bore == R_neck`` slices open the entire port side of ``a``
        into a genus-0 open trough without creating any topological through-hole
        or window, wiping out >45% of ``a``'s volume and collapsing one flush
        port boundary by >20mm / >15% while leaving a perpendicular full-span
        axis intact.

        All 6 geometric + topological conditions must hold simultaneously so
        legitimate through-bores and intersecting window cuts — including
        ``cpv3032000_*`` (genus=2, 3-way hollow cylinder windows),
        ``cpvc/cpvd/cpve/cpvl`` (genus>=1, 3-way valves), ``cpns`` (genus=1,
        hollow collar bore), ``cpnl_w_*`` (external 45-deg saddle cuts),
        normal pipe bores (``O < R``), and flush half-box trims — are NEVER
        blocked:
          1. ``a``, ``b``, and ``res`` are non-empty solids.
          2. No new topological through-hole/window is created:
             ``res_mf.genus() <= a_mf.genus()`` (``cpvk`` has ``0 <= 0``;
             ``cpv3032000`` has ``2 > 0``; ``cpns``/pipes have ``1 > 0``).
          3. ``b`` is fully contained inside ``a`` (bbox containment +
             ``removed_vol / b_vol >= 0.99``) and wipes out ``>= 45%`` of ``a``.
          4. Exactly ONE flush boundary face collapses inward by
             ``>= max(1.0, 0.005 * a_span)``（网格无关：只要内缩明显超过包围盒离散
             噪声即算开口；multi-port 2-way/3-way valves
             collapse 2+ faces).
          5. On a perpendicular axis (distinct from the collapsed axis), ``b``
             spans 100% of ``a`` (both ends flush) and ``res`` preserves both
             ends flush.
          6. On the remaining third axis, ``b`` is strictly interior on both
             ends with ``b_span < 0.90 * a_span``.
        """
        if a_mf.is_empty() or b_mf.is_empty() or res_mf.is_empty():
            return False
        # Condition 2: legitimate through-bores / port windows increase genus
        # (fast check first; per-component check runs below only for rare hits)
        if res_mf.genus() > a_mf.genus():
            return False
        a_vol = float(a_mf.volume())
        b_vol = float(b_mf.volume())
        r_vol = float(res_mf.volume())
        if a_vol <= 1e-6 or b_vol <= 1e-6:
            return False
        removed = a_vol - r_vol
        if removed / b_vol < 0.99 or removed / a_vol < 0.45:
            return False
        a_bb = a_mf.bounding_box()
        b_bb = b_mf.bounding_box()
        r_bb = res_mf.bounding_box()
        a_spans = [a_bb[i + 3] - a_bb[i] for i in range(3)]
        b_spans = [b_bb[i + 3] - b_bb[i] for i in range(3)]
        max_span = max(a_spans)
        if max_span <= 1e-6:
            return False
        # 退化镗孔的刀具是「梳形/回转体」组合钻（R_bore==R_neck 零壁厚），其体积远
        # 小于自身包围盒（fill≈0.79）；而整块长方体刀具（fill≈1.0）切出的是刻意
        # 设计的开窗/开槽（复查反例 A：T 型凸台深槽），绝不允许被本守卫吞掉。
        b_span_vol = b_spans[0] * b_spans[1] * b_spans[2]
        if b_span_vol <= 1e-9 or b_vol / b_span_vol > 0.95:
            return False
        tol = max(1e-3, 1e-4 * max_span)
        # 包含判据（条件 3）用独立、网格无关的宽松容差：加密弦高公差后，镗孔工具的
        # 圆弧外缘会略微超出主体包围盒（如 cpvk axis1 溢出 ~0.05mm > 旧 tol 0.046mm），
        # 旧值把「基本被吃掉」误判为「不包含」而提前 return，令退化镗孔漏拦。真正的
        # 包含强度由上方 removed/b_vol>=0.99 保证；这里只放宽 bbox 粗筛，flush 对齐
        # 判别（条件 4/5/6）仍用窄 tol，不受影响。
        contain_tol = max(0.5, 0.01 * max_span)
        # Condition 3: b_bb inside a_bb
        for i in range(3):
            if b_bb[i] < a_bb[i] - contain_tol or b_bb[i + 3] > a_bb[i + 3] + contain_tol:
                return False
        # Condition 4: exactly one flush boundary collapses. 阈值改为「网格无关」：
        # 只要 res 在该轴向内缩明显超过包围盒离散噪声（tol）即算开口；旧值 max(20,15%) 依赖
        # 粗网格下端口塌陷量，加密后塌陷量变小（如 cpvk 由 41mm→5mm）会漏判，导致退化镗孔
        # 未被拦截。真正的误判防护由条件 2(genus 不增)+3(整段包含且移除≥45%)+5/6 共同兜底。
        collapsed_axes = []
        for i in range(3):
            thresh = max(1.0, 0.005 * a_spans[i])
            if abs(b_bb[i] - a_bb[i]) <= tol and (r_bb[i] - a_bb[i]) >= thresh:
                collapsed_axes.append(i)
            if abs(b_bb[i + 3] - a_bb[i + 3]) <= tol and (a_bb[i + 3] - r_bb[i + 3]) >= thresh:
                collapsed_axes.append(i)
        if len(collapsed_axes) != 1:
            return False
        col_axis = collapsed_axes[0]
        # Condition 5 & 6: among the other two axes, one is preserved full-span
        # and the other is strictly interior on both ends (<90% span)
        other_axes = [i for i in range(3) if i != col_axis]
        has_preserved_full_span = False
        has_strict_interior = False
        for i in other_axes:
            if (
                abs(b_bb[i] - a_bb[i]) <= tol
                and abs(b_bb[i + 3] - a_bb[i + 3]) <= tol
                and abs(r_bb[i] - a_bb[i]) <= tol
                and abs(r_bb[i + 3] - a_bb[i + 3]) <= tol
            ):
                has_preserved_full_span = True
            elif (
                a_spans[i] > tol
                and b_bb[i] > a_bb[i] + tol
                and b_bb[i + 3] < a_bb[i + 3] - tol
                and b_spans[i] < 0.90 * a_spans[i]
            ):
                has_strict_interior = True
        if not (has_preserved_full_span and has_strict_interior):
            return False
        # Per-component topological check (handles disconnected end flanges
        # where raw Manifold.genus() can be offset by component count):
        a_parts = a_mf.decompose()
        r_parts = res_mf.decompose()
        # 拆分片数本身不能否决：合法切分（如 cpns 空心箍被对称切成 2 个实心耳片）
        # 各片体积都实打实；退化全 OD 镗孔（cpvk）的布尔结果里含近零体积的退化
        # 碎片（1→[主体, ~0]），这正是本守卫要拦的病态标志。判定用「健康实心片数」
        # 而非「全部片健康」：单颗 <eps 的网格数值碎屑不得否决合法切分（复查反例 B），
        # eps 取纯相对比例避免误伤微小构件（复查反例 C，DN6 级对称切半）。
        r_vols = [float(p.volume()) for p in r_parts]
        degenerate_eps = max(1e-3, 1e-6 * a_vol)
        healthy_parts = sum(1 for v in r_vols if v > degenerate_eps)
        if healthy_parts > len(a_parts):
            return False
        if sum(p.genus() for p in r_parts) > sum(p.genus() for p in a_parts):
            return False
        return True

    def cut(self, a: ManifoldShape, b: ManifoldShape) -> ManifoldShape:
        if a is None or a.IsNull():
            return ManifoldShape(m.Manifold())
        if b is None or b.IsNull():
            return a
        res_mf = a.manifold - b.manifold
        if self._is_degenerate_full_od_bore_cut(a.manifold, b.manifold, res_mf):
            return a
        rec = ("op", "cut", (a.recipe, b.recipe)) if (a.recipe is not None and b.recipe is not None) else None
        return ManifoldShape(res_mf, recipe=rec)

    def common(self, a: ManifoldShape, b: ManifoldShape) -> ManifoldShape:
        if a is None or a.IsNull() or b is None or b.IsNull():
            return ManifoldShape(m.Manifold())
        rec = ("op", "common", (a.recipe, b.recipe)) if (a.recipe is not None and b.recipe is not None) else None
        return ManifoldShape(a.manifold ^ b.manifold, recipe=rec)

    def transform_matrix(self, shape: ManifoldShape, mat3x4: np.ndarray) -> ManifoldShape:
        if shape is None or shape.IsNull():
            return shape
        mat = np.ascontiguousarray(np.asarray(mat3x4, dtype=np.float64).reshape(3, 4))
        rec = ("op", "mat4", (shape.recipe, tuple(float(x) for x in mat.ravel()))) if shape.recipe is not None else None
        return ManifoldShape(shape.manifold.transform(mat), recipe=rec)

    def scale_xyz(self, shape: ManifoldShape, sx: float, sy: float, sz: float) -> ManifoldShape:
        if shape is None or shape.IsNull():
            return shape
        rec = ("op", "scaleXYZ", (shape.recipe, (float(sx), float(sy), float(sz)))) if shape.recipe is not None else None
        return ManifoldShape(shape.manifold.scale([float(sx), float(sy), float(sz)]), recipe=rec)

    def copy(self, shape: ManifoldShape) -> ManifoldShape:
        if shape is None:
            return ManifoldShape(m.Manifold())
        # Manifold objects are immutable value handles in manifold3d
        return ManifoldShape(shape.manifold, recipe=shape.recipe)

    def finalize_shape(self, shape: ManifoldShape) -> ManifoldShape:
        """Mirror ``ManifoldSession._merge_solids`` semantics for Manifold delivery.

        1. Decompose into connected components.
        2. Drop degenerate seed bodies (bounding-box diagonal < 1.0 mm) when real
           components exist — prevents 0.1 mm placeholder seeds from triggering
           floating-part warnings.
        3. Batch-union remaining components so touching faces merge cleanly.
        """
        if shape is None or shape.IsNull():
            return shape
        try:
            parts = shape.manifold.decompose()
            if len(parts) <= 1:
                return shape
            kept = []
            for p in parts:
                if p.is_empty():
                    continue
                x0, y0, z0, x1, y1, z1 = p.bounding_box()
                diag = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
                if diag < 1.0:
                    continue
                kept.append(p)
            if not kept:
                return shape
            rec = ("op", "finalize", (shape.recipe,)) if shape.recipe is not None else None
            if len(kept) == 1:
                return ManifoldShape(kept[0], recipe=rec)
            return ManifoldShape(m.Manifold.batch_boolean(kept, m.OpType.Add), recipe=rec)
        except Exception:
            return shape
