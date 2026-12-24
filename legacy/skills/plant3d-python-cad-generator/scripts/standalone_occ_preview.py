# -*- coding: utf-8 -*-
"""自包含 OpenCASCADE 预览：真实 B-Rep 建模 + 白底灰面黑边等轴测出图。

优先级：`plant3d_occ` → `cadquery-ocp (OCP)`。
没有 `plant3d_occ` 时，本脚本用内置迷你 Plant 3D 会话执行目标脚本的常用原语
（BOX / CYLINDER / CONE / TORUS / HALFSPHERE / ARC3D / ARC3D2 / PYRAMID），
仍然走真实 OpenCASCADE 布尔与网格，不会降级为手绘示意图。

用法：
    python standalone_occ_preview.py <脚本.py> --out-dir out/
    python standalone_occ_preview.py <脚本.py> --size 640 --no-csv --json
"""

import argparse
import csv
import inspect
import json
import math
import os
import sys


def _bootstrap_paths(script_path=None):
    """把当前目录、脚本所在目录及其祖先加入 sys.path，便于找到 plant3d_occ。"""
    candidates = [os.getcwd()]
    if script_path:
        candidates.append(os.path.dirname(os.path.abspath(script_path)))
    current = os.path.abspath(os.path.dirname(__file__))
    for _ in range(6):
        candidates.append(current)
        current = os.path.dirname(current)
    for path in candidates:
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _detect_backend():
    try:
        import plant3d_occ  # noqa: F401
        plant3d_occ.ensure_backend()
        return "plant3d_occ"
    except Exception:
        pass
    try:
        import OCP.BRepPrimAPI  # noqa: F401
        return "OCP"
    except Exception:
        return None


def _occ_import(name, *symbols):
    """按 cadquery-ocp (OCP) 命名导入模块或符号。"""
    mod_name = "OCP.%s" % name
    module = __import__(mod_name, fromlist=list(symbols) or ["*"])
    if not symbols:
        return module
    return tuple(getattr(module, sym) for sym in symbols)


class _Body(object):
    def __init__(self, session, shape, params=None):
        self.session = session
        self.shape = shape
        self.params = params or {}
        self._erased = False

    def _transform(self, trsf):
        transform = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Transform")[0]
        self.shape = transform(self.shape, trsf, True).Shape()
        return self

    def _rotate(self, axis, angle):
        trsf_class, ax1_class, pnt_class, dir_class = _occ_import(
            "gp", "gp_Trsf", "gp_Ax1", "gp_Pnt", "gp_Dir")
        trsf = trsf_class()
        trsf.SetRotation(ax1_class(pnt_class(0.0, 0.0, 0.0), dir_class(*axis)), math.radians(angle))
        return self._transform(trsf)

    def rotateX(self, angle):
        return self._rotate((1.0, 0.0, 0.0), angle)

    def rotateY(self, angle):
        return self._rotate((0.0, 1.0, 0.0), angle)

    def rotateZ(self, angle):
        return self._rotate((0.0, 0.0, 1.0), angle)

    def translate(self, vec):
        trsf_class, vec_class = _occ_import("gp", "gp_Trsf", "gp_Vec")
        trsf = trsf_class()
        trsf.SetTranslation(vec_class(float(vec[0]), float(vec[1]), float(vec[2])))
        return self._transform(trsf)

    def scale(self, factor):
        trsf_class, pnt_class = _occ_import("gp", "gp_Trsf", "gp_Pnt")
        trsf = trsf_class()
        trsf.SetScale(pnt_class(0.0, 0.0, 0.0), float(factor))
        return self._transform(trsf)

    def clone(self):
        copy_class = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Copy")[0]
        return _Body(self.session, copy_class(self.shape).Shape(), dict(self.params))

    def _boolean(self, other, op_name):
        fuse, cut, common = _occ_import(
            "BRepAlgoAPI", "BRepAlgoAPI_Fuse", "BRepAlgoAPI_Cut", "BRepAlgoAPI_Common")
        op = {"fuse": fuse, "cut": cut, "common": common}[op_name](self.shape, other.shape)
        if hasattr(op, "Build"):
            op.Build()
        if not hasattr(op, "IsDone") or op.IsDone():
            self.shape = op.Shape()
        return self

    def uniteWith(self, other):
        return self._boolean(other, "fuse")

    def subtractFrom(self, other):
        return self._boolean(other, "cut")

    def intersectWith(self, other):
        return self._boolean(other, "common")

    def erase(self):
        self._erased = True

    def parameters(self):
        return dict(self.params)


