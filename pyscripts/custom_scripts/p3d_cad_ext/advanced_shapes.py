# -*- coding: utf-8 -*-
"""Plant 3D 高阶“准 CAD”造型增强层 (advanced_shapes)。

充分利用原生 pyvariant 的全部能力（包括冷门的 ELLIPSE + LOFT、ARC3D、
ROUNDRECT / ROUNDRECTA、PYRAMID），补齐多段折线弯管扫掠、回转体轮廓、
双/多截面链式放样、简单多边形拉伸与天圆地方过渡件等高级造型接口。
"""

from __future__ import division

import math

try:
    from varmain.primitiv import (
        BOX,
        CYLINDER,
        CONE,
        ARC3D,
        TORUS,
        PYRAMID,
        ROUNDRECT,
    )
except ImportError:
    BOX = CYLINDER = CONE = ARC3D = TORUS = PYRAMID = ROUNDRECT = None

# SPHERE / ELLIPSE / LOFT 在 Plant 3D 真机与 Manifold 沙箱中均位于 varmain.var_basic，
# 保留 varmain.primitiv 回退以兼容不同宿主版本。
SPHERE = ELLIPSE = LOFT = None
try:
    from varmain.var_basic import SPHERE as _VB_SPHERE
    SPHERE = _VB_SPHERE
except ImportError:
    try:
        from varmain.primitiv import SPHERE as _PR_SPHERE
        SPHERE = _PR_SPHERE
    except ImportError:
        pass

try:
    from varmain.var_basic import ELLIPSE as _VB_ELLIPSE, LOFT as _VB_LOFT
    ELLIPSE = _VB_ELLIPSE
    LOFT = _VB_LOFT
except ImportError:
    try:
        from varmain.primitiv import ELLIPSE as _PR_ELLIPSE, LOFT as _PR_LOFT
        ELLIPSE = _PR_ELLIPSE
        LOFT = _PR_LOFT
    except ImportError:
        pass

try:
    from varmain.var_basic import ROUNDRECTA as _VB_ROUNDRECTA
    ROUNDRECTA = _VB_ROUNDRECTA
except ImportError:
    try:
        from varmain.primitiv import ROUNDRECTA
    except ImportError:
        ROUNDRECTA = None

from p3d_cad_ext.csg_core import (
    _pt_coords,
    _vec_add,
    _vec_dot,
    _vec_len,
    _vec_norm,
    _vec_scale,
    _vec_sub,
    cut_all,
    should_ignore_wall_thickness,
    unite_all,
)
from p3d_cad_ext.primitives_ext import box_xyz, rod_between


def advanced_shapes(s):
    """单独运行本文件时，用空间路径验证直管、弯头和内孔扫掠。"""
    points = [(0.0, 0.0, 0.0), (160.0, 0.0, 0.0),
              (160.0, 140.0, 0.0), (160.0, 140.0, 120.0)]
    pipe = pipe_sweep(s, points, od=32.0, id=24.0, bend_r=48.0)
    s.setPoint(points[0], (-1.0, 0.0, 0.0))
    s.setPoint(points[-1], (0.0, 0.0, 1.0))
    return pipe


def _get_prim(name, prefer_var_basic=False):
    """按需解析 varmain 原语，避免在宿主注入前导入时被永久固化为 None。"""
    val = globals().get(name)
    if val is not None:
        return val
    mods = ("varmain.var_basic", "varmain.primitiv") if prefer_var_basic else ("varmain.primitiv",)
    for mod_name in mods:
        try:
            mod = __import__(mod_name, fromlist=[name])
            val = getattr(mod, name, None)
        except ImportError:
            val = None
        if val is not None:
            globals()[name] = val
            return val
    return None


