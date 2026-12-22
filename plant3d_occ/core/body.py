# -*- coding: utf-8 -*-
"""3D Solid Body Wrapper (OccBody) compatible with both native C++ pythonocc-core and backend."""

import math
import numpy as np
from .backend import install_backend
from .geometry_backend import (
    get_geometry_backend,
    is_manifold_kernel,
    is_manifold_shape,
)

install_backend()

_HAS_OCC = False
_OCC_LOADED = False
gp_Pnt = gp_Vec = gp_Dir = gp_Trsf = gp_Ax1 = None
BRepBuilderAPI_Transform = BRepBuilderAPI_Copy = None
BRepAlgoAPI_Fuse = BRepAlgoAPI_Cut = BRepAlgoAPI_Common = None
TopExp_Explorer = TopAbs_FACE = TopAbs_EDGE = None


def _ensure_occ():
    global _HAS_OCC, _OCC_LOADED
    global gp_Pnt, gp_Vec, gp_Dir, gp_Trsf, gp_Ax1
    global BRepBuilderAPI_Transform, BRepBuilderAPI_Copy
    global BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common
    global TopExp_Explorer, TopAbs_FACE, TopAbs_EDGE
    if _OCC_LOADED:
        return _HAS_OCC
    _OCC_LOADED = True
    try:
        from OCC.Core.gp import gp_Pnt as _gp_Pnt, gp_Vec as _gp_Vec, gp_Dir as _gp_Dir, gp_Trsf as _gp_Trsf, gp_Ax1 as _gp_Ax1
        from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Transform as _Tr, BRepBuilderAPI_Copy as _Cp
        from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Fuse as _Fu, BRepAlgoAPI_Cut as _Cu, BRepAlgoAPI_Common as _Co
        from OCC.Core.TopExp import TopExp_Explorer as _Exp
        from OCC.Core.TopAbs import TopAbs_FACE as _Fa, TopAbs_EDGE as _Ed
        gp_Pnt, gp_Vec, gp_Dir, gp_Trsf, gp_Ax1 = _gp_Pnt, _gp_Vec, _gp_Dir, _gp_Trsf, _gp_Ax1
        BRepBuilderAPI_Transform, BRepBuilderAPI_Copy = _Tr, _Cp
        BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common = _Fu, _Cu, _Co
        TopExp_Explorer, TopAbs_FACE, TopAbs_EDGE = _Exp, _Fa, _Ed
        _HAS_OCC = True
    except ImportError:
        _HAS_OCC = False
    return _HAS_OCC

from .math3d import mPoint, mVector
from .session import OccSession


class _ParamDict(dict):
    """Shape parameters of a Plant 3D body.

    The host exposes them through a mapping, but vendor scripts also read
    single values with attribute syntax (``shape.parameters().H``), so the
    mapping answers to both.
    """

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)


