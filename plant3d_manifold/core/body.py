# -*- coding: utf-8 -*-
"""3D Solid Body Wrapper (ManifoldBody) backed solely by Manifold (`manifold3d`)."""

import math
import numpy as np
from .backend import install_backend
from .geometry_backend import (
    get_geometry_backend,
    is_manifold_shape,
)
from .math3d import mPoint, mVector
from .session import ManifoldSession
from .color import parse_aci_call

install_backend()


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


class ManifoldBody(object):
    """Wraps a ``ManifoldShape`` and provides Plant 3D's chainable API.

    Supports both constructor conventions:
    - `ManifoldBody(session, shape, params=None)`
    - `ManifoldBody(shape, params=None)`
    """

    def __init__(self, *args, **kwargs):
        session = kwargs.get("session", None)
        shape = None
        params = kwargs.get("params", None)

        if len(args) >= 2 and (isinstance(args[0], ManifoldSession) or (args[0] is None and not isinstance(args[1], dict))):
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
        self._pending_unions = []
        self._flushing_unions = False
        self.erased = False
        # Plant 3D 脚本 setColor 指定的颜色（归一化 (r, g, b) 0..1；None 表示未显式指定）
        self.color = None
        self._params = dict(params) if params else {}
        # 两套连接点（原厂语义不同，必须分开存）：
        #   _local_points —— 图元自带端口（如 ARC3D2/CYLINDER 的 addPoint），
        #                   保存在**体局部坐标系**，不随几何变换而动；
        #   _comp_points  —— 构件端口（构件里 s.setPoint 设的 ECS 端口），
        #                   随几何一起变换。
        self._local_points = []
        self._comp_points = []
        self._points = []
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

    def _apply_mat4(self, mat4: np.ndarray):
        """刚体/仿射变换：更新几何、累计矩阵与构件端口（局部端口保持不动）。"""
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
        m4 = np.eye(4, dtype=np.float64)
        m4[0, 3], m4[1, 3], m4[2, 3] = dx, dy_f, dz_f
        return self._apply_mat4(m4)

    def rotateX(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        return self._apply_mat4(np.array([
            [1.0, 0.0, 0.0, 0.0],
            [0.0, c, -s, 0.0],
            [0.0, s, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float64))

    def rotateY(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        return self._apply_mat4(np.array([
            [c, 0.0, s, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [-s, 0.0, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float64))

    def rotateZ(self, angle_deg):
        angle_rad = math.radians(float(angle_deg))
        if abs(angle_rad) < 1e-9:
            return self
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        return self._apply_mat4(np.array([
            [c, -s, 0.0, 0.0],
            [s, c, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float64))

    def scale(self, factor):
        if isinstance(factor, (tuple, list)) and len(factor) == 3:
            return self.scaleXYZ(factor[0], factor[1], factor[2])
        f = float(factor[0]) if hasattr(factor, "__getitem__") else float(factor)
        if abs(f - 1.0) < 1e-9 or f <= 0:
            return self
        return self._apply_mat4(np.diag([f, f, f, 1.0]))

    def scaleXYZ(self, sx, sy, sz):
        """Non-uniform scaling along X, Y, Z."""
        sx, sy, sz = float(sx), float(sy), float(sz)
        if abs(sx - 1.0) < 1e-9 and abs(sy - 1.0) < 1e-9 and abs(sz - 1.0) < 1e-9:
            return self
        if abs(sx - sy) < 1e-7 and abs(sy - sz) < 1e-7:
            return self.scale(sx)

        cur = self.shape
        if cur is not None and is_manifold_shape(cur):
            self.shape = get_geometry_backend("manifold").scale_xyz(cur, sx, sy, sz)
        self._mat = np.diag([sx, sy, sz, 1.0]) @ self._mat
        updated_pts = []
        for pt, d in self._comp_points:
            updated_pts.append(((pt[0] * sx, pt[1] * sy, pt[2] * sz), d))
        self._comp_points = updated_pts
        return self

    def clone(self):
        cur = self.shape
        copied_shape = get_geometry_backend("manifold").copy(cur) if is_manifold_shape(cur) else None
        b = ManifoldBody(None, copied_shape, self._params)
        b._local_points = list(self._local_points)
        b._comp_points = list(self._comp_points)
        b._mat = self._mat.copy()
        return b

    @staticmethod
    def _is_valid_shape(shape):
        """Non-empty ManifoldShape check."""
        if shape is None or not is_manifold_shape(shape):
            return False
        return not shape.IsNull() and shape.num_tri() > 0

    @staticmethod
    def _bbox_of(shape):
        """Returns (xmin, ymin, zmin, xmax, ymax, zmax) or None."""
        if is_manifold_shape(shape):
            return shape.bounding_box()
        return None

    @staticmethod
    def _bbox_covers(shape, boxes) -> bool:
        """True when `shape`'s bounding box still contains every box in `boxes`."""
        outer = ManifoldBody._bbox_of(shape)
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
        """Counts the shells (connected components) of a ManifoldShape."""
        if is_manifold_shape(shape):
            return shape.shell_count()
        return 0

    @staticmethod
    def _volume_of(shape):
        """实体体积；无效返回 None。"""
        if is_manifold_shape(shape):
            return shape.volume()
        return None

    @staticmethod
    def _is_strictly_valid(shape):
        """Manifold 水密性与非空校验。"""
        if is_manifold_shape(shape):
            return shape.is_valid()
        return False

    @staticmethod
    def _bbox_disjoint(a, b) -> bool:
        """True when the two bounding boxes do not overlap."""
        ba = ManifoldBody._bbox_of(a)
        bb = ManifoldBody._bbox_of(b)
        if ba is None or bb is None:
            return False
        return (ba[3] < bb[0] or bb[3] < ba[0]
                or ba[4] < bb[1] or bb[4] < ba[1]
                or ba[5] < bb[2] or bb[5] < ba[2])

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
        """当前「已合并 + 待合并」的联合包围盒（带缓存）。"""
        box = self._shape_box
        if box is None and self._shape is not None:
            box = self._bbox_of(self._shape)
            self._shape_box = box
        for _shape, tool_box in self._pending_unions:
            box = self._merge_box(box, tool_box)
        return box

    def _flush_unions(self):
        """把待合并队列一次性批量并进实体（Manifold batch_boolean）。"""
        if not self._pending_unions or self._flushing_unions:
            return
        self._flushing_unions = True
        tools = self._pending_unions
        self._pending_unions = []
        try:
            tool_shapes = [t for t, _ in tools if is_manifold_shape(t)]
            if not tool_shapes:
                return
            base = self._shape
            if base is None or not is_manifold_shape(base):
                base = tool_shapes[0]
                tool_shapes = tool_shapes[1:]
                if not tool_shapes:
                    self._shape = base
                    return
            base, tool_shapes = self._adopt_real_base(base, tool_shapes)
            self._shape = get_geometry_backend("manifold").fuse_many(base, tool_shapes)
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

    def uniteWith(self, other):
        """Boolean union (self = self U other)。"""
        if other is None or getattr(other, "erased", False) or getattr(other, "shape", None) is None:
            return self
        other_shape = other.shape
        if other_shape is None or (hasattr(other_shape, "IsNull") and other_shape.IsNull()):
            return self
        if self.color is None:
            self.color = getattr(other, "color", None)
        if self._shape is None and not self._pending_unions:
            self._shape = get_geometry_backend("manifold").copy(other_shape)
            self._shape_box = None
            return self
        other_box = self._bbox_of(other_shape)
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

    def intersectWith(self, other):
        """Boolean intersection (self = self & other)."""
        if (other is not None and not getattr(other, "erased", False)
                and is_manifold_shape(self.shape) and is_manifold_shape(other.shape)):
            res = get_geometry_backend("manifold").common(self.shape, other.shape)
            if self._is_valid_shape(res):
                self.shape = res
        return self

    def unify_same_domain(self):
        """No-op under Manifold (boolean outputs are already clean manifold meshes)."""
        return self

    def erase(self):
        self.erased = True
        return self

    def setEndpoints(self, *args, **kw):
        return self

    def setColor(self, *args, **kw):
        """Plant 3D 兼容：仅接受单个 ACI 颜色索引整数（1..255），其余形式抛 TypeError。"""
        rgb = parse_aci_call(args, kw)
        self.color = rgb
        return self

    def SetColor(self, *args, **kw):
        return self.setColor(*args, **kw)

    def getColor(self):
        return self.color

    def parameters(self):
        return _ParamDict(self._params)

    def setParameters(self, params):
        if params:
            self._params.update(params)
        return self

    def extents(self):
        """Plant 3D 兼容：返回实体包围盒 (minPt, maxPt) 两个 mPoint。"""
        box = self._current_bbox()
        if box is None:
            return (mPoint(0.0, 0.0, 0.0), mPoint(0.0, 0.0, 0.0))
        return (
            mPoint(float(box[0]), float(box[1]), float(box[2])),
            mPoint(float(box[3]), float(box[4]), float(box[5])),
        )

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
        return [
            [float(self._mat[0, 0]), float(self._mat[0, 1]), float(self._mat[0, 2]), float(self._mat[0, 3])],
            [float(self._mat[1, 0]), float(self._mat[1, 1]), float(self._mat[1, 2]), float(self._mat[1, 3])],
            [float(self._mat[2, 0]), float(self._mat[2, 1]), float(self._mat[2, 2]), float(self._mat[2, 3])],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def setTransformationMatrix(self, mat):
        if mat is None:
            return self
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