def _pipe_bend_arc3d(s, p_curr, u1, u2, bend_r, tube_r):
    """用原生 ARC3D(s, D=tube_r, R=bend_r, A=angle) 构造零接缝真圆弧弯头。

    通过 ZYZ 欧拉角分解只调用原生 rotateZ/rotateY/translate，
    完全规避不同 Plant 3D 版本对 setTransformationMatrix 参数类型的差异。
    """
    arc3d = _get_prim("ARC3D")
    if arc3d is None:
        return None
    from p3d_cad_ext.csg_core import _vec_cross
    cos_a = max(-1.0, min(1.0, _vec_dot(u1, u2)))
    ang = math.acos(cos_a)  # u1 与 u2 夹角（直管为 pi）
    deflect = math.pi - ang  # 偏转角（90° 弯头为 pi/2）
    if deflect < math.radians(1.0) or deflect > math.radians(179.0):
        return None
    # ARC3D 局部坐标系: p0=(t,0,0), d0=(+1,0,0) 指向端1(u1); d1 在 XY 平面指向端2(u2)
    # 因此局部 +X 轴映射到 u1, 局部 +Z 轴映射到 ez = norm(u1 x u2)
    ex = u1
    ez = _vec_norm(_vec_cross(ex, u2))
    if _vec_len(ez) < 1e-6:
        return None
    ey = _vec_norm(_vec_cross(ez, ex))

    # 旋转矩阵 R = [ex, ey, ez] 的 ZYZ 欧拉角分解:
    # R = Rz(alpha) @ Ry(beta) @ Rz(gamma)
    # 对应实体变换顺序（从左到右）: rotateZ(gamma) -> rotateY(beta) -> rotateZ(alpha)
    r33 = max(-1.0, min(1.0, ez[2]))
    beta = math.acos(r33)
    if abs(math.sin(beta)) > 1e-6:
        alpha = math.atan2(ez[1], ez[0])
        gamma = math.atan2(ey[2], -ex[2])
    else:
        alpha = 0.0
        if r33 > 0.0:
            gamma = math.atan2(ex[1], ex[0])
        else:
            gamma = math.atan2(-ex[1], -ex[0])

    elbow = arc3d(
        s,
        D=max(1e-4, float(tube_r)),
        R=max(float(tube_r) + 0.5, float(bend_r)),
        A=math.degrees(deflect),
    )
    g_deg = math.degrees(gamma)
    b_deg = math.degrees(beta)
    a_deg = math.degrees(alpha)
    if abs(g_deg) > 1e-7:
        elbow.rotateZ(g_deg)
    if abs(b_deg) > 1e-7:
        elbow.rotateY(b_deg)
    if abs(a_deg) > 1e-7:
        elbow.rotateZ(a_deg)
    elbow.translate(p_curr)
    return elbow


