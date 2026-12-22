# -*- coding: utf-8 -*-
"""Mesh & bounding-box extraction for ManifoldShape solids."""

from ..core.geometry_backend import is_manifold_shape


def extract_mesh_and_bounds(shapes, deflection=0.8):
    """对 Manifold 实体列表提取三角面片与三维包围盒。

    返回: (triangles, (xmin, ymin, zmin, xmax, ymax, zmax))
    """
    all_triangles = []
    mf_bounds = None

    for s in shapes:
        shape = s.shape if hasattr(s, "shape") else s
        if shape is None or (hasattr(shape, "IsNull") and shape.IsNull()):
            continue
        if not is_manifold_shape(shape):
            continue

        bb = shape.bounding_box()
        if bb is not None:
            if mf_bounds is None:
                mf_bounds = list(bb)
            else:
                mf_bounds[0] = min(mf_bounds[0], bb[0])
                mf_bounds[1] = min(mf_bounds[1], bb[1])
                mf_bounds[2] = min(mf_bounds[2], bb[2])
                mf_bounds[3] = max(mf_bounds[3], bb[3])
                mf_bounds[4] = max(mf_bounds[4], bb[4])
                mf_bounds[5] = max(mf_bounds[5], bb[5])

        verts, tris = shape.to_mesh_arrays()
        for i0, i1, i2 in tris:
            p1 = (float(verts[i0, 0]), float(verts[i0, 1]), float(verts[i0, 2]))
            p2 = (float(verts[i1, 0]), float(verts[i1, 1]), float(verts[i1, 2]))
            p3 = (float(verts[i2, 0]), float(verts[i2, 1]), float(verts[i2, 2]))
            all_triangles.append([p1, p2, p3])

    bounds = tuple(mf_bounds) if mf_bounds is not None else (-50.0, -50.0, -50.0, 50.0, 50.0, 50.0)
    return all_triangles, bounds
