# -*- coding: utf-8 -*-
_HAS_OCC_MESHER = False
_OCC_MESHER_LOADED = False
BRepMesh_IncrementalMesh = TopExp_Explorer = TopAbs_FACE = None
BRep_Tool = TopLoc_Location = Bnd_Box = brepbndlib = None


def _ensure_occ_mesher():
    global _HAS_OCC_MESHER, _OCC_MESHER_LOADED
    global BRepMesh_IncrementalMesh, TopExp_Explorer, TopAbs_FACE
    global BRep_Tool, TopLoc_Location, Bnd_Box, brepbndlib
    if _OCC_MESHER_LOADED:
        return _HAS_OCC_MESHER
    _OCC_MESHER_LOADED = True
    try:
        from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh as _BM
        from OCC.Core.TopExp import TopExp_Explorer as _TE
        from OCC.Core.TopAbs import TopAbs_FACE as _TF
        from OCC.Core.BRep import BRep_Tool as _BT
        from OCC.Core.TopLoc import TopLoc_Location as _TL
        from OCC.Core.Bnd import Bnd_Box as _BB
        from OCC.Core.BRepBndLib import brepbndlib as _BBL
        BRepMesh_IncrementalMesh, TopExp_Explorer, TopAbs_FACE = _BM, _TE, _TF
        BRep_Tool, TopLoc_Location, Bnd_Box, brepbndlib = _BT, _TL, _BB, _BBL
        _HAS_OCC_MESHER = True
    except ImportError:
        _HAS_OCC_MESHER = False
    return _HAS_OCC_MESHER

from ..core.geometry_backend import is_manifold_shape


def extract_mesh_and_bounds(shapes, deflection=0.8):
    """对实体 Shape 列表进行网格化并提取面片与三维包围盒。
    
    返回: (triangles, (xmin, ymin, zmin, xmax, ymax, zmax))
    """
    all_triangles = []
    total_box = Bnd_Box() if (any(not is_manifold_shape(s) for s in shapes) and _ensure_occ_mesher()) else None
    mf_bounds = None

    for s in shapes:
        shape = s.shape if hasattr(s, 'shape') else s
        if shape is None or shape.IsNull():
            continue

        if is_manifold_shape(shape):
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
            continue

        # 1. 计算三维包围盒
        brepbndlib.Add(shape, total_box)

        # 2. 局部增量网格剖分
        BRepMesh_IncrementalMesh(shape, deflection)
        exp = TopExp_Explorer(shape, TopAbs_FACE)
        while exp.More():
            face = exp.Current()
            loc = TopLoc_Location()
            triangulation = BRep_Tool.Triangulation(face, loc)
            if triangulation:
                trsf = loc.Transformation()
                nb_nodes = triangulation.NbNodes()
                nodes = [triangulation.Node(i).Transformed(trsf) for i in range(1, nb_nodes + 1)]
                nb_triangles = triangulation.NbTriangles()
                for i in range(1, nb_triangles + 1):
                    t = triangulation.Triangle(i)
                    n1, n2, n3 = t.Get()
                    p1 = (nodes[n1 - 1].X(), nodes[n1 - 1].Y(), nodes[n1 - 1].Z())
                    p2 = (nodes[n2 - 1].X(), nodes[n2 - 1].Y(), nodes[n2 - 1].Z())
                    p3 = (nodes[n3 - 1].X(), nodes[n3 - 1].Y(), nodes[n3 - 1].Z())
                    all_triangles.append([p1, p2, p3])
            exp.Next()

    occ_has_box = total_box is not None and not total_box.IsVoid()
    if occ_has_box and mf_bounds is not None:
        ob = total_box.Get()
        bounds = (
            min(ob[0], mf_bounds[0]), min(ob[1], mf_bounds[1]), min(ob[2], mf_bounds[2]),
            max(ob[3], mf_bounds[3]), max(ob[4], mf_bounds[4]), max(ob[5], mf_bounds[5]),
        )
    elif occ_has_box:
        bounds = total_box.Get()
    elif mf_bounds is not None:
        bounds = tuple(mf_bounds)
    else:
        bounds = (-50.0, -50.0, -50.0, 50.0, 50.0, 50.0)

    return all_triangles, bounds