def pipe_sweep(s, points, od, bend_r=0.0, id=0.0, elbow_segments=0):
    """3D 折线圆管扫掠（拐角优先使用真机原生 ARC3D 真圆弧曲面，零接缝）。

    参数:
        points: 空间折线点列 [(x0,y0,z0), (x1,y1,z1), ...] (至少 2 点)
        od: 管外径
        bend_r: 拐角圆角半径（>0 时在拐角处自动圆弧过渡）
        id: 管内径（>0 且未开启忽略壁厚时做空心管）
        elbow_segments: 仅在回退分段近似或指定 >0 时生效
    """
    pts = [_pt_coords(p) for p in points]
    if len(pts) < 2:
        return None
    r_out = max(1e-4, float(od) * 0.5)
    r_in = 0.0 if should_ignore_wall_thickness() else max(0.0, float(id) * 0.5)
    if r_in >= r_out - 1e-4:
        r_in = 0.0

    arc3d = _get_prim("ARC3D")
    br = max(0.0, float(bend_r))
    # 当未强制要求分段数且 bend_r > r_out 时，优先采用原生 ARC3D 实现 100% 真圆弧曲面
    use_arc3d = (int(elbow_segments) <= 0 and arc3d is not None and br > r_out + 0.5)

    # 先计算所有拐角切点
    seg_starts = [pts[0]]
    seg_ends = []
    arc_specs = []  # (p_curr, u1, u2, cur_br, t1, t2)
    poly_pts = [pts[0]]

    for i in range(1, len(pts) - 1):
        p_prev = pts[i - 1]
        p_curr = pts[i]
        p_next = pts[i + 1]
        v1 = _vec_sub(p_prev, p_curr)
        v2 = _vec_sub(p_next, p_curr)
        l1 = _vec_len(v1)
        l2 = _vec_len(v2)
        if l1 < 1e-5 or l2 < 1e-5:
            continue
        u1 = _vec_norm(v1)
        u2 = _vec_norm(v2)
        cos_a = max(-1.0, min(1.0, _vec_dot(u1, u2)))
        ang = math.acos(cos_a)
        if br <= 1e-4 or ang > math.pi - 1e-3 or ang < 1e-3:
            seg_ends.append(p_curr)
            seg_starts.append(p_curr)
            arc_specs.append(None)
            poly_pts.append(p_curr)
            continue
        half_ang = 0.5 * ang
        tan_dist = br / math.tan(half_ang)
        max_tan = 0.48 * min(l1, l2)
        if tan_dist > max_tan:
            tan_dist = max_tan
            cur_br = tan_dist * math.tan(half_ang)
        else:
            cur_br = br
        t1 = _vec_add(p_curr, _vec_scale(u1, tan_dist))
        t2 = _vec_add(p_curr, _vec_scale(u2, tan_dist))
        seg_ends.append(t1)
        seg_starts.append(t2)
        arc_specs.append((p_curr, u1, u2, cur_br, t1, t2))

        bisect = _vec_norm(_vec_add(u1, u2))
        if _vec_len(bisect) < 1e-6:
            poly_pts.append(p_curr)
            continue
        center_dist = cur_br / math.sin(half_ang)
        center = _vec_add(p_curr, _vec_scale(bisect, center_dist))
        n_seg = int(elbow_segments) if int(elbow_segments) > 0 else max(8, int(round((math.pi - ang) / math.radians(10.0))))
        r_vec1 = _vec_sub(t1, center)
        r_vec2 = _vec_sub(t2, center)
        poly_pts.append(t1)
        for k in range(1, n_seg):
            frac = float(k) / float(n_seg)
            interp = _vec_add(
                _vec_scale(r_vec1, 1.0 - frac),
                _vec_scale(r_vec2, frac),
            )
            arc_pt = _vec_add(center, _vec_scale(_vec_norm(interp), cur_br))
            poly_pts.append(arc_pt)
        poly_pts.append(t2)

    seg_ends.append(pts[-1])
    poly_pts.append(pts[-1])

    outer_parts = []
    if use_arc3d and all((sp is None or sp[3] > r_out + 0.5) for sp in arc_specs):
        # 1) 直管段
        for a, b in zip(seg_starts, seg_ends):
            seg = rod_between(s, a, b, r=r_out, r_inner=0.0)
            if seg is not None:
                outer_parts.append(seg)
        # 2) 真圆弧 ARC3D 弯头段
        for sp in arc_specs:
            if sp is None:
                continue
            p_curr, u1, u2, cur_br, t1, t2 = sp
            el = _pipe_bend_arc3d(s, p_curr, u1, u2, cur_br, r_out)
            if el is not None:
                outer_parts.append(el)
    else:
        for i in range(len(poly_pts) - 1):
            seg = rod_between(s, poly_pts[i], poly_pts[i + 1], r=r_out, r_inner=0.0)
            if seg is not None:
                outer_parts.append(seg)
        sphere = _get_prim("SPHERE", prefer_var_basic=True)
        for i in range(1, len(poly_pts) - 1):
            joint = sphere(s, R=r_out)
            joint.translate(poly_pts[i])
            outer_parts.append(joint)

    body = unite_all(outer_parts)
    if body is not None and r_in > 1e-4:
        inner_parts = []
        if use_arc3d and all((sp is None or sp[3] > r_in + 0.5) for sp in arc_specs):
            for a, b in zip(seg_starts, seg_ends):
                seg = rod_between(s, a, b, r=r_in, r_inner=0.0)
                if seg is not None:
                    inner_parts.append(seg)
            for sp in arc_specs:
                if sp is None:
                    continue
                p_curr, u1, u2, cur_br, t1, t2 = sp
                el = _pipe_bend_arc3d(s, p_curr, u1, u2, cur_br, r_in)
                if el is not None:
                    inner_parts.append(el)
        else:
            for i in range(len(poly_pts) - 1):
                seg = rod_between(s, poly_pts[i], poly_pts[i + 1], r=r_in, r_inner=0.0)
                if seg is not None:
                    inner_parts.append(seg)
            sphere = _get_prim("SPHERE", prefer_var_basic=True)
            for i in range(1, len(poly_pts) - 1):
                joint = sphere(s, R=r_in)
                joint.translate(poly_pts[i])
                inner_parts.append(joint)
        cut_all(body, inner_parts)
    return body