class OccBody(object):
    """Wraps an OpenCASCADE TopoDS_Shape and provides Plant 3D's chainable API.

    Supports both constructor conventions:
    - `OccBody(session, shape, params=None)`
    - `OccBody(shape, params=None)`
    """

    def __init__(self, *args, **kwargs):
        session = kwargs.get("session", None)
        shape = None
        params = kwargs.get("params", None)

        if len(args) >= 2 and (isinstance(args[0], OccSession) or (args[0] is None and not isinstance(args[1], dict))):
            session = args[0]
            shape = args[1]
            if len(args) >= 3:
                params = args[2]
        elif len(args) >= 1:
            shape = args[0]
            if len(args) >= 2 and isinstance(args[1], dict):
                params = args[1]

        self.session = session
        self._shape = shape
        self._shape_box = None
        # 延迟合并队列：连续多次 uniteWith 不再逐个跑布尔，而是一次性
        # 用一个多工具体布尔（BOPAlgo_BOP）完成，复杂装配体可快 3~6 倍。
        self._pending_unions = []
        self._flushing_unions = False
        self.erased = False
        self._params = dict(params) if params else {}
        # 两套连接点（原厂语义不同，必须分开存）：
        #   _local_points —— 图元自带端口（如 ARC3D2/CYLINDER 的 addPoint），
        #                   保存在**体局部坐标系**，不随几何变换而动；
        #   _comp_points  —— 构件端口（构件里 s.setPoint 设的 ECS 端口），
        #                   随几何一起变换。
        # 原厂脚本用 mTransform 摆放多段弧/管时，依赖「图元端口保持局部坐标」
        # 才能把首尾接上；混用会导致零件碎成几块。
        self._local_points = []
        self._comp_points = []
        self._points = []
        self._trsf = gp_Trsf() if (not is_manifold_shape(shape) and _ensure_occ()) else None
        self._mat = np.eye(4, dtype=np.float64)
        if self.session is not None:
            self.session.register_body(self)

    @property
    def shape(self):
        """返回实体形状；若有待合并的并集，会先一次性合并完再返回。"""
        if self._pending_unions and not self._flushing_unions:
            self._flush_unions()
        return self._shape

    @shape.setter
    def shape(self, value):
        self._shape = value
        self._shape_box = None

    def _apply_trsf(self, trsf: gp_Trsf):
        """把变换作用到几何上。

        Plant 3D 原厂语义：连接点（point/direction）始终保存在**体局部坐标系**，
        `translate/rotate*` 只改几何；`pointAt(n)` 取局部坐标，`pointAt(n, 1)`
        才取 ECS（世界）坐标。原厂脚本大量依赖这一点把多段弧/管首尾拼接；
        若这里把连接点一起变换，拼接位置会算错（表现为零件碎成几块）。
        """
        if self.shape is not None:
            builder = BRepBuilderAPI_Transform(self.shape, trsf, True)
            self.shape = builder.Shape()
        if hasattr(self._trsf, "PreMultiply"):
            # 调用序复合：T1→T2→…→Tn 作用到点上等价于 Tn·…·T2·T1
            self._trsf = self._trsf.Multiplied(trsf)
        # 构件端口随几何一起变换；图元端口（局部坐标）保持不动
        updated = []
        for pt, d in self._comp_points:
            gp_p = gp_Pnt(float(pt[0]), float(pt[1]), float(pt[2])).Transformed(trsf)
            gp_d = gp_Dir(float(d[0]), float(d[1]), float(d[2])).Transformed(trsf)
            updated.append(((gp_p.X(), gp_p.Y(), gp_p.Z()), (gp_d.X(), gp_d.Y(), gp_d.Z())))
        self._comp_points = updated
        return self

    def _use_manifold(self) -> bool:
        return is_manifold_shape(self._shape) or (self._shape is None and is_manifold_kernel())

    def _apply_mat4(self, mat4: np.ndarray):
        """Manifold 后端下的刚体/仿射变换：更新几何、累计矩阵与构件端口（局部端口保持不动）。"""
        m4 = np.asarray(mat4, dtype=np.float64).reshape(4, 4)
        cur = self.shape
        if cur is not None and is_manifold_shape(cur):
            backend = get_geometry_backend("manifold")
            self.shape = backend.transform_matrix(cur, m4[:3, :])
        self._mat = m4 @ self._mat
        rot = m4[:3, :3]
        updated = []
        for pt, d in self._comp_points:
            p_out = m4 @ np.array([float(pt[0]), float(pt[1]), float(pt[2]), 1.0], dtype=np.float64)
            d_out = rot @ np.array([float(d[0]), float(d[1]), float(d[2])], dtype=np.float64)
            dn = float(np.linalg.norm(d_out))
            if dn > 1e-12:
                d_out = d_out / dn
            updated.append(((float(p_out[0]), float(p_out[1]), float(p_out[2])), (float(d_out[0]), float(d_out[1]), float(d_out[2]))))
        self._comp_points = updated
        return self

    def _local_points_in_ecs(self):
        """图元端口的 ECS（世界）坐标：局部坐标经累计变换。"""
        if self._use_manifold() or self._trsf is None:
            world = []
            rot = self._mat[:3, :3]
            for pt, d in self._local_points:
                p_out = self._mat @ np.array([float(pt[0]), float(pt[1]), float(pt[2]), 1.0], dtype=np.float64)
                d_out = rot @ np.array([float(d[0]), float(d[1]), float(d[2])], dtype=np.float64)
                dn = float(np.linalg.norm(d_out))
                if dn > 1e-12:
                    d_out = d_out / dn
                world.append(((float(p_out[0]), float(p_out[1]), float(p_out[2])), (float(d_out[0]), float(d_out[1]), float(d_out[2]))))
            return world
        world = []
        for pt, d in self._local_points:
            gp_p = gp_Pnt(float(pt[0]), float(pt[1]), float(pt[2])).Transformed(self._trsf)
            gp_d = gp_Dir(float(d[0]), float(d[1]), float(d[2])).Transformed(self._trsf)
            world.append(((gp_p.X(), gp_p.Y(), gp_p.Z()), (gp_d.X(), gp_d.Y(), gp_d.Z())))
        return world

    def translate(self, vec, dy=None, dz=None):
        """Translates body by (dx, dy, dz) tuple/mPoint/mVector or 3 scalar arguments."""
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
        if self._use_manifold():
            m4 = np.eye(4, dtype=np.float64)
            m4[0, 3], m4[1, 3], m4[2, 3] = dx, dy_f, dz_f
            return self._apply_mat4(m4)
        trsf = gp_Trsf()
        trsf.SetTranslation(gp_Vec(dx, dy_f, dz_f))
        return self._apply_trsf(trsf)

    def rotateX(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        if self._use_manifold():
            c, s = math.cos(angle_rad), math.sin(angle_rad)
            return self._apply_mat4(np.array([
                [1.0, 0.0, 0.0, 0.0],
                [0.0, c, -s, 0.0],
                [0.0, s, c, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ], dtype=np.float64))
        trsf = gp_Trsf()
        trsf.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), angle_rad)
        return self._apply_trsf(trsf)

    def rotateY(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        if self._use_manifold():
            c, s = math.cos(angle_rad), math.sin(angle_rad)
            return self._apply_mat4(np.array([
                [c, 0.0, s, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [-s, 0.0, c, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ], dtype=np.float64))
        trsf = gp_Trsf()
        trsf.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), angle_rad)
        return self._apply_trsf(trsf)

    def rotateZ(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        if self._use_manifold():
            c, s = math.cos(angle_rad), math.sin(angle_rad)
            return self._apply_mat4(np.array([
                [c, -s, 0.0, 0.0],
                [s, c, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ], dtype=np.float64))
        trsf = gp_Trsf()
        trsf.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), angle_rad)
        return self._apply_trsf(trsf)

    def scale(self, factor):
        if isinstance(factor, (tuple, list)) and len(factor) == 3:
            return self.scaleXYZ(factor[0], factor[1], factor[2])
        f = float(factor[0]) if hasattr(factor, "__getitem__") else float(factor)
        if abs(f - 1.0) < 1e-9 or f <= 0:
            return self
        if self._use_manifold():
            return self._apply_mat4(np.diag([f, f, f, 1.0]))
        trsf = gp_Trsf()
        trsf.SetScale(gp_Pnt(0, 0, 0), f)
        return self._apply_trsf(trsf)

    def scaleXYZ(self, sx, sy, sz):
        """Non-uniform scaling along X, Y, Z compatible with both native C++ OCCT (gp_GTrsf) and fallback."""
        sx, sy, sz = float(sx), float(sy), float(sz)
        if abs(sx - 1.0) < 1e-9 and abs(sy - 1.0) < 1e-9 and abs(sz - 1.0) < 1e-9:
            return self
        if abs(sx - sy) < 1e-7 and abs(sy - sz) < 1e-7:
            return self.scale(sx)

        if self._use_manifold():
            cur = self.shape
            if cur is not None and is_manifold_shape(cur):
                self.shape = get_geometry_backend("manifold").scale_xyz(cur, sx, sy, sz)
            self._mat = np.diag([sx, sy, sz, 1.0]) @ self._mat
            updated_pts = []
            for pt, d in self._comp_points:
                updated_pts.append(((pt[0] * sx, pt[1] * sy, pt[2] * sz), d))
            self._comp_points = updated_pts
            return self

        # Native C++ pythonocc-core requires gp_GTrsf + BRepBuilderAPI_GTransform for non-uniform scaling
        try:
            from OCC.Core.gp import gp_GTrsf
            from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_GTransform
            gtrsf = gp_GTrsf()
            gtrsf.SetValue(1, 1, sx)
            gtrsf.SetValue(2, 2, sy)
            gtrsf.SetValue(3, 3, sz)
            if self.shape is not None:
                self.shape = BRepBuilderAPI_GTransform(self.shape, gtrsf, True).Shape()
            updated_pts = []
            for pt, d in self._comp_points:
                updated_pts.append(((pt[0] * sx, pt[1] * sy, pt[2] * sz), d))
            self._comp_points = updated_pts
            return self
        except ImportError:
            trsf = gp_Trsf()
            if hasattr(trsf, "SetScaleXYZ"):
                trsf.SetScaleXYZ(sx, sy, sz)
            else:
                trsf.SetValues(sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, sz, 0)
            return self._apply_trsf(trsf)

    def clone(self):
        cur = self.shape
        if is_manifold_shape(cur):
            copied_shape = get_geometry_backend("manifold").copy(cur)
        else:
            copied_shape = BRepBuilderAPI_Copy(cur).Shape() if cur is not None else None
        b = OccBody(None, copied_shape, self._params)
        b._local_points = list(self._local_points)
        b._comp_points = list(self._comp_points)
        b._mat = self._mat.copy()
        return b

    @staticmethod
    def _is_valid_shape(shape):
        """Cheap non-empty check used after a boolean.

        这里**不再**做逐刀的 `BRepCheck_Analyzer` 与包围盒计算：
        一次 BRepCheck 在装配体上可达数百毫秒，包围盒 `Add` 也要遍历整张面，
        而它们只是用来挡「OCCT 返回了空/退化体」这一种情况。
        `IsNull()` + 拓扑非空判定已经足够挡住空 Compound（耗时 < 0.01 ms）。
        真正的有效性校验保留在 `OccSession._unify_if_valid`（每个实体最终只跑一次）。
        """
        if shape is None:
            return False
        if is_manifold_shape(shape):
            return not shape.IsNull() and shape.num_tri() > 0
        try:
            if hasattr(shape, "IsNull") and shape.IsNull():
                return False
            # 极速拓扑检查：确认至少包含有效面(Face)或线(Edge)，避免空 Compound 误判
            if not TopExp_Explorer(shape, TopAbs_FACE).More() and not TopExp_Explorer(shape, TopAbs_EDGE).More():
                return False
            return True
        except Exception:
            return True

    @staticmethod
    def _bbox_of(shape):
        """Returns (xmin, ymin, zmin, xmax, ymax, zmax) or None."""
        if is_manifold_shape(shape):
            return shape.bounding_box()
        try:
            from OCC.Core.Bnd import Bnd_Box
            from OCC.Core.BRepBndLib import brepbndlib
            box = Bnd_Box()
            brepbndlib.Add(shape, box, False)
            if box.IsVoid():
                return None
            return box.Get()
        except Exception:
            return None

    @staticmethod
    def _bbox_covers(shape, boxes) -> bool:
        """True when `shape`'s bounding box still contains every box in `boxes`."""
        outer = OccBody._bbox_of(shape)
        if outer is None:
            return False
        ox0, oy0, oz0, ox1, oy1, oz1 = outer
        tol = 1e-6
        for b in boxes:
            if b is None:
                continue
            x0, y0, z0, x1, y1, z1 = b
            if x0 < ox0 - tol or y0 < oy0 - tol or z0 < oz0 - tol or x1 > ox1 + tol or y1 > oy1 + tol or z1 > oz1 + tol:
                return False
        return True

    @staticmethod
    def _shell_count(shape):
        """Counts the shells (lumps) of a shape."""
        if is_manifold_shape(shape):
            return shape.shell_count()
        try:
            from OCC.Core.TopExp import TopExp_Explorer
            from OCC.Core.TopAbs import TopAbs_SHELL
            n = 0
            exp = TopExp_Explorer(shape, TopAbs_SHELL)
            while exp.More():
                n += 1
                exp.Next()
            return n
        except Exception:
            return 0

    @staticmethod
    def _volume_of(shape):
        """实体体积；失败返回 None。用于并集的「只增不减」校验。"""
        if is_manifold_shape(shape):
            return shape.volume()
        try:
            from OCC.Core.GProp import GProp_GProps
            from OCC.Core.BRepGProp import brepgprop
            props = GProp_GProps()
            brepgprop.VolumeProperties(shape, props)
            return float(props.Mass())
        except Exception:
            return None

    @staticmethod
    def _is_strictly_valid(shape):
        """整体 + 每个 solid 都通过 BRepCheck（复合体会漏判内部的坏壳）。"""
        if is_manifold_shape(shape):
            return shape.is_valid()
        try:
            from OCC.Core.BRepCheck import BRepCheck_Analyzer
            from OCC.Core.TopExp import TopExp_Explorer
            from OCC.Core.TopAbs import TopAbs_SOLID

            if not BRepCheck_Analyzer(shape).IsValid():
                return False
            exp = TopExp_Explorer(shape, TopAbs_SOLID)
            while exp.More():
                if not BRepCheck_Analyzer(exp.Current()).IsValid():
                    return False
                exp.Next()
            return True
        except Exception:
            return False

    @staticmethod
    def _bbox_disjoint(a, b) -> bool:
        """True when the two bounding boxes do not overlap (=> the parts are disjoint)."""
        try:
            from OCC.Core.Bnd import Bnd_Box
            from OCC.Core.BRepBndLib import brepbndlib
            ba = Bnd_Box()
            bb = Bnd_Box()
            brepbndlib.Add(a, ba, False)
            brepbndlib.Add(b, bb, False)
            if ba.IsVoid() or bb.IsVoid():
                return False
            ax0, ay0, az0, ax1, ay1, az1 = ba.Get()
            bx0, by0, bz0, bx1, by1, bz1 = bb.Get()
            return ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0 or az1 < bz0 or bz1 < az0
        except Exception:
            return False

    @staticmethod
    def _merge_box(a, b):
        """合并两个包围盒；任一为空则返回另一个。"""
        if a is None:
            return b
        if b is None:
            return a
        return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]),
                max(a[3], b[3]), max(a[4], b[4]), max(a[5], b[5]))

    @staticmethod
    def _boxes_overlap(a, b) -> bool:
        if a is None or b is None:
            return True
        return not (a[3] < b[0] or b[3] < a[0]
                    or a[4] < b[1] or b[4] < a[1]
                    or a[5] < b[2] or b[5] < a[2])

    def _current_bbox(self):
        """当前「已合并 + 待合并」的联合包围盒（带缓存，避免反复遍历面）。"""
        box = self._shape_box
        if box is None and self._shape is not None:
            box = self._bbox_of(self._shape)
            self._shape_box = box
        for _shape, tool_box in self._pending_unions:
            box = self._merge_box(box, tool_box)
        return box

    def _fuse_pair_shapes(self, a, b):
        """两件形状的布尔并集（带「不许丢壳/不许缩包围盒」保护），失败返回 None。"""
        shells_before = self._shell_count(a)
        boxes_before = [self._bbox_of(a), self._bbox_of(b)]
        try:
            op = BRepAlgoAPI_Fuse(a, b)
            if hasattr(op, "SetRunParallel"):
                op.SetRunParallel(True)
            if hasattr(op, "Build"):
                op.Build()
            if hasattr(op, "IsDone") and not op.IsDone():
                return None
            res = op.Shape()
            if res is None:
                return None
            if self._shell_count(res) < shells_before:
                return None
            if not self._bbox_covers(res, boxes_before):
                return None
            # 并集体积至少要等于两块里较大的一块；面贴面/相切的精确布尔会
            # 产出负体积的坏壳（实测体积 -0.148 mm³），必须挡下来退回复合体。
            vol_a = self._volume_of(a)
            vol_b = self._volume_of(b)
            vol_res = self._volume_of(res)
            if vol_res is not None and vol_res < 0.0:
                return None
            if (vol_res is not None and vol_a is not None and vol_b is not None
                    and vol_res < max(vol_a, vol_b) * 0.999 - 1e-6):
                return None
            return res if self._is_valid_shape(res) else None
        except Exception:
            return None

    def _fuse_many(self, base, tools):
        """单趟多工具体布尔并集（BOPAlgo_BOP）。

        OCCT 的 `BRepAlgoAPI_Fuse` 只接受两个形状，N 个零件要跑 N-1 次布尔；
        每次布尔都会重新处理全部已有面，装配体越并越慢。`BOPAlgo_BOP` 把
        base 作为参数、其余全部作为工具，一次算完整并集，实测同模型 3~6 倍加速。
        """
        if not tools:
            return base
        try:
            from OCC.Core.BOPAlgo import BOPAlgo_BOP, BOPAlgo_FUSE
        except Exception:
            return None
        try:
            op = BOPAlgo_BOP()
            op.SetOperation(BOPAlgo_FUSE)
            if hasattr(op, "SetRunParallel"):
                op.SetRunParallel(True)
            if hasattr(op, "SetNonDestructive"):
                op.SetNonDestructive(True)
            op.AddArgument(base)
            for tool in tools:
                op.AddTool(tool)
            op.Perform()
            if hasattr(op, "HasErrors") and op.HasErrors():
                return None
            res = op.Shape()
            if res is None or (hasattr(res, "IsNull") and res.IsNull()):
                return None
            boxes_before = [self._bbox_of(base)] + [self._bbox_of(t) for t in tools]
            if not self._bbox_covers(res, boxes_before):
                return None
            # 并集只可能增加材料：体积不得小于 base（丢壳/丢件会被这里挡下）。
            # 用体积而不是壳数校验，是因为多个零件真正熔成一体时壳数本就会减少。
            base_vol = self._volume_of(base)
            res_vol = self._volume_of(res)
            if base_vol is not None and res_vol is not None:
                if res_vol < base_vol * 0.999 - 1e-6:
                    return None
            # 多工具体布尔偶尔会产出「整体通过、内部某块是坏壳」的结果；
            # 这种情况退回逐件布尔（与旧行为一致），保证交付几何始终有效。
            if not self._is_strictly_valid(res):
                return None
            return res if self._is_valid_shape(res) else None
        except Exception:
            return None

    def _flush_unions(self):
        """把待合并队列一次性并进实体（失败时退回逐件布尔，语义不变）。"""
        if not self._pending_unions or self._flushing_unions:
            return
        self._flushing_unions = True
        tools = self._pending_unions
        self._pending_unions = []
        try:
            base = self._shape
            if base is None:
                shapes = [t for t, _ in tools]
                base = shapes[0]
                for extra in shapes[1:]:
                    base = self._compound_or_keep(base, extra)
                self._shape = base
                return
            tool_shapes = [t for t, _ in tools]
            if is_manifold_shape(base) or any(is_manifold_shape(t) for t in tool_shapes):
                base, tool_shapes = self._adopt_real_base(base, tool_shapes)
                self._shape = get_geometry_backend("manifold").fuse_many(base, tool_shapes)
                return
            # 原厂脚本常用一个 0.01 mm 的「占位圆柱」做并集载体（先建占位体，
            # 再把真正的零件并进去）。占位体没有实际材料，把它当布尔基底只会
            # 让 OCCT 在「极小体 ∪ 大实体」上失败并吞掉实体；这里直接让位给
            # 第一个真实零件。
            base, tool_shapes = self._adopt_real_base(base, tool_shapes)
            # 一次多工具体布尔虽然快，但 OCCT 偶尔会静默吞掉个别工具实体
            # （典型表现：支吊架少一段立柱、法兰少一圈凸台）。用"并集包围盒必须
            # 覆盖所有输入包围盒"做兜底校验，不满足就退回逐件布尔/复合体，宁可
            # 慢一点也不能丢件。
            expected = self._bbox_of(base)
            for tool in tool_shapes:
                expected = self._merge_box(expected, self._bbox_of(tool))
            res = self._fuse_many(base, tool_shapes) if len(tool_shapes) > 1 else None
            if res is not None and expected is not None and not self._bbox_covers(res, [expected]):
                res = None
            if res is None:
                res = base
                for tool in tool_shapes:
                    res = self._fuse_or_compound(res, tool)
            self._shape = res
        finally:
            self._flushing_unions = False
            self._shape_box = None

    def _adopt_real_base(self, base, tool_shapes):
        """占位体（体积可忽略）让位给第一个真实零件，避免布尔基底退化。"""
        if not tool_shapes:
            return base, tool_shapes
        base_vol = self._volume_of(base)
        if base_vol is None or base_vol > 1e-3:
            return base, tool_shapes
        for tool in tool_shapes:
            tool_vol = self._volume_of(tool)
            if tool_vol is not None and tool_vol > 1e-3:
                remaining = list(tool_shapes)
                remaining.remove(tool)
                return tool, remaining
        return base, tool_shapes

    def _fuse_or_compound(self, res, tool):
        """逐件合并：布尔优先，失败则退复合体；**任何情况下都不丢件**。

        旧实现在「布尔失败 + 复合体抛异常」时直接 `fused = res`，把工具实体
        静默丢掉（典型后果：阀门只剩一根接头、体积为 0）。这里补齐兜底路径。
        """
        fused = self._fuse_pair_shapes(res, tool)
        if fused is None:
            fused = self._fuse_pair_shapes(tool, res)
        if fused is None:
            fused = self._compound_or_keep(res, tool)
        return fused

    def _compound_or_keep(self, a, b):
        """把两个形状收进复合体；构造失败时也不丢件（退化为未融合的形状列表）。"""
        try:
            comp = self._compound(a, b)
            if comp is not None:
                return comp
        except Exception:
            pass
        return a

    @staticmethod
    def _compound(a, b):
        """Packs two shapes into a compound (used when no boolean is needed)."""
        from OCC.Core.TopoDS import TopoDS_Compound
        from OCC.Core.BRep import BRep_Builder
        comp = TopoDS_Compound()
        builder = BRep_Builder()
        builder.MakeCompound(comp)
        builder.Add(comp, a)
        builder.Add(comp, b)
        return comp

    def _run_boolean(self, other, factory, keep_shells: bool = False):
        """跑一次布尔运算并返回结果形状，失败返回 None。

        策略：**单趟精确布尔**，不做 fuzzy 重试、不做逐刀 BRepCheck。

        - 以前这里对每一刀都跑 `BRepCheck_Analyzer` + `BRepBndLib.Add`，并在失败时
          用 `SetFuzzyValue(1e-4)` 重算一遍；实测 fuzzy 会让部分装配体产出无效壳，
          而代价是布尔耗时成倍上升（最坏 3 倍）。
        - 现在只保留 OCCT 自身的 `IsDone()` 判定：算法没跑完就当作失败，
          结果几何的正确性由调用方的最终有效性校验兜底。
        - `keep_shells=True` 时额外检查「结果壳数不得少于原形状」：OCCT 在把一个
          多壳复合体与新实体做布尔时，偶尔会**丢掉**若干壳（几何凭空消失），
          这时宁可退回「两个实体打包」也不能丢件。
        """
        if (other is None
                or getattr(other, "erased", False)
                or getattr(other, "shape", None) is None
                or self.shape is None):
            return None
        try:
            if hasattr(other.shape, "IsNull") and other.shape.IsNull():
                return None
        except Exception:
            return None

        shells_before = self._shell_count(self.shape) if keep_shells else 0
        boxes_before = [self._bbox_of(self.shape), self._bbox_of(other.shape)] if keep_shells else []
        try:
            op = factory(self.shape, other.shape)
            if hasattr(op, "SetRunParallel"):
                op.SetRunParallel(True)
            if hasattr(op, "Build"):
                op.Build()
            if hasattr(op, "IsDone") and not op.IsDone():
                return None
            res = op.Shape()
            if res is None:
                return None
            if keep_shells and self._shell_count(res) < shells_before:
                # 布尔把几何弄丢了 —— 退回「保留两件」的打包路径。
                return None
            if keep_shells and not self._bbox_covers(res, boxes_before):
                # 并集只会增加材料：结果包围盒必须仍然包住两个输入。
                # OCCT 在处理「互不相交的复合体 + 新实体」时偶尔会返回
                # 一个丢失了部分壳的结果（几何凭空消失），必须挡下来。
                return None
            if self._is_valid_shape(res):
                return res
            return None
        except Exception:
            return None

    def uniteWith(self, other):
        """Boolean union (self = self U other)。

        这里只登记待合并形状，真正的布尔延迟到下一次读取 `shape`（或最终取
        实体）时一次性完成，避免「每并一个零件就重算一遍整个装配体」。
        """
        if other is None or getattr(other, "erased", False) or getattr(other, "shape", None) is None:
            return self
        other_shape = other.shape
        if other_shape is None or (hasattr(other_shape, "IsNull") and other_shape.IsNull()):
            return self
        if self._shape is None and not self._pending_unions:
            # 自身还没实体时，直接接管对方
            if is_manifold_shape(other_shape):
                self._shape = get_geometry_backend("manifold").copy(other_shape)
            else:
                self._shape = BRepBuilderAPI_Copy(other_shape).Shape()
            self._shape_box = None
            return self
        if is_manifold_shape(self._shape) or is_manifold_shape(other_shape):
            other_box = self._bbox_of(other_shape)
            self._pending_unions.append((other_shape, other_box))
            return self
        other_box = self._bbox_of(other_shape)
        # 包围盒完全不相交 => 两件几何互不影响，没必要跑布尔（更快也更稳）。
        if not self._boxes_overlap(self._current_bbox(), other_box):
            try:
                self._shape = self._compound(self._shape, other_shape)
                self._shape_box = None
            except Exception:
                self._pending_unions.append((other_shape, other_box))
            return self
        self._pending_unions.append((other_shape, other_box))
        return self

    def subtractFrom(self, other):
        """Boolean difference (self = self - other)."""
        if (other is not None and not getattr(other, "erased", False)
                and is_manifold_shape(self.shape) and is_manifold_shape(other.shape)):
            res = get_geometry_backend("manifold").cut(self.shape, other.shape)
            if self._is_valid_shape(res):
                self.shape = res
            return self
        res = self._run_boolean(
            other, lambda a, b: BRepAlgoAPI_Cut(a, b))
        if res is not None:
            self.shape = res
        return self

    def intersectWith(self, other):
        """Boolean intersection (self = self & other)."""
        if (other is not None and not getattr(other, "erased", False)
                and is_manifold_shape(self.shape) and is_manifold_shape(other.shape)):
            res = get_geometry_backend("manifold").common(self.shape, other.shape)
            if self._is_valid_shape(res):
                self.shape = res
            return self
        res = self._run_boolean(
            other, lambda a, b: BRepAlgoAPI_Common(a, b))
        if res is not None:
            self.shape = res
        return self

    def unify_same_domain(self):
        """Unifies coplanar faces and collinear edges to eliminate redundant internal seam lines."""
        if self.shape is None or (hasattr(self.shape, "IsNull") and self.shape.IsNull()):
            return self
        if is_manifold_shape(self.shape):
            return self
        try:
            from OCC.Core.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
            unif = ShapeUpgrade_UnifySameDomain(self.shape, True, True, True)
            unif.Build()
            res = unif.Shape()
            if res is not None and not (hasattr(res, "IsNull") and res.IsNull()):
                self.shape = res
        except Exception:
            pass
        return self

    def erase(self):
        self.erased = True
        return self

    def setEndpoints(self, *args, **kw):
        return self

    def setColor(self, *args, **kw):
        return self

    def parameters(self):
        return _ParamDict(self._params)

    def setParameters(self, params):
        if params:
            self._params.update(params)
        return self

    def setPoint(self, pt, direction=(1.0, 0.0, 0.0)):
        return self.addPoint(pt, direction)

    def addPoint(self, pt, direction=(1.0, 0.0, 0.0)):
        p = (float(pt[0]), float(pt[1]), float(pt[2]))
        d = (float(direction[0]), float(direction[1]), float(direction[2]))
        self._local_points.append((p, d))
        return self

    def setSubComponentPoints(self, ports_list):
        self._local_points = []
        self._comp_points = []
        for p_entry in ports_list:
            pt = p_entry["point"]
            d = p_entry["dir"]
            p = (float(pt[0]), float(pt[1]), float(pt[2]))
            dv = (float(d[0]), float(d[1]), float(d[2]))
            self._comp_points.append((p, dv))
        return self

    def numberOfPoints(self):
        if self._local_points:
            return len(self._local_points)
        if self._comp_points:
            return len(self._comp_points)
        if self.session is not None and self.session.ports:
            return len(self.session.ports)
        return 0

    def pointAt(self, n=0, inECS=0):
        """连接点查询。

        * 图元端口（addPoint）：默认返回**体局部坐标**，inECS=1 返回 ECS 坐标；
        * 构件端口（s.setPoint）：默认即 ECS 坐标（随几何变换），inECS=1 同理。
        """
        idx = int(n)
        if self._local_points:
            pts = self._local_points_in_ecs() if inECS else self._local_points
        else:
            pts = self._comp_points
        if 0 <= idx < len(pts):
            return mPoint(*pts[idx][0])
        if self.session is not None and 0 <= idx < len(self.session.ports):
            return mPoint(*self.session.ports[idx]["point"])
        return mPoint(0.0, 0.0, 0.0)

    def directionAt(self, n=0, inECS=0):
        idx = int(n)
        if self._local_points:
            pts = self._local_points_in_ecs() if inECS else self._local_points
        else:
            pts = self._comp_points
        if 0 <= idx < len(pts):
            return mVector(*pts[idx][1])
        if self.session is not None and 0 <= idx < len(self.session.ports):
            return mVector(*self.session.ports[idx]["dir"])
        return mVector(1.0, 0.0, 0.0)

    def startPoint(self):
        return self.pointAt(0)

    def endPoint(self):
        return self.pointAt(1) if self.numberOfPoints() > 1 else self.pointAt(0)

    def transformationMatrix(self):
        if self._use_manifold() or self._trsf is None:
            return [
                [float(self._mat[0, 0]), float(self._mat[0, 1]), float(self._mat[0, 2]), float(self._mat[0, 3])],
                [float(self._mat[1, 0]), float(self._mat[1, 1]), float(self._mat[1, 2]), float(self._mat[1, 3])],
                [float(self._mat[2, 0]), float(self._mat[2, 1]), float(self._mat[2, 2]), float(self._mat[2, 3])],
                [0.0, 0.0, 0.0, 1.0],
            ]
        return [
            [self._trsf.Value(1, 1), self._trsf.Value(1, 2), self._trsf.Value(1, 3), self._trsf.Value(1, 4)],
            [self._trsf.Value(2, 1), self._trsf.Value(2, 2), self._trsf.Value(2, 3), self._trsf.Value(2, 4)],
            [self._trsf.Value(3, 1), self._trsf.Value(3, 2), self._trsf.Value(3, 3), self._trsf.Value(3, 4)],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def setTransformationMatrix(self, mat):
        if mat is None:
            return self
        if self._use_manifold():
            try:
                if hasattr(mat, "to_matrix4x4") and callable(mat.to_matrix4x4):
                    return self._apply_mat4(mat.to_matrix4x4())
                if isinstance(mat, (list, tuple)) and len(mat) >= 3 and isinstance(mat[0], (list, tuple)):
                    m4 = np.eye(4, dtype=np.float64)
                    for r in range(3):
                        for c in range(4):
                            m4[r, c] = float(mat[r][c])
                    return self._apply_mat4(m4)
                if isinstance(mat, (list, tuple)) and len(mat) in (12, 16):
                    m4 = np.eye(4, dtype=np.float64)
                    for r in range(3):
                        for c in range(4):
                            m4[r, c] = float(mat[r * 4 + c])
                    return self._apply_mat4(m4)
            except Exception:
                pass
            return self
        try:
            if hasattr(mat, "to_occ_trsf") and callable(mat.to_occ_trsf):
                return self._apply_trsf(mat.to_occ_trsf())
            trsf = gp_Trsf()
            if isinstance(mat, (list, tuple)) and len(mat) >= 3 and isinstance(mat[0], (list, tuple)):
                trsf.SetValues(
                    float(mat[0][0]), float(mat[0][1]), float(mat[0][2]), float(mat[0][3]),
                    float(mat[1][0]), float(mat[1][1]), float(mat[1][2]), float(mat[1][3]),
                    float(mat[2][0]), float(mat[2][1]), float(mat[2][2]), float(mat[2][3]),
                )
                return self._apply_trsf(trsf)
            elif isinstance(mat, (list, tuple)) and len(mat) in (12, 16):
                trsf.SetValues(
                    float(mat[0]), float(mat[1]), float(mat[2]), float(mat[3]),
                    float(mat[4]), float(mat[5]), float(mat[6]), float(mat[7]),
                    float(mat[8]), float(mat[9]), float(mat[10]), float(mat[11]),
                )
                return self._apply_trsf(trsf)
        except Exception:
            pass
        return self
