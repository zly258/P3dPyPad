# -*- coding: utf-8 -*-
"""Plant 3D 脚本全局上下文会话管理器 (s对象)
负责追踪脚本内生成的所有实体、连接端口 (Port) 与参数化尺寸夹点/标注 (Grip / LinearDimension)。
"""


def _bbox_of(shape):
    """形状包围盒 (xmin, ymin, zmin, xmax, ymax, zmax)，失败返回 None。"""
    if shape is None:
        return None
    if hasattr(shape, "bounding_box"):
        return shape.bounding_box()
    return None


def _bbox_covers(shape, boxes):
    """形状包围盒是否仍覆盖给定的所有包围盒。"""
    outer = _bbox_of(shape)
    if outer is None:
        return False
    ox0, oy0, oz0, ox1, oy1, oz1 = outer
    tol = 1e-6
    for box in boxes:
        if box is None:
            continue
        x0, y0, z0, x1, y1, z1 = box
        if (x0 < ox0 - tol or y0 < oy0 - tol or z0 < oz0 - tol
                or x1 > ox1 + tol or y1 > oy1 + tol or z1 > oz1 + tol):
            return False
    return True


def _merge_box(a, b):
    """合并两个包围盒。"""
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]),
            max(a[3], b[3]), max(a[4], b[4]), max(a[5], b[5]))


def _bbox_within(shape, expected, tol=1e-3):
    """形状包围盒是否落在期望包围盒内（允许微小容差）。"""
    outer = _bbox_of(shape)
    if outer is None or expected is None:
        return False
    ox0, oy0, oz0, ox1, oy1, oz1 = outer
    ex0, ey0, ez0, ex1, ey1, ez1 = expected
    span = max(ex1 - ex0, ey1 - ey0, ez1 - ez0, 1.0)
    allow = tol * span + 1e-6
    return (ox0 >= ex0 - allow and oy0 >= ey0 - allow and oz0 >= ez0 - allow
            and ox1 <= ex1 + allow and oy1 <= ey1 + allow and oz1 <= ez1 + allow)


class ManifoldSession:
    """模拟 AutoCAD Plant 3D 传递给脚本入口函数的第一个参数 `s`"""

    def __init__(self):
        self.bodies = []
        self.ports = []
        self.grips = []
        self.linear_dimensions = self.grips
        self._call_depth = 0
        # 会话级默认颜色（脚本调用 s.setColor(...) 时生效；实体未单独着色时继承）
        self.color = None

    def add_body(self, body):
        self.bodies.append(body)

    def register_body(self, body):
        self.bodies.append(body)

    def setPoint(self, pt, vec=None, angle=0.0, *extra):
        """注册管道连接端口 (Port)：包含三维坐标点与外法向方向向量"""
        if vec is not None and not hasattr(pt, "__len__") and len(extra) >= 3:
            # 6-scalar call: s.setPoint(x, y, z, dx, dy, dz)
            p_coord = (float(pt), float(vec), float(angle))
            d_coord = (float(extra[0]), float(extra[1]), float(extra[2]))
            ang = float(extra[3]) if len(extra) > 3 else 0.0
        else:
            p_coord = (float(pt[0]), float(pt[1]), float(pt[2]))
            d_coord = (float(vec[0]), float(vec[1]), float(vec[2])) if vec is not None else (1.0, 0.0, 0.0)
            ang = float(angle)
        self.ports.append({
            "point": p_coord,
            "dir": d_coord,
            "angle": ang,
        })

    def setEndpoints(self, *args, **kw):
        return self

    def setColor(self, *args, **kw):
        """Plant 3D 兼容：设置会话默认颜色（实体未显式 setColor 时继承）。"""
        from .color import normalize_color

        rgb = normalize_color(*args, **kw)
        if rgb is not None:
            self.color = rgb
        return self

    def SetColor(self, *args, **kw):
        return self.setColor(*args, **kw)

    def setLinearDimension(self, name, pt1, pt2, ext_dir=None, style=None):
        """注册线性尺寸动态拉伸夹点与轴测尺寸标注点 (Grip & Isometric Dimension)。

        兼容 AutoCAD Plant 3D 原生三参数调用 `s.setLinearDimension(name, pt1, pt2)`，
        同时可选支持 `ext_dir` (三维引出线方向) 与 `style` ("linear" | "leader_ext")。
        """
        if not name or str(name).strip().startswith("#"):
            return
        entry = {
            "name": str(name).strip(),
            "pt1": (float(pt1[0]), float(pt1[1]), float(pt1[2])),
            "pt2": (float(pt2[0]), float(pt2[1]), float(pt2[2])),
        }
        if ext_dir is not None and len(ext_dir) >= 3:
            entry["ext_dir"] = (float(ext_dir[0]), float(ext_dir[1]), float(ext_dir[2]))
        if style is not None:
            entry["style"] = str(style)
        for idx, existing in enumerate(self.grips):
            if existing["name"] == entry["name"]:
                self.grips[idx] = entry
                return
        self.grips.append(entry)

    def get_final_shapes(self):
        """提取所有未被 .erase() 销毁的最终保留三维实体，经 Manifold finalize_shape 清理退化种子体。

        同时把 Plant 3D 脚本通过实体/会话 ``setColor`` 指定的颜色挂到返回的形状上，
        供视口与预览渲染按实体着色。
        """
        from .geometry_backend import get_geometry_backend

        backend = get_geometry_backend("manifold")
        shapes = []
        for b in self.bodies:
            if b.erased or b.shape is None:
                continue
            if hasattr(b.shape, "IsNull") and b.shape.IsNull():
                continue
            sh = backend.finalize_shape(b.shape)
            rgb = getattr(b, "color", None) or self.color
            if rgb is not None:
                try:
                    sh.color = rgb
                except Exception:
                    pass
            shapes.append(sh)
        return shapes

    @staticmethod
    def _merge_solids(shape):
        """通过 Manifold finalize_shape 剔除退化种子体并清理实体。"""
        from .geometry_backend import get_geometry_backend, is_manifold_shape

        if is_manifold_shape(shape):
            return get_geometry_backend("manifold").finalize_shape(shape)
        return shape

    @staticmethod
    def _is_shape_valid(shape):
        """实体级有效性校验。"""
        if shape is None:
            return False
        if hasattr(shape, "is_valid"):
            return bool(shape.is_valid())
        return False

    @staticmethod
    def _repair_shape(shape):
        """Manifold 实体始终水密流形；有效返回自身，否则返回 None。"""
        return shape if ManifoldSession._is_shape_valid(shape) else None

    @staticmethod
    def _unify_if_valid(shape):
        """Manifold 布尔结果无需 OCCT UnifySameDomain，直接返回合法实体。"""
        return shape

    def add(self, body):
        return self.register_body(body)