def revolve_profile(s, rz_points, r_inner=0.0):
    """回转体母线轮廓生成器：由 [(r0, z0), (r1, z1), ...] 沿 Z 轴叠拼而成。

    自动区分竖直段（CYLINDER）和斜线段（CONE），零布尔差集，速度极快且完全光滑。
    """
    pts = [(max(0.0, float(p[0])), float(p[1])) for p in rz_points]
    if len(pts) < 2:
        return None
    cyl_fn = _get_prim("CYLINDER")
    cone_fn = _get_prim("CONE")
    parts = []
    for i in range(len(pts) - 1):
        r1, z1 = pts[i]
        r2, z2 = pts[i + 1]
        dz = z2 - z1
        if abs(dz) < 1e-5:
            continue
        if dz < 0.0:
            r_lo, z_lo, r_hi = r2, z2, r1
            h = -dz
        else:
            r_lo, z_lo, r_hi = r1, z1, r2
            h = dz
        if r_lo < 1e-4 and r_hi < 1e-4:
            continue
        if abs(r_hi - r_lo) < 1e-4:
            seg = cyl_fn(s, R=max(1e-4, r_lo), H=h, O=0.0)
        else:
            seg = cone_fn(s, R1=max(1e-4, r_lo), R2=max(1e-4, r_hi), H=h, E=0.0)
        if abs(z_lo) > 1e-7:
            seg.translate((0.0, 0.0, z_lo))
        parts.append(seg)

    body = unite_all(parts)
    if body is not None and not should_ignore_wall_thickness() and float(r_inner) > 1e-4:
        z_min = min(p[1] for p in pts)
        z_max = max(p[1] for p in pts)
        bore = cyl_fn(s, R=float(r_inner), H=(z_max - z_min) + 2.0, O=0.0)
        bore.translate((0.0, 0.0, z_min - 1.0))
        cut_all(body, [bore])
    return body


def loft_chain(s, sections):
    """封装原生冷门 ELLIPSE + LOFT 接口，支持双截面或多截面链式放样。

    参数:
        sections: 截面参数字典列表，每项支持:
            - r1 (float): X 半轴
            - r2 (float): Y 半轴 (默认等于 r1)
            - z (float): 所在 Z 高度 (默认 0.0)
            - pos (tuple): 可选 (x, y, z) 偏移
            - rot (tuple): 可选 (rx, ry, rz) 旋转角度(度)
    """
    ellipse_fn = _get_prim("ELLIPSE", prefer_var_basic=True)
    loft_fn = _get_prim("LOFT", prefer_var_basic=True)
    if ellipse_fn is None or loft_fn is None or len(sections) < 2:
        return None

    def _build_ellipse(sec):
        r1 = max(1e-4, float(sec.get("r1", 50.0)))
        r2 = max(1e-4, float(sec.get("r2", r1)))
        e = ellipse_fn(s, R1=r1, R2=r2, A1=0.0, A2=2.0 * math.pi)
        rot = sec.get("rot")
        if rot:
            rx, ry, rz = _pt_coords(rot)
            if abs(rx) > 1e-7:
                e.rotateX(rx)
            if abs(ry) > 1e-7:
                e.rotateY(ry)
            if abs(rz) > 1e-7:
                e.rotateZ(rz)
        pos = sec.get("pos")
        if pos:
            px, py, pz = _pt_coords(pos)
            e.translate((px, py, pz))
        else:
            z = float(sec.get("z", 0.0))
            if abs(z) > 1e-7:
                e.translate((0.0, 0.0, z))
        return e

    solids = []
    for i in range(len(sections) - 1):
        e1 = _build_ellipse(sections[i])
        e2 = _build_ellipse(sections[i + 1])
        solid = loft_fn(s, e1, e2)
        e1.erase()
        e2.erase()
        solids.append(solid)
    return unite_all(solids)