class _MiniSession(object):
    """只实现离线出图需要的 Plant 3D 常用原语与端口/握点接口。"""

    def __init__(self):
        self.solids = []
        self.ports = []
        self.grips = []

    def addPoint(self, *args, **kwargs):
        if args:
            self.ports.append((args[0], args[1] if len(args) > 1 else None))

    def setPoint(self, point, normal=None):
        self.ports.append((point, normal))

    def setLinearDimension(self, name, p1, p2):
        self.grips.append({"name": name, "pt1": p1, "pt2": p2})

    def _keep(self, body):
        self.solids.append(body)
        return body

    def BOX(self, s=None, L=100.0, W=100.0, H=100.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_box = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeBox")[0]
        L = max(1e-3, float(L or 1e-3))
        W = max(1e-3, float(W or 1e-3))
        H = max(1e-3, float(H or 1e-3))
        p1 = pnt_class(-H / 2.0, -L / 2.0, -W / 2.0)
        p2 = pnt_class(H / 2.0, L / 2.0, W / 2.0)
        return self._keep(_Body(self, make_box(p1, p2).Shape(), {"L": L, "W": W, "H": H}))

    def CYLINDER(self, s=None, R=0.0, H=0.0, O=0.0, R1=0.0, R2=0.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cyl, make_cone = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder", "BRepPrimAPI_MakeCone")
        R = max(1e-3, float(R or R1 or 1e-3))
        H = max(1e-3, float(H or 1e-3))
        O = float(O or 0.0)
        axis = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0))
        if R1 > 0.0 and R2 > 0.0 and abs(R1 - R2) > 1e-4:
            shape = make_cone(axis, float(R1), float(R2), H).Shape()
        else:
            shape = make_cyl(axis, R, H).Shape()
        if 1e-4 < O < R - 1e-4:
            inner_axis = ax2(pnt(0.0, 0.0, -0.5), direction(0.0, 0.0, 1.0))
            shape = self._cut(shape, make_cyl(inner_axis, O, H + 1.0).Shape())
        return self._keep(_Body(self, shape, {"R": R, "H": H, "O": O}))

    def CONE(self, s=None, R1=50.0, R2=25.0, H=100.0, E=0.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cone, make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCone", "BRepPrimAPI_MakeCylinder")
        R1 = max(1e-4, float(R1 or 1e-4))
        R2 = max(0.0, float(R2 or 0.0))
        H = max(1e-3, float(H or 1e-3))
        axis = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0))
        shape = make_cyl(axis, R1, H).Shape() if abs(R1 - R2) < 1e-4 else make_cone(axis, R1, R2, H).Shape()
        return self._keep(_Body(self, shape, {"R1": R1, "R2": R2, "H": H}))

    def TORUS(self, s=None, R1=100.0, R2=15.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_torus = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeTorus")[0]
        R1 = max(1e-3, float(R1 or 1e-3))
        R2 = max(1e-3, float(R2 or 1e-3))
        if R1 <= R2:
            R1 = R2 + 1e-3
        shape = make_torus(ax2(pnt(0, 0, 0), direction(0, 0, 1)), R1, R2).Shape()
        return self._keep(_Body(self, shape, {"R1": R1, "R2": R2}))

    def HALFSPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 1e-3))
        shape = make_sphere(pnt_class(0, 0, 0), R, 0.0, math.pi / 2.0).Shape()
        return self._keep(_Body(self, shape, {"R": R}))

    def SPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 1e-3))
        return self._keep(_Body(self, make_sphere(pnt_class(0, 0, 0), R).Shape(), {"R": R}))

    def ARC3D(self, s=None, D=25.0, R=100.0, A=90.0, **kw):
        return self._elbow(float(D), float(R), float(A))

    def ARC3D2(self, s=None, D=25.0, D2=0.0, R=100.0, A=90.0, **kw):
        return self._elbow(float(D), float(R), float(A))

    def PYRAMID(self, s=None, L=100.0, W=100.0, H=100.0, HT=0.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_box = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeBox")[0]
        L, W, H = max(1e-3, float(L)), max(1e-3, float(W)), max(1e-3, float(H))
        shape = make_box(pnt_class(-L / 2, -W / 2, 0.0), pnt_class(L / 2, W / 2, H)).Shape()
        return self._keep(_Body(self, shape, {"L": L, "W": W, "H": H}))

    def _cut(self, outer, inner):
        cut_class = _occ_import("BRepAlgoAPI", "BRepAlgoAPI_Cut")[0]
        op = cut_class(outer, inner)
        op.Build()
        return op.Shape() if (not hasattr(op, "IsDone") or op.IsDone()) else outer

    def _elbow(self, radius, bend_radius, angle):
        ax2, pnt, direction, ax1, trsf_class = _occ_import(
            "gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Ax1", "gp_Trsf")
        make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder")[0]
        fuse = _occ_import("BRepAlgoAPI", "BRepAlgoAPI_Fuse")[0]
        transform = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Transform")[0]
        steps = max(2, int(abs(angle) / 6.0))
        seg_len = math.radians(abs(angle)) * bend_radius / steps * 1.6
        shape = None
        for index in range(steps):
            theta = math.radians(abs(angle)) * (index + 0.5) / steps
            axis = ax2(pnt(bend_radius, 0.0, 0.0), direction(0.0, 0.0, 1.0))
            seg = make_cyl(axis, radius, seg_len).Shape()
            trsf = trsf_class()
            trsf.SetRotation(ax1(pnt(0.0, 0.0, 0.0), direction(0.0, 1.0, 0.0)), -theta)
            seg = transform(seg, trsf, True).Shape()
            if shape is None:
                shape = seg
            else:
                op = fuse(shape, seg)
                op.Build()
                if not hasattr(op, "IsDone") or op.IsDone():
                    shape = op.Shape()
        return self._keep(_Body(self, shape, {"D": radius, "R": bend_radius})).rotateX(-90.0)


def _decorator(*_args, **_kwargs):
    def wrap(func):
        func._plant3d_entry = True
        return func
    return wrap


def _install_standalone_mocks(session):
    import types
    prim_mod = types.ModuleType("varmain.primitiv")
    for name in ("BOX", "CYLINDER", "CONE", "TORUS", "HALFSPHERE", "SPHERE",
                 "ARC3D", "ARC3D2", "PYRAMID"):
        setattr(prim_mod, name, getattr(session, name))
    cust_mod = types.ModuleType("varmain.custom")
    cust_mod.activate = _decorator
    cust_mod.group = _decorator
    cust_mod.param = _decorator
    cust_mod.enum = _decorator
    for const in ("LENGTH", "LENGTH0", "INT", "INT0", "STRING", "REAL", "ANGLE", "ENUM"):
        setattr(cust_mod, const, const)
    vb_mod = types.ModuleType("varmain.var_basic")
    vb_mod.defaultPipeLength = 100.0
    vb_mod.getInsideDiameter = lambda D=0.0, OF=-1.0, **kw: max(0.0, float(D) - 2.0 * float(OF)) if float(OF) > 0 else 0.0
    vb_mod.testacpscript = lambda *a, **k: None
    var_pkg = types.ModuleType("varmain")
    var_pkg.__path__ = []
    var_pkg.primitiv = prim_mod
    var_pkg.custom = cust_mod
    var_pkg.var_basic = vb_mod
    aqa_math = types.ModuleType("aqa.math")
    for attr in dir(math):
        if not attr.startswith("_"):
            setattr(aqa_math, attr, getattr(math, attr))
    aqa_math.asRadiants = math.radians
    aqa_math.asDegrees = math.degrees
    aqa_pkg = types.ModuleType("aqa")
    aqa_pkg.__path__ = []
    aqa_pkg.math = aqa_math
    sys.modules["varmain"] = var_pkg
    sys.modules["varmain.primitiv"] = prim_mod
    sys.modules["varmain.custom"] = cust_mod
    sys.modules["varmain.var_basic"] = vb_mod
    sys.modules["aqa"] = aqa_pkg
    sys.modules["aqa.math"] = aqa_math


def _exec_script(script_path, session):
    _install_standalone_mocks(session)
    with open(script_path, "r", encoding="utf-8", errors="ignore") as handle:
        source = handle.read()
    globals_dict = {
        "__name__": "__plant3d_standalone__",
        "__file__": script_path,
        "s": session,
        "BOX": session.BOX, "CYLINDER": session.CYLINDER, "CONE": session.CONE,
        "TORUS": session.TORUS, "HALFSPHERE": session.HALFSPHERE, "SPHERE": session.SPHERE,
        "ARC3D": session.ARC3D, "ARC3D2": session.ARC3D2, "PYRAMID": session.PYRAMID,
        "activate": _decorator, "group": _decorator, "param": _decorator, "enum": _decorator,
        "LENGTH": "LENGTH", "LENGTH0": "LENGTH0", "INT": "INT", "INT0": "INT0",
        "STRING": "STRING", "REAL": "REAL", "ANGLE": "ANGLE", "ENUM": "ENUM",
        "__builtins__": __builtins__,
    }
    exec(compile(source, script_path, "exec"), globals_dict)
    stem = os.path.splitext(os.path.basename(script_path))[0].lower()
    candidates = [obj for obj in globals_dict.values()
                  if inspect.isfunction(obj) and getattr(obj, "_plant3d_entry", False)]
    for func in candidates:
        if func.__name__.lower() == stem:
            return func, globals_dict
    return (candidates[0] if candidates else None), globals_dict


def _validate(shapes):
    analyzer = _occ_import("BRepCheck", "BRepCheck_Analyzer")[0]
    bnd_box = _occ_import("Bnd", "Bnd_Box")[0]
    bnd_lib_cls = _occ_import("BRepBndLib", "BRepBndLib")[0]
    boxes = []
    all_valid = True
    for shape in shapes:
        if shape is None or (hasattr(shape, "IsNull") and shape.IsNull()):
            continue
        if not analyzer(shape).IsValid():
            all_valid = False
        box = bnd_box()
        try:
            bnd_lib_cls.AddOptimal_s(shape, box, False, False)
        except (AttributeError, TypeError):
            bnd_lib_cls.Add_s(shape, box, False)
        if not box.IsVoid():
            boxes.append((
                box.GetXMin(), box.GetYMin(), box.GetZMin(),
                box.GetXMax(), box.GetYMax(), box.GetZMax(),
            ))
    dangling = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            gap = max(a[0] - b[3], b[0] - a[3], a[1] - b[4], b[1] - a[4], a[2] - b[5], b[2] - a[5])
            if gap > 2.0:
                dangling.append([i, j, round(gap, 3)])
    return {"valid": all_valid, "solid_count": len(boxes), "dangling": dangling,
            "bbox": boxes[0] if boxes else None}


def _triangles(shape):
    mesh_class = _occ_import("BRepMesh", "BRepMesh_IncrementalMesh")[0]
    bnd_tool = _occ_import("BRep", "BRep_Tool")[0]
    explorer_class = _occ_import("TopExp", "TopExp_Explorer")[0]
    face_type, edge_type = _occ_import("TopAbs", "TopAbs_FACE", "TopAbs_EDGE")
    topods_cls = _occ_import("TopoDS", "TopoDS")[0]
    curve_class = _occ_import("BRepAdaptor", "BRepAdaptor_Curve")[0]
    location_class = _occ_import("TopLoc", "TopLoc_Location")[0]
    mesh_class(shape, 0.2, False, 0.35, True)
    tris = []
    edges = []
    explorer = explorer_class(shape, face_type)
    while explorer.More():
        face = topods_cls.Face(explorer.Current())
        try:
            location = location_class()
            triangulation = bnd_tool.Triangulation_s(face, location)
            if triangulation is not None:
                transform = location.Transformation()
                nodes = []
                for k in range(1, triangulation.NbNodes() + 1):
                    node = triangulation.Node(k)
                    node = node.Transformed(transform) if hasattr(node, "Transformed") else node
                    nodes.append((node.X(), node.Y(), node.Z()))
                for k in range(1, triangulation.NbTriangles() + 1):
                    a, b, c = triangulation.Triangle(k).Get()
                    tris.append((nodes[a - 1], nodes[b - 1], nodes[c - 1]))
        except Exception:
            pass
        explorer.Next()
    explorer = explorer_class(shape, edge_type)
    while explorer.More():
        try:
            curve = curve_class(topods_cls.Edge(explorer.Current()))
            first, last = curve.FirstParameter(), curve.LastParameter()
            points = []
            for k in range(9):
                point = curve.Value(first + (last - first) * k / 8.0)
                points.append((point.X(), point.Y(), point.Z()))
            edges.append(points)
        except Exception:
            pass
        explorer.Next()
    return tris, edges



AXIS_GIZMO_COLORS = {
    "X": (214, 69, 69),   # #d64545
    "Y": (58, 157, 58),   # #3a9d3a
    "Z": (58, 111, 214),  # #3a6fd6
}


def _load_gizmo_font(size):
    from PIL import ImageFont
    windir = os.environ.get("WINDIR", r"C:\Windows")
    win_fonts = os.path.join(windir, "Fonts")
    candidates = [
        os.path.join(win_fonts, "msyhbd.ttc"),
        os.path.join(win_fonts, "arialbd.ttf"),
        os.path.join(win_fonts, "segoeuib.ttf"),
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def draw_axis_gizmo(image, project_fn, size_px=None, margin_frac=0.10, len_frac=0.16):
    """在图像左下角叠加与 `project_fn` 投影完全一致的 XYZ 坐标轴指示器。"""
    from PIL import Image, ImageDraw
    if image is None:
        return image
    w, h = image.size
    if w < 16 or h < 16:
        return image.copy()

    S = int(size_px) if size_px is not None else min(w, h)
    show_labels = S >= 120

    if show_labels:
        arm_len = max(12.0, S * float(len_frac) * 0.44)
        head_len = max(4.2, arm_len * 0.28)
        head_hw = max(2.0, head_len * 0.42)
        shaft_w = max(1.4, arm_len * 0.072)
        halo_w = max(1.2, shaft_w * 0.90)
        font_size = max(10, int(round(arm_len * 0.30)))
        label_gap = max(5.0, font_size * 0.62)
    else:
        arm_len = max(5.5, S * float(len_frac) * 0.62)
        head_len = max(2.6, arm_len * 0.44)
        head_hw = max(1.4, head_len * 0.46)
        shaft_w = max(1.0, S * 0.025)
        halo_w = 1.0
        font_size = 0
        label_gap = 0.0

    p0 = project_fn((0.0, 0.0, 0.0))
    world_axes = (
        ("X", (1.0, 0.0, 0.0), AXIS_GIZMO_COLORS["X"]),
        ("Y", (0.0, 1.0, 0.0), AXIS_GIZMO_COLORS["Y"]),
        ("Z", (0.0, 0.0, 1.0), AXIS_GIZMO_COLORS["Z"]),
    )

    items = []
    min_x_off = 0.0
    max_x_off = 0.0
    min_y_off = 0.0
    max_y_off = 0.0
    pad_tip = (label_gap + font_size * 0.58) if show_labels else (head_hw + halo_w + 0.8)

    for label, axis_pt, color in world_axes:
        pa = project_fn(axis_pt)
        sx = float(pa[0] - p0[0])
        sy = float(pa[1] - p0[1])
        dx = sx * arm_len
        dy = -sy * arm_len  # 与 to_pixel 的 y 翻转完全一致
        seg_len = math.hypot(dx, dy)
        ux = dx / seg_len if seg_len > 1e-6 else 0.0
        uy = dy / seg_len if seg_len > 1e-6 else 0.0
        depth = float(axis_pt[0] + axis_pt[1] + axis_pt[2])
        items.append({
            "label": label,
            "color": color,
            "dx": dx,
            "dy": dy,
            "ux": ux,
            "uy": uy,
            "seg_len": seg_len,
            "depth": depth,
        })
        if seg_len > 1e-6:
            ex = dx + ux * pad_tip
            ey = dy + uy * pad_tip
            min_x_off = min(min_x_off, dx, ex)
            max_x_off = max(max_x_off, dx, ex)
            min_y_off = min(min_y_off, dy, ey)
            max_y_off = max(max_y_off, dy, ey)

    ox = S * float(margin_frac)
    oy = h - S * float(margin_frac)
    edge_pad = max(2.0, S * 0.018)
    if ox + min_x_off < edge_pad:
        ox = edge_pad - min_x_off
    if oy + max_y_off > h - edge_pad:
        oy = (h - edge_pad) - max_y_off
    if oy + min_y_off < edge_pad:
        oy = edge_pad - min_y_off
    if ox + max_x_off > w - edge_pad:
        ox = (w - edge_pad) - max_x_off

    items.sort(key=lambda it: it["depth"])

    ss = 2 if S >= 100 else 1
    roi_pad = int(math.ceil(halo_w + head_hw + font_size + 6))
    x0 = max(0, int(math.floor(ox + min_x_off)) - roi_pad)
    y0 = max(0, int(math.floor(oy + min_y_off)) - roi_pad)
    x1 = min(w, int(math.ceil(ox + max_x_off)) + roi_pad)
    y1 = min(h, int(math.ceil(oy + max_y_off)) + roi_pad)
    roi_w = max(1, x1 - x0)
    roi_h = max(1, y1 - y0)

    overlay = Image.new("RGBA", (roi_w * ss, roi_h * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    lox = (ox - x0) * ss
    loy = (oy - y0) * ss
    halo_rgba = (255, 255, 255, 238)

    def _arrow_poly(tx, ty, ux, uy, hl, hw, inflate=0.0):
        px, py = -uy, ux
        tip = (tx + ux * inflate, ty + uy * inflate)
        bx = tx - ux * (hl + inflate * 0.5)
        by = ty - uy * (hl + inflate * 0.5)
        left = (bx + px * (hw + inflate), by + py * (hw + inflate))
        right = (bx - px * (hw + inflate), by - py * (hw + inflate))
        return [tip, left, right]

    halo_shaft_w = max(2, int(round((shaft_w + 2.0 * halo_w) * ss)))
    hub_halo_r = (shaft_w * 0.75 + halo_w) * ss
    draw.ellipse(
        [lox - hub_halo_r, loy - hub_halo_r, lox + hub_halo_r, loy + hub_halo_r],
        fill=halo_rgba,
    )
    for it in items:
        seg_s = it["seg_len"] * ss
        if seg_s < 1.5 * ss:
            continue
        ux, uy = it["ux"], it["uy"]
        tx = lox + it["dx"] * ss
        ty = loy + it["dy"] * ss
        hl = min(head_len * ss, seg_s * 0.65)
        hw = head_hw * ss
        sx_end = tx - ux * (hl * 0.60)
        sy_end = ty - uy * (hl * 0.60)
        draw.line([(lox, loy), (sx_end, sy_end)], fill=halo_rgba, width=halo_shaft_w)
        draw.polygon(_arrow_poly(tx, ty, ux, uy, hl, hw, inflate=halo_w * ss), fill=halo_rgba)

    line_w = max(1, int(round(shaft_w * ss)))
    for it in items:
        col_rgba = (*it["color"], 255)
        seg_s = it["seg_len"] * ss
        if seg_s < 1.5 * ss:
            dot_r = max(1.5, shaft_w * 0.9) * ss
            draw.ellipse([lox - dot_r, loy - dot_r, lox + dot_r, loy + dot_r], fill=col_rgba)
            continue
        ux, uy = it["ux"], it["uy"]
        tx = lox + it["dx"] * ss
        ty = loy + it["dy"] * ss
        hl = min(head_len * ss, seg_s * 0.65)
        hw = head_hw * ss
        sx_end = tx - ux * (hl * 0.65)
        sy_end = ty - uy * (hl * 0.65)
        draw.line([(lox, loy), (sx_end, sy_end)], fill=col_rgba, width=line_w)
        draw.polygon(_arrow_poly(tx, ty, ux, uy, hl, hw, inflate=0.0), fill=col_rgba)

    hub_r = max(1.0, shaft_w * 0.62) * ss
    draw.ellipse([lox - hub_r, loy - hub_r, lox + hub_r, loy + hub_r], fill=(55, 65, 81, 255))

    if show_labels:
        font = _load_gizmo_font(font_size * ss)
        stroke_w = max(1, int(round(halo_w * ss)))
        for it in items:
            if it["seg_len"] < 1.5:
                continue
            ux, uy = it["ux"], it["uy"]
            lx = lox + (it["dx"] + ux * label_gap) * ss
            ly = loy + (it["dy"] + uy * label_gap) * ss
            col_rgba = (*it["color"], 255)
            try:
                draw.text(
                    (lx, ly),
                    it["label"],
                    font=font,
                    fill=col_rgba,
                    anchor="mm",
                    stroke_width=stroke_w,
                    stroke_fill=halo_rgba,
                )
            except Exception:
                draw.text((lx - font_size * ss * 0.3, ly - font_size * ss * 0.5), it["label"], font=font, fill=col_rgba)

    if ss > 1:
        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        overlay = overlay.resize((roi_w, roi_h), resample)

    orig_mode = image.mode
    out = image.convert("RGBA")
    out.alpha_composite(overlay, dest=(x0, y0))
    return out.convert(orig_mode) if orig_mode != "RGBA" else out


def _render_png(shapes, path, size, edge_rgb=(20, 24, 30), face_rgb=(176, 184, 194)):
    from PIL import Image, ImageDraw
    tris, edges = [], []
    for shape in shapes:
        t, e = _triangles(shape)
        tris.extend(t)
        edges.extend(e)
    if not tris:
        raise RuntimeError("没有可渲染的三角网格")

    def project(point):
        x, y, z = point
        return ((x - y) * math.cos(math.radians(30.0)),
                (x + y) * math.sin(math.radians(30.0)) - z)

    projected = [project(point) for tri in tris for point in tri]
    xs = [p[0] for p in projected]
    ys = [p[1] for p in projected]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    span = max(max_x - min_x, max_y - min_y) or 1.0
    scale = size * 0.82 / span
    center_x, center_y = (min_x + max_x) / 2.0, (min_y + max_y) / 2.0

    def to_pixel(point):
        sx, sy = project(point)
        return (size / 2.0 + (sx - center_x) * scale,
                size / 2.0 - (sy - center_y) * scale)

    image = Image.new("RGB", (size, size), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    light = (-0.35, -0.45, 0.82)
    order = []
    for tri in tris:
        p0, p1, p2 = tri
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        shade = abs((nx * light[0] + ny * light[1] + nz * light[2]) / norm)
        color = tuple(int(c * (0.55 + 0.45 * shade)) for c in face_rgb)
        depth = sum(point[0] + point[1] + point[2] for point in tri) / 3.0
        order.append((depth, [to_pixel(point) for point in tri], color))
    order.sort(key=lambda item: item[0])
    for _depth, polygon, color in order:
        draw.polygon(polygon, fill=color)
    for points in edges:
        draw.line([to_pixel(point) for point in points], fill=edge_rgb, width=1)
    image = draw_axis_gizmo(image, project, size_px=size)
    image.save(path)


def _csv_rows(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as handle:
        return list(csv.DictReader(handle) or [])


def main(argv=None):
    parser = argparse.ArgumentParser(description="自包含 OCC 预览：真实 B-Rep + 等轴测着色带黑边")
    parser.add_argument("script")
    parser.add_argument("--out-dir", default=".")
    parser.add_argument("--size", type=int, default=640)
    parser.add_argument("--no-csv", action="store_true", help="跳过 CSV 全量规格回归")
    parser.add_argument("--json", action="store_true", help="只输出 JSON 报告")
    args = parser.parse_args(argv)

    script = os.path.abspath(args.script)
    _bootstrap_paths(script)
    backend = _detect_backend()
    if backend is None:
        print("错误：未找到 plant3d_occ / cadquery-ocp (OCP)，无法做真实 B-Rep 建模。",
              file=sys.stderr)
        return 2

    stem = os.path.splitext(os.path.basename(script))[0]
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    session = None
    if backend == "plant3d_occ":
        from plant3d_occ.runner.sandbox import run_script_in_sandbox
        session, _entry, shapes = run_script_in_sandbox(script)
    else:
        session = _MiniSession()
        entry, _globals = _exec_script(script, session)
        if entry is None:
            print("错误：脚本里没有找到入口函数。", file=sys.stderr)
            return 2
        entry(session)
        shapes = [body.shape for body in session.solids if not body._erased]

    report = {"backend": backend, "script": script, "shapes": len(shapes)}
    report.update(_validate(shapes))

    if not args.no_csv:
        csv_path = os.path.splitext(script)[0] + ".csv"
        if os.path.isfile(csv_path):
            rows = _csv_rows(csv_path)
            failed = []
            for index, row in enumerate(rows, start=2):
                try:
                    kwargs = {}
                    for key, value in row.items():
                        if key in (None, "", "预设名") or value in (None, ""):
                            continue
                        try:
                            kwargs[str(key)] = float(value)
                        except (TypeError, ValueError):
                            kwargs[str(key)] = value
                    if backend == "plant3d_occ":
                        from plant3d_occ.runner.sandbox import run_script_in_sandbox
                        _session, _entry_name, row_shapes = run_script_in_sandbox(script, kwargs=kwargs)
                    else:
                        row_session = _MiniSession()
                        entry, _globals = _exec_script(script, row_session)
                        entry(row_session, **kwargs)
                        row_shapes = [body.shape for body in row_session.solids if not body._erased]
                    if not row_shapes:
                        failed.append({"row": index, "error": "没有生成实体"})
                except Exception as exc:
                    failed.append({"row": index, "error": str(exc)})
            report["csv_rows"] = len(rows)
            report["csv_failed"] = failed

    sizes = [640, 200, 64, 32]
    generated = {}
    if backend == "plant3d_occ":
        from plant3d_occ.catalog.preview import open_offscreen_display, grab_family_pngs
        display = open_offscreen_display()
        paths = {px: os.path.join(out_dir, "%s_%d.png" % (stem, px)) for px in sizes}
        try:
            grab_family_pngs(display, shapes, paths, session=session)
        finally:
            try:
                display.EraseAll()
            except Exception:
                pass
        generated = paths
    else:
        for px in sizes:
            path = os.path.join(out_dir, "%s_%d.png" % (stem, px))
            _render_png(shapes, path, px)
            generated[px] = path
    report["images"] = generated

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("[standalone-occ] backend=%s shapes=%d valid=%s dangling=%d"
              % (backend, report.get("solid_count", 0), report.get("valid"),
                 len(report.get("dangling", []))))
        for px, path in generated.items():
            print("  %dpx -> %s" % (px, path))
        if report.get("csv_failed"):
            print("  CSV 失败行:", json.dumps(report["csv_failed"][:5], ensure_ascii=False))
    return 0 if report.get("valid") and not report.get("dangling") else 1


if __name__ == "__main__":
    sys.exit(main())
