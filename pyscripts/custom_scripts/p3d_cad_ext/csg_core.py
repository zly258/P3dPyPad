# -*- coding: utf-8 -*-
"""Plant 3D 内存、布尔、阵列与包围盒对齐核心层 (csg_core)。

严格兼容 Python 2.7 (Plant 3D 2019-2021) 与 Python 3.x (Plant 3D 2022-2027)
以及 P3dPyPad Manifold 离线工作台。
"""

from __future__ import division

import math
import sys

try:
    from varmain.primitiv import CYLINDER
except ImportError:
    CYLINDER = None

try:
    from aqa.math import mPoint, mVector, mTransform
except ImportError:
    mPoint = None
    mVector = None
    mTransform = None


def csg_core(s):
    """单独运行本文件时，用带台阶的轴套验证并集、差集和壁厚开关。"""
    cyl = _get_prim("CYLINDER")
    base = cyl(s, R=50.0, H=12.0, O=0.0)
    hub = cyl(s, R=30.0, H=40.0, O=0.0)
    body = unite_all([base, hub])
    if not should_ignore_wall_thickness():
        bore = cyl(s, R=18.0, H=42.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    return body


def _get_prim(name):
    """按需解析 varmain.primitiv 原语，避免在宿主注入前导入时被永久固化为 None。"""
    val = globals().get(name)
    if val is not None:
        return val
    try:
        import varmain.primitiv as _vp
        val = getattr(_vp, name, None)
    except ImportError:
        val = None
    if val is not None:
        globals()[name] = val
    return val


def should_ignore_wall_thickness():
    """检查 Plant 3D 是否开启了壁厚/内腔忽略标志。

    开启时，内部不可见挖孔差集应跳过以提升大模型渲染性能。
    """
    return bool(getattr(sys, "PnP3dACPAdapterIgnoreWallThickness", False))


def _pt_coords(pt):
    """将 mPoint / mVector / tuple / list 统一转为 (x, y, z) 浮点三元组。"""
    if hasattr(pt, "x") and callable(pt.x):
        return (float(pt.x()), float(pt.y()), float(pt.z()))
    return (float(pt[0]), float(pt[1]), float(pt[2]))


def _vec_len(v):
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vec_scale(v, k):
    return (v[0] * k, v[1] * k, v[2] * k)


def _vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_norm(v):
    length = _vec_len(v)
    if length < 1e-9:
        return (0.0, 0.0, 0.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def erase_all(bodies):
    """安全销毁体素对象列表，忽略 None 与异常对象。"""
    for body in bodies:
        if body is None:
            continue
        try:
            body.erase()
        except Exception:
            pass


def make_seed(s, size=0.01):
    """创建微小种子体素，用于子组件合并前绑定主句柄 s。"""
    eps = max(1e-4, float(size))
    return _get_prim("CYLINDER")(s, R=eps, H=eps, O=0.0)


def unite_all(bodies, erase_merged=True):
    """将 bodies 中所有有效实体并入第一个实体并返回。

    默认自动调用 erase() 销毁已并入的子体，避免幽灵重叠实体。
    """
    valid = [b for b in bodies if b is not None]
    if not valid:
        return None
    main = valid[0]
    for sub in valid[1:]:
        main.uniteWith(sub)
        if erase_merged:
            sub.erase()
    return main


def cut_all(target, cutters, erase_cutters=True):
    """先并后减：把所有刀具合并为一个整体刀具，再对 target 执行一次 subtractFrom。

    相比连续多次 subtractFrom，能显著提升 ACIS 稳定性并降低求交耗时。
    """
    if target is None:
        return None
    valid = [c for c in cutters if c is not None]
    if not valid:
        return target
    tool = unite_all(valid, erase_merged=True)
    target.subtractFrom(tool)
    if erase_cutters:
        tool.erase()
    return target


def clip_with(target, bound, erase_bound=True):
    """用 bound 对 target 执行交集裁切，默认自动销毁 bound。"""
    if target is None or bound is None:
        return target
    target.intersectWith(bound)
    if erase_bound:
        bound.erase()
    return target


def linear_array(s, builder, count, step_vec, unite=True):
    """无 .clone() 线性阵列器：通过工厂函数 builder(s) 重建并平移每个副本。

    参数:
        s: Plant 3D 主对象句柄
        builder: 可调用对象 builder(s) -> p3dprimitive
        count: 阵列数量 (>= 1)
        step_vec: 每次步进位移 (dx, dy, dz)
        unite: 为 True 时自动并集为一个实体返回；为 False 时返回实体列表
    """
    n = int(count)
    if n <= 0:
        return None if unite else []
    sx, sy, sz = _pt_coords(step_vec)
    items = []
    for i in range(n):
        body = builder(s)
        if body is None:
            continue
        if i != 0:
            body.translate((sx * i, sy * i, sz * i))
        items.append(body)
    return unite_all(items) if unite else items


def polar_array(s, builder, count, radius=0.0, start_deg=0.0, sweep_deg=360.0,
                axis="Z", include_end=False, unite=True):
    """无 .clone() 圆周阵列器：先平移 radius 再绕指定轴旋转，避免依赖 clone()。

    参数:
        s: Plant 3D 主对象句柄
        builder: 可调用对象 builder(s) -> p3dprimitive
        count: 阵列数量
        radius: 径向偏移半径 (沿轴正交方向)
        start_deg: 起始角度 (度)
        sweep_deg: 总覆盖角度 (度，360 表示整圆)
        axis: 旋转轴 'X' / 'Y' / 'Z'
        include_end: 为 True 时在非整圆阵列中包含终点角度
        unite: 为 True 时自动并集为一个实体返回；为 False 时返回实体列表
    """
    n = int(count)
    if n <= 0:
        return None if unite else []
    ax = str(axis).upper()
    if n == 1:
        step = 0.0
    elif include_end and n > 1:
        step = float(sweep_deg) / float(n - 1)
    else:
        step = float(sweep_deg) / float(n)
    r = float(radius)
    items = []
    for i in range(n):
        ang = float(start_deg) + step * i
        body = builder(s)
        if body is None:
            continue
        if abs(r) > 1e-9:
            if ax == "X":
                body.translate((0.0, r, 0.0))
            elif ax == "Y":
                body.translate((r, 0.0, 0.0))
            else:
                body.translate((r, 0.0, 0.0))
        if abs(ang) > 1e-9:
            if ax == "X":
                body.rotateX(ang)
            elif ax == "Y":
                body.rotateY(ang)
            else:
                body.rotateZ(ang)
        items.append(body)
    return unite_all(items) if unite else items


def mirror_sym(s, builder, axis="X", offset=0.0, unite=True):
    """基于旋转 180° 的对称重建辅助器（Plant 3D 无原生 mirror/scale 接口）。

    适用于关于 YZ (axis='X')、XZ (axis='Y') 或 XY (axis='Z') 平面对称的构件。
    注意：非对称旋转体镜像时需由 builder 内部区分左右手特征。
    """
    first = builder(s)
    second = builder(s)
    ax = str(axis).upper()
    if ax == "X":
        second.rotateZ(180.0)
        if abs(offset) > 1e-9:
            second.translate((2.0 * float(offset), 0.0, 0.0))
    elif ax == "Y":
        second.rotateZ(180.0)
        if abs(offset) > 1e-9:
            second.translate((0.0, 2.0 * float(offset), 0.0))
    else:
        second.rotateY(180.0)
        if abs(offset) > 1e-9:
            second.translate((0.0, 0.0, 2.0 * float(offset)))
    return unite_all([first, second]) if unite else [first, second]


def extents_box(body):
    """读取实体包围盒，返回 ((min_x, min_y, min_z), (max_x, max_y, max_z))。

    利用 pyvariant.p3dprimitive.extents() 原生接口。
    """
    ext = body.extents()
    pmin = _pt_coords(ext[0])
    pmax = _pt_coords(ext[1])
    return (pmin, pmax)


def get_size(body):
    """返回实体包围盒尺寸 (dx, dy, dz)。"""
    pmin, pmax = extents_box(body)
    return (pmax[0] - pmin[0], pmax[1] - pmin[1], pmax[2] - pmin[2])


def align_min_z(body, z=0.0):
    """将实体底面（min_z）精确对齐到指定 Z 坐标。"""
    pmin, _ = extents_box(body)
    dz = float(z) - pmin[2]
    if abs(dz) > 1e-9:
        body.translate((0.0, 0.0, dz))
    return body


def align_max_z(body, z=0.0):
    """将实体顶面（max_z）精确对齐到指定 Z 坐标。"""
    _, pmax = extents_box(body)
    dz = float(z) - pmax[2]
    if abs(dz) > 1e-9:
        body.translate((0.0, 0.0, dz))
    return body


def align_to(body, axis="Z", mode="min", value=0.0):
    """将实体包围盒的指定轴最小/最大/中心位置对齐到 value。"""
    idx_map = {"X": 0, "Y": 1, "Z": 2}
    ax = idx_map.get(str(axis).upper(), 2)
    pmin, pmax = extents_box(body)
    m = str(mode).lower()
    if m == "min":
        cur = pmin[ax]
    elif m == "max":
        cur = pmax[ax]
    else:
        cur = 0.5 * (pmin[ax] + pmax[ax])
    delta = [0.0, 0.0, 0.0]
    delta[ax] = float(value) - cur
    if abs(delta[ax]) > 1e-9:
        body.translate((delta[0], delta[1], delta[2]))
    return body


def center_to(body, target_pt=(0.0, 0.0, 0.0)):
    """将实体包围盒几何中心移动到 target_pt。"""
    pmin, pmax = extents_box(body)
    tx, ty, tz = _pt_coords(target_pt)
    cx = 0.5 * (pmin[0] + pmax[0])
    cy = 0.5 * (pmin[1] + pmax[1])
    cz = 0.5 * (pmin[2] + pmax[2])
    body.translate((tx - cx, ty - cy, tz - cz))
    return body


def orient_z_to_vector(body, direction):
    """将默认沿 +Z 生长的实体旋转至对齐任意三维方向向量 direction。

    注意：旋转围绕原点 (0, 0, 0) 执行，请先旋转后平移。
    """
    dx, dy, dz = _vec_norm(_pt_coords(direction))
    if abs(dx) < 1e-9 and abs(dy) < 1e-9 and abs(dz) < 1e-9:
        return body
    xy = math.sqrt(dx * dx + dy * dy)
    tilt_deg = math.degrees(math.atan2(xy, dz))
    if abs(tilt_deg) > 1e-7:
        body.rotateY(tilt_deg)
    if xy > 1e-9:
        az_deg = math.degrees(math.atan2(dy, dx))
        if abs(az_deg) > 1e-7:
            body.rotateZ(az_deg)
    return body