def poly_extrude(s, pts_2d, height, anchor="bottom"):
    """简单 2D 多边形拉伸（耳切三角剖分 + 斜切三角棱柱并集）。

    适用于任意简单凸/凹多边形轮廓；对于矩形+倒角/切孔类零件，
    建议优先使用 chamfered_box / rounded_slot_plate 以获得更少体素数。
    """
    pts = [(float(p[0]), float(p[1])) for p in pts_2d]
    h = max(1e-4, float(height))
    if len(pts) < 3:
        return None

    # 计算有向面积，确保逆时针
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    if area < 0.0:
        pts.reverse()

    def _cross2(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def _in_tri(p, a, b, c):
        c1 = _cross2(a, b, p)
        c2 = _cross2(b, c, p)
        c3 = _cross2(c, a, p)
        return (c1 >= -1e-9) and (c2 >= -1e-9) and (c3 >= -1e-9)

    def _tri_prism(a, b, c):
        # 在底边 a-b 上构造外包围矩形，再切掉两个外三角区域
        ex, ey = b[0] - a[0], b[1] - a[1]
        base_len = math.sqrt(ex * ex + ey * ey)
        if base_len < 1e-6:
            return None
        ux, uy = ex / base_len, ey / base_len
        nx, ny = -uy, ux
        ang = math.degrees(math.atan2(ey, ex))
        # c 在局部坐标系 (u, n) 的位置
        cx = (c[0] - a[0]) * ux + (c[1] - a[1]) * uy
        cy = (c[0] - a[0]) * nx + (c[1] - a[1]) * ny
        if cy <= 1e-6:
            return None
        u_min = min(0.0, base_len, cx)
        u_max = max(0.0, base_len, cx)
        w_u = u_max - u_min
        pad = max(w_u, cy) * 0.5 + 1.0
        prism = box_xyz(s, w_u, cy, h, anchor="bottom")
        prism.translate((u_min + 0.5 * w_u, 0.5 * cy, 0.0))

        cutters = []
        # 裁边 a(0,0) -> c(cx,cy)，保留右侧 (cy*u - cx*v >= 0)
        l_ac = math.sqrt(cx * cx + cy * cy)
        if l_ac > 1e-6:
            ang_ac = math.degrees(math.atan2(cy, cx))
            t1 = box_xyz(s, l_ac + 2.0 * pad, pad, h + 2.0, anchor="center")
            nx1, ny1 = -cy / l_ac, cx / l_ac
            t1.rotateZ(ang_ac)
            t1.translate((0.5 * cx + nx1 * 0.5 * pad, 0.5 * cy + ny1 * 0.5 * pad, 0.5 * h))
            cutters.append(t1)
        # 裁边 c(cx,cy) -> b(base_len,0)，保留右侧
        vx2, vy2 = base_len - cx, -cy
        l_cb = math.sqrt(vx2 * vx2 + vy2 * vy2)
        if l_cb > 1e-6:
            ang_cb = math.degrees(math.atan2(vy2, vx2))
            t2 = box_xyz(s, l_cb + 2.0 * pad, pad, h + 2.0, anchor="center")
            nx2, ny2 = -vy2 / l_cb, vx2 / l_cb
            t2.rotateZ(ang_cb)
            t2.translate((0.5 * (cx + base_len) + nx2 * 0.5 * pad, 0.5 * cy + ny2 * 0.5 * pad, 0.5 * h))
            cutters.append(t2)
        if cutters:
            cut_all(prism, cutters)
        prism.rotateZ(ang)
        prism.translate((a[0], a[1], 0.0))
        return prism

    # 耳切剖分
    verts = list(range(len(pts)))
    prisms = []
    guard = 0
    max_iter = len(pts) * len(pts) + 10
    while len(verts) >= 3 and guard < max_iter:
        guard += 1
        found = False
        m = len(verts)
        for i in range(m):
            i_prev = verts[(i - 1) % m]
            i_curr = verts[i]
            i_next = verts[(i + 1) % m]
            a, b, c = pts[i_prev], pts[i_curr], pts[i_next]
            if _cross2(a, b, c) <= 1e-9:
                continue
            inside = False
            for j in range(m):
                if j in ((i - 1) % m, i, (i + 1) % m):
                    continue
                if _in_tri(pts[verts[j]], a, b, c):
                    inside = True
                    break
            if not inside:
                p = _tri_prism(a, b, c)
                if p is not None:
                    prisms.append(p)
                verts.pop(i)
                found = True
                break
        if not found:
            break

    body = unite_all(prisms)
    if body is not None and str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * h))
    return body


