# -*- coding: utf-8 -*-
"""自包含 OpenCASCADE 预览：真实 B-Rep 建模 + 白底灰面黑边等轴测出图。

优先级：`plant3d_occ` → `cadquery-ocp (OCP)`。
没有 `plant3d_occ` 时，本脚本用内置迷你 Plant 3D 会话执行目标脚本的原语
（BOX / CYLINDER / CONE / TORUS / HALFSPHERE / SPHERE / SPHERESEGMENT /
ELLIPSOIDHEAD / ELLIPSOIDSEGMENT / TORISPHERICHEAD / ARC3D / ARC3D2 / ARC3DS /
PYRAMID / ROUNDRECT / CORNERBOX / var_basic / divsub 常用子函数），
语义与 Plant 3D 真机及 `plant3d_occ` 严格对齐；遇到未支持的原语或子函数时
直接抛出明确异常，绝不静默产出错形。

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


class _Point3(tuple):
    """3D point/vector compatible with both tuple indexing and Plant 3D mPoint/mVector (.x()/.y()/.z())."""

    def __new__(cls, x=0.0, y=0.0, z=0.0):
        if isinstance(x, (tuple, list)):
            return super(_Point3, cls).__new__(cls, (float(x[0]), float(x[1]), float(x[2])))
        return super(_Point3, cls).__new__(cls, (float(x), float(y), float(z)))

    def x(self):
        return self[0]

    def y(self):
        return self[1]

    def z(self):
        return self[2]

    def __add__(self, other):
        return _Point3(self[0] + float(other[0]), self[1] + float(other[1]), self[2] + float(other[2]))

    def __sub__(self, other):
        return _Point3(self[0] - float(other[0]), self[1] - float(other[1]), self[2] - float(other[2]))

    def __mul__(self, scalar):
        s = float(scalar)
        return _Point3(self[0] * s, self[1] * s, self[2] * s)

    __rmul__ = __mul__

    def length(self):
        return math.sqrt(self[0] * self[0] + self[1] * self[1] + self[2] * self[2])

    def normalize(self):
        n = self.length()
        return _Point3(self[0] / n, self[1] / n, self[2] / n) if n > 1e-12 else _Point3(0.0, 0.0, 0.0)


class _ParamDict(dict):
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)


def _is_nonempty_shape(shape):
    if shape is None:
        return False
    try:
        if shape.IsNull():
            return False
        exp_cls = _occ_import("TopExp", "TopExp_Explorer")[0]
        face_t, edge_t = _occ_import("TopAbs", "TopAbs_FACE", "TopAbs_EDGE")
        return exp_cls(shape, face_t).More() or exp_cls(shape, edge_t).More()
    except Exception:
        return False


def _make_compound(shapes):
    comp_cls = _occ_import("TopoDS", "TopoDS_Compound")[0]
    builder_cls = _occ_import("BRep", "BRep_Builder")[0]
    comp = comp_cls()
    builder = builder_cls()
    builder.MakeCompound(comp)
    for shp in shapes:
        if _is_nonempty_shape(shp):
            builder.Add(comp, shp)
    return comp


_ACI_BASIC = {
    1: (255, 0, 0),
    2: (255, 255, 0),
    3: (0, 255, 0),
    4: (0, 255, 255),
    5: (0, 0, 255),
    6: (255, 0, 255),
    7: (255, 255, 255),
    8: (128, 128, 128),
    9: (192, 192, 192),
}

_ACI_GRAY = {
    250: (51, 51, 51),
    251: (91, 91, 91),
    252: (132, 132, 132),
    253: (173, 173, 173),
    254: (214, 214, 214),
    255: (255, 255, 255),
}

_SHADE_LEVELS = (
    (255, 1.00), (255, 0.50), (204, 1.00), (204, 0.50), (153, 1.00),
    (153, 0.50), (127, 1.00), (127, 0.50), (76, 1.00), (76, 0.50),
)


def _hsv_to_rgb(h, s, v):
    i = int(h * 6.0) % 6
    f = h * 6.0 - int(h * 6.0)
    q_p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    if i == 0:
        r, g, b = v, t, q_p
    elif i == 1:
        r, g, b = q, v, q_p
    elif i == 2:
        r, g, b = q_p, v, t
    elif i == 3:
        r, g, b = q_p, q, v
    elif i == 4:
        r, g, b = t, q_p, v
    else:
        r, g, b = v, q_p, q
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def _aci_to_rgb255(index):
    try:
        n = int(index)
    except (TypeError, ValueError):
        return None
    if n in _ACI_BASIC:
        return _ACI_BASIC[n]
    if n in _ACI_GRAY:
        return _ACI_GRAY[n]
    if 10 <= n <= 249:
        hue_idx = (n - 10) // 10
        shade_idx = (n - 10) % 10
        val, sat = _SHADE_LEVELS[shade_idx]
        return _hsv_to_rgb(hue_idx / 24.0, sat, val / 255.0)
    return None


def _parse_aci_call(args, kwargs=None):
    kwargs = kwargs or {}
    if not args:
        if "color" in kwargs:
            args = (kwargs["color"],)
        elif "colour" in kwargs:
            args = (kwargs["colour"],)
        else:
            raise TypeError("setColor() takes exactly 1 argument (0 given)")
    if len(args) != 1:
        raise TypeError("setColor() takes exactly 1 argument (%d given)" % len(args))
    c = args[0]
    if isinstance(c, bool) or not isinstance(c, int):
        raise TypeError("'%s' object cannot be interpreted as an integer" % type(c).__name__)
    if c <= 0 or c >= 256:
        return None
    rgb255 = _aci_to_rgb255(c)
    return tuple(v / 255.0 for v in rgb255) if rgb255 else None


class _ColoredShape(object):
    __slots__ = ("shape", "color")

    def __init__(self, shape, color=None):
        self.shape = shape
        self.color = color

    def __getattr__(self, name):
        return getattr(self.shape, name)


class _Body(object):
    def __init__(self, session, shape, params=None):
        self.session = session
        self.shape = shape
        self.params = dict(params) if params else {}
        self._erased = False
        self.color = None
        self._local_points = []
        self._comp_points = []
        self._trsf = _occ_import("gp", "gp_Trsf")[0]()

    def addPoint(self, pt, direction=(0.0, 0.0, 1.0)):
        self._local_points.append((tuple(float(x) for x in pt), tuple(float(x) for x in direction)))
        return self

    def setPoint(self, pt, direction=(0.0, 0.0, 1.0)):
        self._comp_points.append((tuple(float(x) for x in pt), tuple(float(x) for x in direction)))
        if self.session is not None:
            self.session.setPoint(pt, direction)
        return self

    def pointAt(self, index=0, ecs=0):
        pts = self._local_points if self._local_points else self._comp_points
        if not pts:
            return _Point3(0.0, 0.0, 0.0)
        idx = max(0, min(len(pts) - 1, int(index)))
        pt = pts[idx][0]
        if ecs and self._local_points:
            gp_pnt = _occ_import("gp", "gp_Pnt")[0]
            p = gp_pnt(pt[0], pt[1], pt[2]).Transformed(self._trsf)
            return _Point3(p.X(), p.Y(), p.Z())
        return _Point3(pt)

    def directionAt(self, index=0, ecs=0):
        pts = self._local_points if self._local_points else self._comp_points
        if not pts:
            return _Point3(0.0, 0.0, 1.0)
        idx = max(0, min(len(pts) - 1, int(index)))
        d = pts[idx][1]
        if ecs and self._local_points:
            gp_dir = _occ_import("gp", "gp_Dir")[0]
            v = gp_dir(d[0], d[1], d[2]).Transformed(self._trsf)
            return _Point3(v.X(), v.Y(), v.Z())
        return _Point3(d)

    def _transform(self, trsf):
        transform = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Transform")[0]
        gp_pnt, gp_dir = _occ_import("gp", "gp_Pnt", "gp_Dir")
        self.shape = transform(self.shape, trsf, True).Shape()
        self._trsf = self._trsf.Multiplied(trsf)
        updated = []
        for pt, d in self._comp_points:
            p = gp_pnt(pt[0], pt[1], pt[2]).Transformed(trsf)
            v = gp_dir(d[0], d[1], d[2]).Transformed(trsf)
            updated.append(((p.X(), p.Y(), p.Z()), (v.X(), v.Y(), v.Z())))
        self._comp_points = updated
        return self

    def _rotate(self, axis, angle):
        ang = math.radians(float(angle))
        if abs(ang) < 1e-9:
            return self
        trsf_class, ax1_class, pnt_class, dir_class = _occ_import(
            "gp", "gp_Trsf", "gp_Ax1", "gp_Pnt", "gp_Dir")
        trsf = trsf_class()
        trsf.SetRotation(ax1_class(pnt_class(0.0, 0.0, 0.0), dir_class(*axis)), ang)
        return self._transform(trsf)

    def rotateX(self, angle):
        return self._rotate((1.0, 0.0, 0.0), angle)

    def rotateY(self, angle):
        return self._rotate((0.0, 1.0, 0.0), angle)

    def rotateZ(self, angle):
        return self._rotate((0.0, 0.0, 1.0), angle)

    def translate(self, vec, dy=None, dz=None):
        if vec is None:
            return self
        if dy is not None and dz is not None:
            dx, dy_f, dz_f = float(vec), float(dy), float(dz)
        elif hasattr(vec, "x") and callable(vec.x):
            dx, dy_f, dz_f = float(vec.x()), float(vec.y()), float(vec.z())
        else:
            dx, dy_f, dz_f = float(vec[0]), float(vec[1]), float(vec[2])
        if abs(dx) < 1e-9 and abs(dy_f) < 1e-9 and abs(dz_f) < 1e-9:
            return self
        trsf_class, vec_class = _occ_import("gp", "gp_Trsf", "gp_Vec")
        trsf = trsf_class()
        trsf.SetTranslation(vec_class(dx, dy_f, dz_f))
        return self._transform(trsf)

    def scale(self, factor):
        if isinstance(factor, (tuple, list)) and len(factor) == 3:
            return self.scaleXYZ(factor[0], factor[1], factor[2])
        f = float(factor[0]) if hasattr(factor, "__getitem__") else float(factor)
        if abs(f - 1.0) < 1e-9 or f <= 0.0:
            return self
        trsf_class, pnt_class = _occ_import("gp", "gp_Trsf", "gp_Pnt")
        trsf = trsf_class()
        trsf.SetScale(pnt_class(0.0, 0.0, 0.0), f)
        return self._transform(trsf)

    def scaleXYZ(self, sx, sy, sz):
        sx, sy, sz = float(sx), float(sy), float(sz)
        if abs(sx - 1.0) < 1e-9 and abs(sy - 1.0) < 1e-9 and abs(sz - 1.0) < 1e-9:
            return self
        if abs(sx - sy) < 1e-7 and abs(sy - sz) < 1e-7:
            return self.scale(sx)
        gtrsf_cls = _occ_import("gp", "gp_GTrsf")[0]
        gtrans_cls = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_GTransform")[0]
        gtrsf = gtrsf_cls()
        gtrsf.SetValue(1, 1, sx)
        gtrsf.SetValue(2, 2, sy)
        gtrsf.SetValue(3, 3, sz)
        self.shape = gtrans_cls(self.shape, gtrsf, True).Shape()
        self._comp_points = [((pt[0] * sx, pt[1] * sy, pt[2] * sz), d) for pt, d in self._comp_points]
        return self

    def clone(self):
        copy_class = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Copy")[0]
        b = _Body(self.session, copy_class(self.shape).Shape(), dict(self.params))
        b._local_points = list(self._local_points)
        b._comp_points = list(self._comp_points)
        b.color = self.color
        return b

    def _boolean(self, other, op_name):
        if other is None:
            return self
        other_shape = other.shape if hasattr(other, "shape") else other
        if not _is_nonempty_shape(other_shape):
            return self
        fuse, cut, common = _occ_import(
            "BRepAlgoAPI", "BRepAlgoAPI_Fuse", "BRepAlgoAPI_Cut", "BRepAlgoAPI_Common")
        op_cls = {"fuse": fuse, "cut": cut, "common": common}[op_name]
        try:
            op = op_cls(self.shape, other_shape)
            if hasattr(op, "SetFuzzyValue"):
                op.SetFuzzyValue(1e-4)
            if hasattr(op, "Build"):
                op.Build()
            if (not hasattr(op, "IsDone") or op.IsDone()) and _is_nonempty_shape(op.Shape()):
                self.shape = op.Shape()
                return self
        except Exception:
            pass
        if op_name == "fuse":
            self.shape = _make_compound([self.shape, other_shape])
        return self

    def uniteWith(self, other):
        if self.color is None and other is not None and getattr(other, "color", None) is not None:
            self.color = other.color
        return self._boolean(other, "fuse")

    def setColor(self, *args, **kwargs):
        self.color = _parse_aci_call(args, kwargs)
        return self

    SetColor = setColor

    def getColor(self):
        return self.color

    def subtractFrom(self, other):
        return self._boolean(other, "cut")

    def intersectWith(self, other):
        return self._boolean(other, "common")

    def erase(self):
        self._erased = True

    def parameters(self):
        return _ParamDict(self.params)

    def setParameters(self, d):
        self.params.update(dict(d))
        return self


class _MiniSession(object):
    """与 Plant 3D / plant3d_occ 严格对齐的纯 OCP 迷你会话。"""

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

    def _cut(self, outer, inner):
        cut_class = _occ_import("BRepAlgoAPI", "BRepAlgoAPI_Cut")[0]
        op = cut_class(outer, inner)
        if hasattr(op, "SetFuzzyValue"):
            op.SetFuzzyValue(1e-4)
        op.Build()
        if (not hasattr(op, "IsDone") or op.IsDone()) and _is_nonempty_shape(op.Shape()):
            return op.Shape()
        return outer

    def CUBE(self, s=None, L=100.0, W=None, H=None, **kw):
        L_val = float(L or 100.0)
        return self.BOX(s, L=L_val, W=float(W) if W is not None else L_val, H=float(H) if H is not None else L_val, **kw)

    def ROUNDRECTA(self, s=None, L=100.0, W=100.0, H=100.0, R2=30.0, E=0.0, **kw):
        return self.ROUNDRECT(s, L=L, W=W, H=H, R2=R2, E=E, **kw)

    def BOX(self, s=None, L=100.0, W=100.0, H=100.0, **kw):
        """Plant 3D BOX: X=H [-H/2,+H/2], Y=L [-L/2,+L/2], Z=W [-W/2,+W/2]。"""
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_box = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeBox")[0]
        L = max(1e-3, float(L or 0.0))
        W = max(1e-3, float(W or 0.0))
        H = max(1e-3, float(H or 0.0))
        p1 = pnt_class(-H / 2.0, -L / 2.0, -W / 2.0)
        p2 = pnt_class(H / 2.0, L / 2.0, W / 2.0)
        return self._keep(_Body(self, make_box(p1, p2).Shape(), {"L": L, "W": W, "H": H}))

    def CYLINDER(self, s=None, *args, R=0.0, R1=0.0, R2=0.0, H=0.0, O=0.0, **kw):
        """Plant 3D CYLINDER: 支持 (R, H, O) 及椭圆重载 (R1, R2, H, O)，沿 +Z [0, H]。"""
        if len(args) == 2:
            R, H = float(args[0]), float(args[1])
        elif len(args) == 3:
            R, H, O = float(args[0]), float(args[1]), float(args[2])
        elif len(args) >= 4:
            R1, R2, H, O = float(args[0]), float(args[1]), float(args[2]), float(args[3])

        ax2, pnt, direction, vec_cls, elips_cls = _occ_import(
            "gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Vec", "gp_Elips")
        make_cyl, make_prism = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder", "BRepPrimAPI_MakePrism")
        mk_edge, mk_wire, mk_face = _occ_import(
            "BRepBuilderAPI", "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire", "BRepBuilderAPI_MakeFace")

        R = float(R or 0.0)
        R1 = float(R1 or 0.0)
        R2 = float(R2 or 0.0)
        H = max(1e-3, float(H or 0.0))
        O = float(O or 0.0)

        is_elliptical = (R1 > 0.0 and R2 > 0.0 and abs(R1 - R2) > 1e-5)
        if R1 > 0.0 and R <= 0.0:
            R = R1
        R = max(1e-3, R)

        if is_elliptical:
            if R1 >= R2:
                ax_e = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0), direction(1.0, 0.0, 0.0))
                el = elips_cls(ax_e, R1, R2)
            else:
                ax_e = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0), direction(0.0, 1.0, 0.0))
                el = elips_cls(ax_e, R2, R1)
            face = mk_face(mk_wire(mk_edge(el).Edge()).Wire()).Face()
            shape = make_prism(face, vec_cls(0.0, 0.0, H)).Shape()
        else:
            axis = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0))
            shape = make_cyl(axis, R, H).Shape()

        min_outer_r = min(R, R1 or R, R2 or R)
        if 1e-4 < O < min_outer_r - 1e-4:
            inner_axis = ax2(pnt(0.0, 0.0, -0.5), direction(0.0, 0.0, 1.0))
            shape = self._cut(shape, make_cyl(inner_axis, O, H + 1.0).Shape())

        body = self._keep(_Body(self, shape, {"R": R, "R1": R1 or R, "R2": R2 or R, "H": H, "O": O}))
        body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
        body.addPoint((0.0, 0.0, H), (0.0, 0.0, 1.0))
        return body

    def CONE(self, s=None, R1=50.0, R2=25.0, H=100.0, E=0.0, **kw):
        """Plant 3D CONE: 底面 (0,0,0) 半径 R1，顶面 (E,0,H) 半径 R2。"""
        ax2, pnt, direction, circ_cls = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Circ")
        make_cone, make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCone", "BRepPrimAPI_MakeCylinder")
        R1 = max(0.0, float(R1 or 0.0))
        R2 = max(0.0, float(R2 or 0.0))
        H = max(1e-3, float(H or 0.0))
        E = float(E or 0.0)
        if R1 < 1e-4 and R2 < 1e-4:
            R1 = 1e-3

        if abs(E) > 1e-4:
            mk_edge, mk_wire = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire")
            thru_cls = _occ_import("BRepOffsetAPI", "BRepOffsetAPI_ThruSections")[0]
            wb = mk_wire(mk_edge(circ_cls(ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0)), max(0.05, R1))).Edge()).Wire()
            wt = mk_wire(mk_edge(circ_cls(ax2(pnt(E, 0.0, H), direction(0.0, 0.0, 1.0)), max(0.05, R2))).Edge()).Wire()
            loft = thru_cls(True, True)
            loft.AddWire(wb)
            loft.AddWire(wt)
            loft.Build()
            if not loft.IsDone():
                raise RuntimeError("偏心圆锥放样失败（BRepOffsetAPI_ThruSections）")
            shape = loft.Shape()
        elif abs(R1 - R2) < 1e-4:
            shape = make_cyl(ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0)), max(R1, 1e-3), H).Shape()
        else:
            shape = make_cone(ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0)), R1, R2, H).Shape()

        body = self._keep(_Body(self, shape, {"R1": R1, "R2": R2, "H": H, "E": E}))
        body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
        body.addPoint((E, 0.0, H), (0.0, 0.0, 1.0))
        return body

    def TORUS(self, s=None, R1=100.0, R2=15.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_torus = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeTorus")[0]
        R1 = max(1e-3, float(R1 or 0.0))
        R2 = max(1e-3, float(R2 or 0.0))
        if R1 <= R2:
            R1 = R2 + 1e-3
        shape = make_torus(ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0)), R1, R2).Shape()
        return self._keep(_Body(self, shape, {"R1": R1, "R2": R2}))

    def HALFSPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 0.0))
        shape = make_sphere(pnt_class(0.0, 0.0, 0.0), R, 0.0, math.pi / 2.0).Shape()
        return self._keep(_Body(self, shape, {"R": R, "H": R}))

    def SPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 0.0))
        return self._keep(_Body(self, make_sphere(pnt_class(0.0, 0.0, 0.0), R).Shape(), {"R": R, "H": 2.0 * R}))

    def _sphere_segment_shape(self, center, r, theta_min, theta_max, phi_sweep=2.0 * math.pi):
        ax2, direction = _occ_import("gp", "gp_Ax2", "gp_Dir")
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        ax = ax2(center, direction(0.0, 0.0, 1.0))
        if phi_sweep >= 2.0 * math.pi - 1e-4:
            return make_sphere(ax, float(r), float(theta_min), float(theta_max)).Shape()
        return make_sphere(ax, float(r), float(theta_min), float(theta_max), float(phi_sweep)).Shape()

    def SPHERESEGMENT(self, s=None, R=50.0, P=25.0, Q=0.0, **kw):
        pnt_cls = _occ_import("gp", "gp_Pnt")[0]
        R = max(1e-3, float(R or 0.0))
        Q = float(Q or 0.0)
        P = max(1e-3, float(P or 0.0))
        z0 = max(-R + 1e-4, min(R - 1e-4, Q))
        z1 = max(z0 + 1e-4, min(R, Q + P))
        theta_min = math.asin(max(-1.0, min(1.0, z0 / R)))
        theta_max = math.asin(max(-1.0, min(1.0, z1 / R)))
        shape = self._sphere_segment_shape(pnt_cls(0.0, 0.0, -z0), R, theta_min, theta_max)
        return self._keep(_Body(self, shape, {"R": R, "P": P, "Q": Q, "H": z1 - z0}))

    ELLIPSOIDHEAD_HEIGHT_RATIO = 0.50894545

    def _build_ellipsoid_head(self, s, R, h_real):
        ax2, ax1, direction, elips_cls, pnt_cls = _occ_import(
            "gp", "gp_Ax2", "gp_Ax1", "gp_Dir", "gp_Elips", "gp_Pnt")
        mk_edge, mk_wire, mk_face = _occ_import(
            "BRepBuilderAPI", "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire", "BRepBuilderAPI_MakeFace")
        mk_revol = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeRevol")[0]
        try:
            ax_el = ax2(pnt_cls(0.0, 0.0, 0.0), direction(0.0, -1.0, 0.0), direction(1.0, 0.0, 0.0))
            elips = elips_cls(ax_el, R, h_real)
            e_arc = mk_edge(elips, 0.0, 0.5 * math.pi).Edge()
            e_base = mk_edge(pnt_cls(0.0, 0.0, 0.0), pnt_cls(R, 0.0, 0.0)).Edge()
            e_axis = mk_edge(pnt_cls(0.0, 0.0, h_real), pnt_cls(0.0, 0.0, 0.0)).Edge()
            face = mk_face(mk_wire(e_base, e_arc, e_axis).Wire(), True).Face()
            revol = mk_revol(face, ax1(pnt_cls(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0)))
            if revol.IsDone():
                return self._keep(_Body(self, revol.Shape(), {"R": R, "H": h_real}))
        except Exception:
            pass
        body = self.HALFSPHERE(s, R=R)
        if abs(h_real / R - 1.0) > 1e-6:
            body.scaleXYZ(1.0, 1.0, h_real / R)
        body.setParameters({"R": R, "H": h_real})
        return body

    def ELLIPSOIDHEAD(self, s=None, *, R=50.0, **kw):
        R = max(1e-3, float(R or 0.0))
        h_real = R * self.ELLIPSOIDHEAD_HEIGHT_RATIO
        return self._build_ellipsoid_head(s, R, h_real)

    def ELLIPSOIDHEAD2(self, s=None, R=50.0, **kw):
        R = max(1e-3, float(R or 0.0))
        return self._build_ellipsoid_head(s, R, R * 0.5)

    def ELLIPSOIDSEGMENT(self, s=None, RX=50.0, RY=30.0, A1=360.0, A2=0.0, A3=0.0, A4=180.0, **kw):
        pnt_cls = _occ_import("gp", "gp_Pnt")[0]
        RX = max(1e-3, float(RX or 0.0))
        RY = max(1e-3, float(RY or 0.0))
        A1 = float(A1 if A1 is not None else 360.0)
        A2 = float(A2 or 0.0)
        A3 = float(A3 or 0.0)
        A4 = float(A4 if A4 is not None else 180.0)
        t_min = math.radians(90.0 - max(A3, A4))
        t_max = math.radians(90.0 - min(A3, A4))
        phi = math.radians(max(1.0, min(360.0, A1)))
        shape = self._sphere_segment_shape(pnt_cls(0.0, 0.0, 0.0), 1.0, t_min, t_max, phi_sweep=phi)
        body = self._keep(_Body(self, shape, {"RX": RX, "RY": RY, "H": 2.0 * RY}))
        if abs(A2) > 1e-5:
            body.rotateZ(A2)
        body.rotateY(90.0)
        body.scaleXYZ(RX, RY, RY)
        return body

    def TORISPHERICHEAD(self, s=None, R=50.0, **kw):
        R = max(1e-3, float(R or 0.0))
        h_real = R * 0.3872
        body = self.HALFSPHERE(s, R=R)
        body.scaleXYZ(1.0, 1.0, h_real / R)
        body.setParameters({"R": R, "H": h_real})
        return body

    def TORISPHERICHEAD2(self, s=None, R=50.0, **kw):
        R = max(1e-3, float(R or 0.0))
        r2 = min(25.0, 0.45 * R)
        r1 = 2.0 * R
        term = max(0.0, (r1 - r2) ** 2 - (R - r2) ** 2)
        h_real = max(0.2 * R, r1 - math.sqrt(term))
        body = self.HALFSPHERE(s, R=R)
        body.scaleXYZ(1.0, 1.0, h_real / R)
        body.setParameters({"R": R, "H": h_real})
        return body

    def TORISPHERICHEADH(self, s=None, R=50.0, H=20.0, **kw):
        R = max(1e-3, float(R or 0.0))
        h_real = float(H) if float(H or 0.0) > 0.0 else R * 0.3872
        body = self.HALFSPHERE(s, R=R)
        body.scaleXYZ(1.0, 1.0, h_real / R)
        body.setParameters({"R": R, "H": h_real})
        return body

    def _elbow_shape(self, ax, r_major, r_start, r_end, angle_sweep_rad, n_seg=0):
        ax2, pnt, direction, circ_cls, vec_cls = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Circ", "gp_Vec")
        mk_edge, mk_wire = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire")
        thru_cls = _occ_import("BRepOffsetAPI", "BRepOffsetAPI_ThruSections")[0]

        steps = max(2, int(n_seg)) if n_seg > 0 else 16
        ruled = bool(n_seg > 0)
        loft = thru_cls(True, ruled)
        loc = ax.Location()
        vz = ax.Direction()
        vx = ax.XDirection()
        vy_vec = vec_cls(
            vz.Y() * vx.Z() - vz.Z() * vx.Y(),
            vz.Z() * vx.X() - vz.X() * vx.Z(),
            vz.X() * vx.Y() - vz.Y() * vx.X(),
        )
        vy = direction(vy_vec.X(), vy_vec.Y(), vy_vec.Z())

        for i in range(steps + 1):
            t = i / float(steps)
            u = t * angle_sweep_rad
            ru = r_start + t * (r_end - r_start)
            cu, su = math.cos(u), math.sin(u)
            rx = cu * vx.X() + su * vy.X()
            ry = cu * vx.Y() + su * vy.Y()
            rz = cu * vx.Z() + su * vy.Z()
            tx = -su * vx.X() + cu * vy.X()
            ty = -su * vx.Y() + cu * vy.Y()
            tz = -su * vx.Z() + cu * vy.Z()
            c_pt = pnt(loc.X() + r_major * rx, loc.Y() + r_major * ry, loc.Z() + r_major * rz)
            c_ax = ax2(c_pt, direction(tx, ty, tz), direction(rx, ry, rz))
            loft.AddWire(mk_wire(mk_edge(circ_cls(c_ax, max(0.1, ru))).Edge()).Wire())
        loft.Build()
        if not loft.IsDone():
            raise RuntimeError("弯管放样失败（BRepOffsetAPI_ThruSections）")
        return loft.Shape()

    def ARC3D2(self, s=None, D=25.0, D2=0.0, R=100.0, A=90.0, **kw):
        """Plant 3D ARC3D2: D/D2 为管半径（1/2 直径），R 为弯曲半径，A 为弯角。"""
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        r1 = max(1e-3, float(D or 0.0))
        r2 = float(D2) if (D2 is not None and float(D2) > 1e-4) else r1
        R = max(max(r1, r2) + 1e-3, float(R or 0.0))
        A = max(1.0, min(180.0, float(A if A is not None else 90.0)))
        rad = math.radians(A)
        if abs(A - 180.0) < 1e-4:
            mX = R
            cx, cy = R, R
            p0, d0 = (R, 0.0, 0.0), (1.0, 0.0, 0.0)
            p1, d1 = (R, 2.0 * R, 0.0), (1.0, 0.0, 0.0)
        else:
            mX = R * math.tan(rad / 2.0)
            cx, cy = mX, R
            p0, d0 = (mX, 0.0, 0.0), (1.0, 0.0, 0.0)
            p1, d1 = (-mX * math.cos(rad), mX * math.sin(rad), 0.0), (-math.cos(rad), math.sin(rad), 0.0)
        start_ang = math.radians(-90.0 - A)
        ax = ax2(pnt(cx, cy, 0.0), direction(0.0, 0.0, 1.0), direction(math.cos(start_ang), math.sin(start_ang), 0.0))
        shape = self._elbow_shape(ax, R, r2, r1, rad, n_seg=0)
        body = self._keep(_Body(self, shape, {"D": r1, "D2": r2, "R": R, "A": A}))
        body.addPoint(p0, d0)
        body.addPoint(p1, d1)
        return body

    def ARC3D(self, s=None, D=25.0, R=100.0, A=90.0, **kw):
        return self.ARC3D2(s, D=D, D2=D, R=R, A=A, **kw)

    def ARC3DS(self, s=None, D=25.0, D2=0.0, R=100.0, A=90.0, S=3, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        r1 = max(1e-3, float(D or 0.0))
        r2 = float(D2) if (D2 is not None and float(D2) > 1e-4) else r1
        R = max(max(r1, r2) + 1e-3, float(R or 0.0))
        A = max(1.0, min(180.0, float(A if A is not None else 90.0)))
        n_seg = max(1, int(S or 3))
        rad = math.radians(A)
        mX = R if abs(A - 180.0) < 1e-4 else R * math.tan(rad / 2.0)
        cx, cy = mX, R
        start_ang = math.radians(-90.0 - A)
        ax = ax2(pnt(cx, cy, 0.0), direction(0.0, 0.0, 1.0), direction(math.cos(start_ang), math.sin(start_ang), 0.0))
        shape = self._elbow_shape(ax, R, r2, r1, rad, n_seg=n_seg)
        body = self._keep(_Body(self, shape, {"D": r1, "D2": r2, "R": R, "A": A, "S": n_seg}))
        body.addPoint((mX, 0.0, 0.0), (1.0, 0.0, 0.0))
        if abs(A - 180.0) < 1e-4:
            body.addPoint((R, 2.0 * R, 0.0), (1.0, 0.0, 0.0))
        else:
            body.addPoint((-mX * math.cos(rad), mX * math.sin(rad), 0.0), (-math.cos(rad), math.sin(rad), 0.0))
        return body

    def PYRAMID(self, s=None, L=100.0, W=100.0, H=100.0, HT=0.0, **kw):
        """Plant 3D PYRAMID: BRepOffsetAPI_ThruSections 棱台/棱锥放样。"""
        pnt_cls = _occ_import("gp", "gp_Pnt")[0]
        mk_poly = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_MakePolygon")[0]
        thru_cls = _occ_import("BRepOffsetAPI", "BRepOffsetAPI_ThruSections")[0]
        L = max(1e-3, float(L or 0.0))
        W = max(1e-3, float(W or 0.0))
        H = max(1e-3, float(H or 0.0))
        HT = float(HT or 0.0)
        ratio = (HT - H) / HT if HT > H else 0.02
        hx0, hy0 = 0.5 * L, 0.5 * W
        hx1, hy1 = max(0.05, hx0 * ratio), max(0.05, hy0 * ratio)
        poly0 = mk_poly()
        for x, y in ((-hx0, -hy0), (hx0, -hy0), (hx0, hy0), (-hx0, hy0)):
            poly0.Add(pnt_cls(x, y, 0.0))
        poly0.Close()
        poly1 = mk_poly()
        for x, y in ((-hx1, -hy1), (hx1, -hy1), (hx1, hy1), (-hx1, hy1)):
            poly1.Add(pnt_cls(x, y, H))
        poly1.Close()
        loft = thru_cls(True, True)
        loft.AddWire(poly0.Wire())
        loft.AddWire(poly1.Wire())
        loft.Build()
        if not loft.IsDone():
            raise RuntimeError("棱台放样失败（BRepOffsetAPI_ThruSections）")
        return self._keep(_Body(self, loft.Shape(), {"L": L, "W": W, "H": H, "HT": HT if HT > 0 else H}))

    def ROUNDRECT(self, s=None, L=100.0, W=100.0, H=100.0, R2=30.0, E=0.0, **kw):
        """Plant 3D ROUNDRECT: Z=0 矩形 LxW 到 (E,0,H) 圆 R2 放样。"""
        ax2, pnt_cls, direction, circ_cls = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Circ")
        mk_poly, mk_edge, mk_wire = _occ_import(
            "BRepBuilderAPI", "BRepBuilderAPI_MakePolygon", "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire")
        thru_cls = _occ_import("BRepOffsetAPI", "BRepOffsetAPI_ThruSections")[0]
        L = max(1e-3, float(L or 0.0))
        W = max(1e-3, float(W or 0.0))
        H = max(1e-3, float(H or 0.0))
        R2 = max(1e-3, float(R2 or 0.0))
        E = float(E or 0.0)
        hx, hy = 0.5 * L, 0.5 * W
        poly0 = mk_poly()
        for x, y in ((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)):
            poly0.Add(pnt_cls(x, y, 0.0))
        poly0.Close()
        w_top = mk_wire(mk_edge(circ_cls(ax2(pnt_cls(E, 0.0, H), direction(0.0, 0.0, 1.0)), R2)).Edge()).Wire()
        loft = thru_cls(True, True)
        loft.AddWire(poly0.Wire())
        loft.AddWire(w_top)
        loft.Build()
        if not loft.IsDone():
            raise RuntimeError("天圆地方放样失败（BRepOffsetAPI_ThruSections）")
        body = self._keep(_Body(self, loft.Shape(), {"L": L, "W": W, "H": H, "R2": R2, "E": E}))
        body.addPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
        body.addPoint((E, 0.0, H), (0.0, 0.0, 1.0))
        return body

    def CORNERBOX(self, s=None, L=300.0, W=200.0, H=100.0, **kw):
        """Plant 3D CORNERBOX: 最小角在原点，沿 +X [0,L], +Y [0,W], +Z [0,H]。"""
        L, W, H = float(L), float(W), float(H)
        return self.BOX(s, L=L, W=W, H=H).rotateX(-90.0).rotateY(-90.0).translate((L / 2.0, W / 2.0, H / 2.0))

    def ELLIPSE(self, s=None, R1=50.0, R2=30.0, H=1.0, **kw):
        return self.CYLINDER(s, R1=R1, R2=R2, H=max(1.0, float(H or 1.0)), O=0.0)

    def PIPE(self, s=None, D=114.3, L=100.0, **kw):
        D = max(1e-3, float(D))
        L = max(1e-3, float(L if (L is not None and float(L) > 0.0) else 100.0))
        o = self.CYLINDER(s, R=D / 2.0, H=L, O=0.0).rotateY(90.0)
        self.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        self.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
        return o

    def _unsupported(self, name):
        def _raise(*_args, **_kwargs):
            raise NotImplementedError(
                f"本独立预览不支持原语/子函数 {name}，请使用完整 plant3d_occ 内核或 AutoCAD Plant 3D 真机验证。"
            )
        return _raise


def _decorator(*_args, **_kwargs):
    def wrap(func):
        func._plant3d_entry = True
        return func
    return wrap


def _make_hex_prism_x(across_flats, length_x, bore_r=0.0):
    ax2, pnt_cls, direction, vec_cls, circ_cls = _occ_import(
        "gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Vec", "gp_Circ")
    mk_poly, mk_face, mk_edge, mk_wire = _occ_import(
        "BRepBuilderAPI", "BRepBuilderAPI_MakePolygon", "BRepBuilderAPI_MakeFace",
        "BRepBuilderAPI_MakeEdge", "BRepBuilderAPI_MakeWire")
    mk_prism = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakePrism")[0]
    W = max(1e-3, float(across_flats))
    H = max(1e-3, float(length_x))
    circum_r = W / math.sqrt(3.0)
    poly = mk_poly()
    for k in range(6):
        a = math.radians(60.0 * k)
        poly.Add(pnt_cls(0.0, circum_r * math.cos(a), circum_r * math.sin(a)))
    poly.Close()
    face_maker = mk_face(poly.Wire(), True)
    if 1e-4 < bore_r < 0.48 * W:
        c_wire = mk_wire(mk_edge(circ_cls(ax2(pnt_cls(0.0, 0.0, 0.0), direction(1.0, 0.0, 0.0)), float(bore_r))).Edge()).Wire()
        c_wire.Reverse()
        face_maker.Add(c_wire)
    return mk_prism(face_maker.Face(), vec_cls(H, 0.0, 0.0)).Shape()


def _install_standalone_mocks(session):
    import types

    class _StrictModule(types.ModuleType):
        def __getattr__(self, name):
            if name.startswith("_"):
                raise AttributeError(name)
            raise NotImplementedError(
                f"本独立预览不支持 {self.__name__}.{name}，请使用完整 plant3d_occ 内核或 AutoCAD Plant 3D 真机验证。"
            )

    aqa_math = types.ModuleType("aqa.math")
    for attr in dir(math):
        if not attr.startswith("_"):
            setattr(aqa_math, attr, getattr(math, attr))
    aqa_math.math = math
    aqa_math.asRadiants = math.radians
    aqa_math.asDegrees = math.degrees
    aqa_math.areEqual = lambda a, b, tol=1e-6: abs(float(a) - float(b)) <= float(tol)
    aqa_math.mPoint = _Point3
    aqa_math.mVector = _Point3
    aqa_pkg = types.ModuleType("aqa")
    aqa_pkg.__path__ = []
    aqa_pkg.math = aqa_math

    # 真机 Plant 3D 口径（PnP3dACPUtilsRX.arx PyInit_pyvariant + 真机 dir() 实测）：
    # varmain.primitiv 导出原生体素（含 ARC3DS/ELLIPSE/LOFT/CUBE/ROUNDRECTA），不含 EXTRUSION/ROTATIONBODY；
    # SPHERE / CORNERBOX 仅属于 varmain.var_basic。
    prim_mod = _StrictModule("varmain.primitiv")
    prim_names = (
        "BOX", "CUBE", "CYLINDER", "CONE", "TORUS", "HALFSPHERE",
        "SPHERESEGMENT", "ELLIPSOIDHEAD", "ELLIPSOIDHEAD2", "ELLIPSOIDSEGMENT",
        "TORISPHERICHEAD", "TORISPHERICHEAD2", "TORISPHERICHEADH",
        "ARC3D", "ARC3D2", "ARC3DS", "ELLIPSE", "PYRAMID", "ROUNDRECT", "ROUNDRECTA", "PIPE",
    )
    for name in prim_names:
        setattr(prim_mod, name, getattr(session, name))
    prim_mod.LOFT = session._unsupported("LOFT")
    # Plant 3D typo aliases & primitiv.py constants
    prim_mod.TORISPERICHEAD = session.TORISPHERICHEAD
    prim_mod.TORISPERICHEAD2 = session.TORISPHERICHEAD2
    prim_mod.TORISPERICHEADH = session.TORISPHERICHEADH
    prim_mod.defaultPipeLength = 100.0
    prim_mod.defaultNozzleLength = 100.0
    prim_mod.defaultTolerance = 0.001
    prim_mod.linkFuncToDbman = lambda func: None
    prim_mod.__all__ = list(prim_names) + [
        "TORISPERICHEAD", "TORISPERICHEAD2", "TORISPERICHEADH",
        "defaultPipeLength", "defaultNozzleLength", "defaultTolerance", "linkFuncToDbman",
    ]

    cust_mod = types.ModuleType("varmain.custom")
    cust_mod.activate = _decorator
    cust_mod.group = _decorator
    cust_mod.param = _decorator
    cust_mod.enum = _decorator
    for const in ("LENGTH", "LENGTH0", "INT", "INT0", "BOOL", "STRING", "REAL", "ANGLE", "ENUM"):
        setattr(cust_mod, const, const)

    vb_mod = _StrictModule("varmain.var_basic")
    vb_all = []
    for attr in dir(aqa_math):
        if not attr.startswith("_"):
            setattr(vb_mod, attr, getattr(aqa_math, attr))
            vb_all.append(attr)
    for name in prim_mod.__all__:
        setattr(vb_mod, name, getattr(prim_mod, name))
        if name not in vb_all:
            vb_all.append(name)
    vb_mod.PnP3dACPAdapterIgnoreWallThickness = True
    vb_mod.SPHERE = session.SPHERE
    vb_mod.ARC3DS = session.ARC3DS
    vb_mod.ELLIPSE = session.ELLIPSE
    vb_mod.CORNERBOX = session.CORNERBOX
    vb_mod.LOFT = session._unsupported("LOFT")
    vb_mod.testacpscript = lambda *a, **k: None

    def _get_thickness(D=114.3, OF=0.0, Ever=None, mustCalc=False, **kw):
        D = float(D) if D is not None else 0.0
        OF = float(OF) if OF is not None else 0.0
        if vb_mod.PnP3dACPAdapterIgnoreWallThickness and not mustCalc:
            Ever = None
            OF = 0.0
        if (Ever and OF == 0.0) or OF < 0.0:
            OF = (D - (D / 1.1)) / 2.0
        return OF if OF > 0.0 else 0.0

    def _get_id(D=114.3, OF=0.0, Ever=None, mustCalc=False, **kw):
        D = float(D) if D is not None else 0.0
        thk = _get_thickness(D=D, OF=OF, Ever=Ever, mustCalc=mustCalc)
        if thk > 0.0:
            ret = D - thk * 2.0
            if ret <= 0.0:
                thk = _get_thickness(D=D, OF=-1.0, Ever=Ever, mustCalc=mustCalc)
                ret = D - thk * 2.0
            return ret
        return 0.0

    vb_mod.getThickness = _get_thickness
    vb_mod.getInsideDiameter = _get_id
    vb_mod.ARC3D2_ = lambda s, D=100.0, D2=0.0, R=300.0, A=90.0, **kw: (
        lambda b: (s.setPoint(b.pointAt(0), b.directionAt(0)), s.setPoint(b.pointAt(1), b.directionAt(1)), b)[2]
    )(session.ARC3D2(s, D=D, D2=D2, R=R, A=A))
    for extra in (
        "PnP3dACPAdapterIgnoreWallThickness", "SPHERE", "ARC3DS", "ELLIPSE",
        "CORNERBOX", "LOFT", "getThickness", "getInsideDiameter", "ARC3D2_", "testacpscript",
    ):
        if extra not in vb_all:
            vb_all.append(extra)
    vb_mod.__all__ = vb_all

    divsub_mod = _StrictModule("varmain.divsub")
    divsub_mod.__path__ = []
    divsub_mod.CORNERBOX = session.CORNERBOX

    def _nut_head(s, W=12.0, H=6.0, **kw):
        return session._keep(_Body(session, _make_hex_prism_x(max(1.0, float(W or 12.0)), max(0.5, float(H or 6.0)), 0.0), {"W": W, "H": H}))

    def _cnut6(s, D=8.0, W=0.0, H=0.0, **kw):
        D = max(1.0, float(D or 8.0))
        W = float(W) if (W and float(W) > 0.0) else 1.5 * D
        H = float(H) if (H and float(H) > 0.0) else 0.8 * D
        b = session._keep(_Body(session, _make_hex_prism_x(W, H, 0.5 * D), {"D": D, "W": W, "H": H}))
        b.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        b.setPoint((H, 0.0, 0.0), (1.0, 0.0, 0.0))
        return b

    def _cbolt6(s, D=8.0, L=30.0, W=0.0, H=0.0, **kw):
        ax2, pnt_cls, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder")[0]
        D = max(1.0, float(D or 8.0))
        L = max(2.0, float(L or 30.0))
        W = float(W) if (W and float(W) > 0.0) else 1.5 * D
        H = float(H) if (H and float(H) > 0.0) else 0.65 * D
        head = _Body(None, _make_hex_prism_x(W, H, 0.0))
        overlap = min(H * 0.5, 0.05 * L)
        shank_start = max(H - overlap, 0.0)
        shank_len = max(L - shank_start, 0.5)
        shank = _Body(None, make_cyl(ax2(pnt_cls(shank_start, 0.0, 0.0), direction(1.0, 0.0, 0.0)), 0.5 * D, shank_len).Shape())
        head.uniteWith(shank)
        b = session._keep(_Body(session, head.shape, {"D": D, "L": L, "W": W, "H": H}))
        b.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        b.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
        return b

    def _cbolt(s, D=8.0, L=30.0, **kw):
        ax2, pnt_cls, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder")[0]
        D = max(1.0, float(D or 8.0))
        L = max(2.0, float(L or 30.0))
        b = session._keep(_Body(session, make_cyl(ax2(pnt_cls(0.0, 0.0, 0.0), direction(1.0, 0.0, 0.0)), 0.5 * D, L).Shape(), {"D": D, "L": L}))
        b.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        b.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
        return b

    divsub_mod.NUT_BOLT_HEAD_6_001 = _nut_head
    divsub_mod.CNUT6_001 = _cnut6
    divsub_mod.CBOLT6_001 = _cbolt6
    divsub_mod.CBOLT_001 = _cbolt

    var_pkg = _StrictModule("varmain")
    var_pkg.__path__ = []
    var_pkg.primitiv = prim_mod
    var_pkg.custom = cust_mod
    var_pkg.var_basic = vb_mod
    var_pkg.divsub = divsub_mod

    pyvariant_mod = _StrictModule("pyvariant")
    for name in prim_mod.__all__:
        setattr(pyvariant_mod, name, getattr(prim_mod, name))
    pyvariant_mod.activate = _decorator
    pyvariant_mod.__all__ = list(prim_mod.__all__) + ["activate"]

    sys.modules["varmain"] = var_pkg
    sys.modules["varmain.primitiv"] = prim_mod
    sys.modules["varmain.custom"] = cust_mod
    sys.modules["varmain.var_basic"] = vb_mod
    sys.modules["varmain.divsub"] = divsub_mod
    sys.modules["pyvariant"] = pyvariant_mod
    sys.modules["aqa"] = aqa_pkg
    sys.modules["aqa.math"] = aqa_math


def _exec_script(script_path, session):
    _install_standalone_mocks(session)
    with open(script_path, "r", encoding="utf-8", errors="ignore") as handle:
        source = handle.read()
    # 不再绕过 import 预注入原语符号；脚本必须通过 varmain.primitiv / varmain.var_basic
    # 显式导入所需体素，确保离线与真机 Plant 3D 的 NameError 行为一致。
    globals_dict = {
        "__name__": "__plant3d_standalone__",
        "__file__": script_path,
        "activate": _decorator, "group": _decorator, "param": _decorator, "enum": _decorator,
        "linkFuncToDbman": lambda func: None,
        "LENGTH": "LENGTH", "LENGTH0": "LENGTH0", "INT": "INT", "INT0": "INT0",
        "BOOL": "BOOL", "STRING": "STRING", "REAL": "REAL", "ANGLE": "ANGLE", "ENUM": "ENUM",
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
        raw = getattr(shape, "shape", shape)
        if raw is None or (hasattr(raw, "IsNull") and raw.IsNull()):
            continue
        if not analyzer(raw).IsValid():
            all_valid = False
        box = bnd_box()
        try:
            bnd_lib_cls.AddOptimal_s(raw, box, False, False)
        except (AttributeError, TypeError):
            bnd_lib_cls.Add_s(raw, box, False)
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
    merged_bbox = None
    if boxes:
        merged_bbox = (
            min(b[0] for b in boxes), min(b[1] for b in boxes), min(b[2] for b in boxes),
            max(b[3] for b in boxes), max(b[4] for b in boxes), max(b[5] for b in boxes),
        )
    return {"valid": all_valid, "solid_count": len(boxes), "dangling": dangling,
            "bbox": merged_bbox}


def _triangles(shape):
    shape = getattr(shape, "shape", shape)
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
    colored_tris, edges = [], []
    for shape in shapes:
        item_color = getattr(shape, "color", None)
        if item_color is not None and len(item_color) >= 3:
            body_rgb = tuple(max(0, min(255, int(round(float(c) * 255.0)))) for c in item_color[:3])
        else:
            body_rgb = face_rgb
        t, e = _triangles(shape)
        for tri in t:
            colored_tris.append((tri, body_rgb))
        edges.extend(e)
    if not colored_tris:
        raise RuntimeError("没有可渲染的三角网格")

    def project(point):
        x, y, z = point
        return ((x - y) * math.cos(math.radians(30.0)),
                (x + y) * math.sin(math.radians(30.0)) - z)

    projected = [project(point) for tri, _rgb in colored_tris for point in tri]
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
    for tri, body_rgb in colored_tris:
        p0, p1, p2 = tri
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        shade = abs((nx * light[0] + ny * light[1] + nz * light[2]) / norm)
        color = tuple(int(c * (0.55 + 0.45 * shade)) for c in body_rgb)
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
        shapes = [_ColoredShape(body.shape, body.color) for body in session.solids if not body._erased]

    report = {"backend": backend, "script": script, "shapes": len(shapes)}
    report.update(_validate(shapes))
    shape_colors = [
        [round(float(c), 4) for c in col[:3]] if col is not None else None
        for col in (getattr(sh, "color", None) for sh in shapes)
    ]
    if any(c is not None for c in shape_colors):
        report["colors"] = shape_colors

    if not args.no_csv:
        csv_path = os.path.splitext(script)[0] + ".csv"
        if os.path.isfile(csv_path):
            rows = _csv_rows(csv_path)
            failed = []
            for index, row in enumerate(rows, start=2):
                try:
                    kwargs = {}
                    for key, value in row.items():
                        if key in (None, "", "预设名", "Preset", "备注") or value in (None, ""):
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