def transition_box_round(s, L, W, H, R, ecc=0.0, wall_t=0.0):
    """天圆地方过渡件（基于原生 ROUNDRECT），支持可选壁厚挖空。"""
    l = max(1e-4, float(L))
    w = max(1e-4, float(W))
    h = max(1e-4, float(H))
    r = max(1e-4, float(R))
    roundrect_fn = _get_prim("ROUNDRECT")
    body = roundrect_fn(s, L=l, W=w, H=h, R2=r, E=float(ecc))
    wt = max(0.0, float(wall_t))
    if wt > 1e-4 and not should_ignore_wall_thickness():
        l_in = max(1e-4, l - 2.0 * wt)
        w_in = max(1e-4, w - 2.0 * wt)
        r_in = max(1e-4, r - wt)
        inner = roundrect_fn(s, L=l_in, W=w_in, H=h + 2.0, R2=r_in, E=float(ecc))
        inner.translate((0.0, 0.0, -1.0))
        cut_all(body, [inner])
    return body


def frustum_rect(s, L1, W1, H, L2, W2, wall_t=0.0):
    """矩形四棱台过渡件（底面 L1×W1，顶面 L2×W2，高 H）。"""
    l1 = max(1e-4, float(L1))
    w1 = max(1e-4, float(W1))
    l2 = max(1e-4, float(L2))
    w2 = max(1e-4, float(W2))
    h = max(1e-4, float(H))
    if abs(l1 - l2) < 1e-4 and abs(w1 - w2) < 1e-4:
        body = box_xyz(s, l1, w1, h, anchor="bottom")
    else:
        ratio = max(l2 / l1, w2 / w1)
        pyramid_fn = _get_prim("PYRAMID")
        if ratio < 1.0 - 1e-5:
            ht = h / (1.0 - ratio)
            body = pyramid_fn(s, L=l1, W=w1, H=h, HT=ht)
        else:
            ht = h / (1.0 - 1.0 / ratio)
            body = pyramid_fn(s, L=l2, W=w2, H=h, HT=ht)
            body.rotateX(180.0)
            body.translate((0.0, 0.0, h))
    wt = max(0.0, float(wall_t))
    if wt > 1e-4 and not should_ignore_wall_thickness():
        inner = frustum_rect(
            s,
            max(1e-4, l1 - 2.0 * wt),
            max(1e-4, w1 - 2.0 * wt),
            h + 2.0,
            max(1e-4, l2 - 2.0 * wt),
            max(1e-4, w2 - 2.0 * wt),
            wall_t=0.0,
        )
        inner.translate((0.0, 0.0, -1.0))
        cut_all(body, [inner])
    return body


def helical_sweep_approx(s, major_r, pitch, turns, tube_d, segs_per_turn=28):
    """螺旋管/弹簧近似扫掠（基于 pipe_sweep 采样）。"""
    r = max(1e-4, float(major_r))
    n_total = max(4, int(round(float(turns) * int(segs_per_turn))))
    total_ang = float(turns) * 2.0 * math.pi
    pts = []
    for i in range(n_total + 1):
        frac = float(i) / float(n_total)
        ang = total_ang * frac
        pts.append((r * math.cos(ang), r * math.sin(ang), float(pitch) * float(turns) * frac))
    return pipe_sweep(s, pts, od=tube_d, bend_r=0.0, id=0.0)
