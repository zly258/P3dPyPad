# -*- coding: utf-8 -*-
"""Plant 3D 标准右手系基础件与高频工程特征库 (primitives_ext)。

消除原厂 BOX(L, W, H) 轴向错位心智负担，并提供零差集优先的圆角、倒角、
长圆孔、法兰、筋板、任意两点圆杆等常用参数化特征。
"""

from __future__ import division

import math

try:
    from varmain.primitiv import BOX, CYLINDER, CONE, ARC3D
except ImportError:
    BOX = None
    CYLINDER = None
    CONE = None
    ARC3D = None

from p3d_cad_ext.csg_core import (
    _pt_coords,
    _vec_len,
    _vec_sub,
    cut_all,
    orient_z_to_vector,
    polar_array,
    should_ignore_wall_thickness,
    unite_all,
)


def primitives_ext(s):
    """单独运行本文件时，用圆角长圆孔板验证尺寸映射和开槽。"""
    plate = rounded_slot_plate(s, dx=160.0, dy=80.0, t=12.0,
                               slot_len=100.0, slot_w=24.0, corner_r=12.0)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    return plate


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


def box_xyz(s, dx, dy, dz, anchor="center"):
    """严格右手系长方体：dx 沿 X，dy 沿 Y，dz 沿 Z。

    内部自动修正原厂 BOX(L, W, H) 中 H->X、L->Y、W->Z 的轴向错位。
    参数:
        anchor: 'center' 质心在原点；'min' 最小角点在原点；'bottom' 底面中心在原点。
    """
    x = max(1e-4, float(dx))
    y = max(1e-4, float(dy))
    z = max(1e-4, float(dz))
    # 原厂 BOX 轴向: H -> X, L -> Y, W -> Z
    body = _get_prim("BOX")(s, L=y, W=z, H=x)
    mode = str(anchor).lower()
    if mode == "min":
        body.translate((0.5 * x, 0.5 * y, 0.5 * z))
    elif mode == "bottom":
        body.translate((0.0, 0.0, 0.5 * z))
    return body


def hollow_cylinder(s, od, id=0.0, h=100.0, ignore_wall=None):
    """空心圆筒（默认沿 +Z 生长，底面中心在原点）。

    会自动遵循 PnP3dACPAdapterIgnoreWallThickness 优化大模型性能。
    """
    r_out = max(1e-4, float(od) * 0.5)
    r_in = max(0.0, float(id) * 0.5)
    height = max(1e-4, float(h))
    if ignore_wall is None:
        ignore_wall = should_ignore_wall_thickness()
    cyl = _get_prim("CYLINDER")
    if ignore_wall or r_in <= 1e-4 or r_in >= r_out - 1e-4:
        return cyl(s, R=r_out, H=height, O=0.0)
    return cyl(s, R=r_out, H=height, O=r_in)


def rod_between(s, p0, p1, r, r_inner=0.0):
    """在任意两点 p0 -> p1 之间生成半径为 r 的圆柱/圆管。"""
    a = _pt_coords(p0)
    b = _pt_coords(p1)
    vec = _vec_sub(b, a)
    length = _vec_len(vec)
    if length < 1e-5:
        return None
    r_in = 0.0 if should_ignore_wall_thickness() else max(0.0, float(r_inner))
    if r_in >= float(r) - 1e-4:
        r_in = 0.0
    body = _get_prim("CYLINDER")(s, R=max(1e-4, float(r)), H=length, O=r_in)
    orient_z_to_vector(body, vec)
    body.translate(a)
    return body


def rounded_box(s, dx, dy, dz, r, anchor="bottom"):
    """XY 平面四角带精确圆角的拉伸体（纯并集实现，零布尔差集开销）。

    参数:
        dx, dy, dz: 长(X)、宽(Y)、高(Z)
        r: 圆角半径（自动钳位到 min(dx, dy)/2）
        anchor: 'bottom' / 'center' / 'min'
    """
    x = max(1e-4, float(dx))
    y = max(1e-4, float(dy))
    z = max(1e-4, float(dz))
    rad = min(max(0.0, float(r)), 0.5 * min(x, y))
    if rad <= 1e-4:
        return box_xyz(s, x, y, z, anchor=anchor)

    parts = []
    if x - 2.0 * rad > 1e-4:
        parts.append(box_xyz(s, x - 2.0 * rad, y, z, anchor="bottom"))
    if y - 2.0 * rad > 1e-4:
        parts.append(box_xyz(s, x, y - 2.0 * rad, z, anchor="bottom"))
    cx = 0.5 * x - rad
    cy = 0.5 * y - rad
    cyl = _get_prim("CYLINDER")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            c = cyl(s, R=rad, H=z, O=0.0)
            c.translate((sx * cx, sy * cy, 0.0))
            parts.append(c)

    body = unite_all(parts)
    mode = str(anchor).lower()
    if mode == "center":
        body.translate((0.0, 0.0, -0.5 * z))
    elif mode == "min":
        body.translate((0.5 * x, 0.5 * y, 0.0))
    return body


def chamfered_box(s, dx, dy, dz, c, anchor="bottom"):
    """XY 平面四角带 45° 倒角的矩形体（通过 4 个斜切盒一次性差集完成）。"""
    x = max(1e-4, float(dx))
    y = max(1e-4, float(dy))
    z = max(1e-4, float(dz))
    ch = min(max(0.0, float(c)), 0.49 * min(x, y))
    body = box_xyz(s, x, y, z, anchor="bottom")
    if ch > 1e-4:
        # 刀具边长必须足够大以完整包住整个斜切角，避免四角留下台阶
        cut_size = max(4.0 * ch, x + y)
        cut_h = z + 2.0
        cutters = []
        hx = 0.5 * x
        hy = 0.5 * y
        # 利用倒角直线的半空间偏移 (|X| + |Y| >= hx + hy - ch)
        offset_d = (hx + hy - ch) / math.sqrt(2.0) + 0.5 * cut_size
        for ang in (45.0, 135.0, 225.0, 315.0):
            rad = math.radians(ang)
            tool = box_xyz(s, cut_size, cut_size, cut_h, anchor="center")
            tool.rotateZ(ang)
            tool.translate((
                offset_d * math.cos(rad),
                offset_d * math.sin(rad),
                0.5 * z,
            ))
            cutters.append(tool)
        cut_all(body, cutters)

    mode = str(anchor).lower()
    if mode == "center":
        body.translate((0.0, 0.0, -0.5 * z))
    elif mode == "min":
        body.translate((0.5 * x, 0.5 * y, 0.0))
    return body


def rounded_slot_cutter(s, slot_len, slot_w, height, extra=1.0):
    """生成沿 X 方向延伸的跑道形长圆槽刀具（底面在 Z=-extra）。"""
    w = max(1e-4, float(slot_w))
    r = 0.5 * w
    length = max(w, float(slot_len))
    h = max(1e-4, float(height)) + 2.0 * float(extra)
    dx = length - w
    parts = []
    if dx > 1e-4:
        mid = box_xyz(s, dx, w, h, anchor="bottom")
        mid.translate((0.0, 0.0, -float(extra)))
        parts.append(mid)
    cyl_fn = _get_prim("CYLINDER")
    for sx in (-1.0, 1.0):
        cyl = cyl_fn(s, R=r, H=h, O=0.0)
        cyl.translate((sx * 0.5 * dx, 0.0, -float(extra)))
        parts.append(cyl)
    return unite_all(parts)


def rounded_slot_plate(s, dx, dy, t, slot_len, slot_w, corner_r=0.0,
                       slot_offset=(0.0, 0.0), slot_angle_deg=0.0):
    """带跑道形长圆孔（腰形孔）的连接板，默认底面中心在原点，沿 +Z 厚度 t。"""
    plate = rounded_box(s, dx, dy, t, r=corner_r, anchor="bottom")
    cutter = rounded_slot_cutter(s, slot_len, slot_w, t, extra=1.0)
    if abs(slot_angle_deg) > 1e-7:
        cutter.rotateZ(float(slot_angle_deg))
    ox, oy = float(slot_offset[0]), float(slot_offset[1])
    if abs(ox) > 1e-7 or abs(oy) > 1e-7:
        cutter.translate((ox, oy, 0.0))
    cut_all(plate, [cutter])
    return plate


def chamfered_cylinder(s, r, h, c_bot=0.0, c_top=0.0, r_inner=0.0):
    """带底/顶倒角的圆柱体（CONE + CYLINDER 纯并集实现，无差集开销）。"""
    rad = max(1e-4, float(r))
    height = max(1e-4, float(h))
    cb = min(max(0.0, float(c_bot)), rad * 0.9, height * 0.49)
    ct = min(max(0.0, float(c_top)), rad * 0.9, height * 0.49)
    mid_h = height - cb - ct

    cyl_fn = _get_prim("CYLINDER")
    cone_fn = _get_prim("CONE")
    parts = []
    if cb > 1e-4:
        parts.append(cone_fn(s, R1=rad - cb, R2=rad, H=cb, E=0.0))
    if mid_h > 1e-4:
        cyl = cyl_fn(s, R=rad, H=mid_h, O=0.0)
        if cb > 1e-4:
            cyl.translate((0.0, 0.0, cb))
        parts.append(cyl)
    if ct > 1e-4:
        top = cone_fn(s, R1=rad, R2=rad - ct, H=ct, E=0.0)
        top.translate((0.0, 0.0, cb + mid_h))
        parts.append(top)

    body = unite_all(parts)
    r_in = 0.0 if should_ignore_wall_thickness() else max(0.0, float(r_inner))
    if 1e-4 < r_in < rad - 1e-4:
        bore = cyl_fn(s, R=r_in, H=height + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    return body


def flange_ring(s, od, id=0.0, t=20.0, pcd=0.0, bolt_d=0.0, bolt_n=0,
                rf_od=0.0, rf_h=0.0, chamfer=0.0, start_deg=None,
                ignore_wall=False, face_type="RF", face_od=0.0, face_h=0.0,
                hub_od=0.0, hub_od_top=0.0, hub_h=0.0, skip_angles=None,
                anchor="bottom"):
    """标准法兰盘参数化宏件（默认底面中心在原点，沿 +Z 厚度 t）。

    支持外圆倒角、多种密封面(FF/RF/M/FM/T/G)、对焊颈部(WN)、均布螺栓孔群与避让角。
    法兰中心通孔属于可见外形，默认始终切出（ignore_wall=False）。
    """
    r_out = max(1e-4, float(od) * 0.5)
    thickness = max(1e-4, float(t))
    ftype = str(face_type or "RF").upper()
    rf_height = max(0.0, float(rf_h)) if float(rf_od) > 0.0 else 0.0
    f_od = float(face_od) if float(face_od) > 0.0 else float(rf_od)
    f_h = max(0.0, float(face_h)) if float(face_h) > 0.0 else rf_height
    neck_h = max(0.0, float(hub_h)) if float(hub_od) > 0.0 else 0.0

    # 对焊颈部位于底面下方或法兰本体之下，这里按 Z=0 起步将颈部置底、密封面置顶
    body = chamfered_cylinder(
        s, r=r_out, h=thickness, c_bot=float(chamfer), c_top=float(chamfer), r_inner=0.0
    )
    if neck_h > 1e-4:
        body.translate((0.0, 0.0, neck_h))

    cyl_fn = _get_prim("CYLINDER")
    cone_fn = _get_prim("CONE")
    extra_solids = [body]
    if neck_h > 1e-4:
        r_neck_base = min(r_out, max(1e-4, float(hub_od) * 0.5))
        r_neck_top = max(1e-4, float(hub_od_top) * 0.5) if float(hub_od_top) > 0.0 else r_neck_base
        if abs(r_neck_base - r_neck_top) < 1e-4:
            neck = cyl_fn(s, R=r_neck_base, H=neck_h, O=0.0)
        else:
            neck = cone_fn(s, R1=r_neck_top, R2=r_neck_base, H=neck_h, E=0.0)
        extra_solids.append(neck)

    z_top = neck_h + thickness
    total_h = z_top
    cutters = []

    if ftype in ("RF", "M") and rf_height > 1e-4 and float(rf_od) > 1e-4:
        rf = cyl_fn(s, R=float(rf_od) * 0.5, H=rf_height, O=0.0)
        rf.translate((0.0, 0.0, z_top))
        extra_solids.append(rf)
        total_h = z_top + rf_height
    elif ftype == "T" and f_h > 1e-4 and f_od > 1e-4:
        # 榫面：外径 f_od、内径按约 0.72*f_od 的环形凸起
        t_in = max(float(id) * 0.5 + 1.0, f_od * 0.5 * 0.72) if f_od * 0.5 > float(id) * 0.5 + 2.0 else 0.0
        tongue = cyl_fn(s, R=f_od * 0.5, H=f_h, O=t_in)
        tongue.translate((0.0, 0.0, z_top))
        extra_solids.append(tongue)
        total_h = z_top + f_h
    elif ftype == "FM" and f_h > 1e-4 and f_od > 1e-4:
        # 凹面：在顶面切出深度 f_h 的圆形凹槽
        recess = cyl_fn(s, R=min(r_out - 0.5, f_od * 0.5), H=f_h + 1.0, O=0.0)
        recess.translate((0.0, 0.0, z_top - f_h))
        cutters.append(recess)
    elif ftype == "G" and f_h > 1e-4 and f_od > 1e-4:
        # 槽面：在顶面切出环形凹槽
        g_out = min(r_out - 0.5, f_od * 0.5)
        g_in = max(float(id) * 0.5 + 1.0, g_out * 0.72) if g_out > float(id) * 0.5 + 2.0 else 0.0
        groove = cyl_fn(s, R=g_out, H=f_h + 1.0, O=g_in)
        groove.translate((0.0, 0.0, z_top - f_h))
        cutters.append(groove)

    body = unite_all(extra_solids)

    skip_bore = should_ignore_wall_thickness() if ignore_wall is None else bool(ignore_wall)
    r_in = 0.0 if skip_bore else max(0.0, float(id) * 0.5)
    if 1e-4 < r_in < r_out - 1e-4:
        bore = cyl_fn(s, R=r_in, H=total_h + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cutters.append(bore)

    nb = int(bolt_n)
    if nb > 0 and float(pcd) > 1e-4 and float(bolt_d) > 1e-4:
        ang0 = (180.0 / float(nb)) if start_deg is None else float(start_deg)
        r_bolt = float(bolt_d) * 0.5
        r_pcd = float(pcd) * 0.5
        skips = [float(a) % 360.0 for a in (skip_angles or ())]
        step = 360.0 / float(nb)
        bolt_holes = []
        for i in range(nb):
            ang = (ang0 + step * i) % 360.0
            if skips:
                hit = False
                for sa in skips:
                    diff = abs(ang - sa)
                    diff = min(diff, 360.0 - diff)
                    if diff < 1.0:
                        hit = True
                        break
                if hit:
                    continue
            h_cyl = cyl_fn(s, R=r_bolt, H=thickness + 2.0, O=0.0)
            h_cyl.translate((r_pcd, 0.0, neck_h - 1.0))
            if abs(ang) > 1e-7:
                h_cyl.rotateZ(ang)
            bolt_holes.append(h_cyl)
        if bolt_holes:
            cutters.append(unite_all(bolt_holes))

    if cutters:
        cut_all(body, cutters)

    mode = str(anchor).lower()
    if mode == "center":
        body.translate((0.0, 0.0, -0.5 * total_h))
    elif mode == "top":
        body.translate((0.0, 0.0, -total_h))
    return body


def rib_plate(s, length, height, thickness, cut_x=None, cut_z=None, anchor="bottom"):
    """直角三角形或切角加强筋板（X 方向 length，Z 方向 height，Y 方向厚 thickness）。

    默认底面落在 Z=0，X 从 0 到 length，Y 居中；anchor='center' 时整体包围盒居中。
    cut_x / cut_z 控制斜切掉的顶角尺寸，默认做满对角线三角形切角。
    """
    L = max(1e-4, float(length))
    H = max(1e-4, float(height))
    T = max(1e-4, float(thickness))
    body = box_xyz(s, L, T, H, anchor="bottom")
    body.translate((0.5 * L, 0.0, 0.0))

    cx = L if cut_x is None else min(max(0.0, float(cut_x)), L)
    cz = H if cut_z is None else min(max(0.0, float(cut_z)), H)
    if cx > 1e-4 and cz > 1e-4:
        diag = math.sqrt(cx * cx + cz * cz)
        ang_deg = math.degrees(math.atan2(cz, cx))
        cutter_len = diag * 1.6 + 2.0
        cutter_h = max(cx, cz) * 1.6 + 2.0
        cutter = box_xyz(s, cutter_len, T + 2.0, cutter_h, anchor="center")
        # 切角斜边经过 (L - cx, H) 与 (L, H - cz)，法向指向 (+cz, 0, +cx)
        nx = cz / diag
        nz = cx / diag
        mx = L - 0.5 * cx + nx * (0.5 * cutter_h)
        mz = H - 0.5 * cz + nz * (0.5 * cutter_h)
        # 右手定则下绕 +Y 旋转 +ang_deg 会把 +Z 法向转到 (+sin(ang), 0, +cos(ang)) = (+cz/diag, 0, +cx/diag)
        cutter.rotateY(ang_deg)
        cutter.translate((mx, 0.0, mz))
        cut_all(body, [cutter])
    if str(anchor).lower() == "center":
        body.translate((-0.5 * L, 0.0, -0.5 * H))
    return body


def hex_prism(s, across_flats, h, anchor="bottom"):
    """正六棱柱（如六角螺母/螺栓头），默认沿 +Z 生长。

    通过 3 个相交旋转 60° 的长方体交集实现，精度 100%。
    """
    af = max(1e-4, float(across_flats))
    height = max(1e-4, float(h))
    width_long = af * 2.0
    b1 = box_xyz(s, width_long, af, height, anchor="bottom")
    b2 = box_xyz(s, width_long, af, height, anchor="bottom")
    b2.rotateZ(60.0)
    b3 = box_xyz(s, width_long, af, height, anchor="bottom")
    b3.rotateZ(120.0)
    b1.intersectWith(b2)
    b2.erase()
    b1.intersectWith(b3)
    b3.erase()
    if str(anchor).lower() == "center":
        b1.translate((0.0, 0.0, -0.5 * height))
    return b1


def washer_ring(s, od, id, t, chamfer=0.0, anchor="bottom"):
    """平垫圈（外径 od，内径 id，厚度 t，可选外圆顶部倒角）。"""
    r_out = max(1e-4, float(od) * 0.5)
    r_in = max(0.0, min(float(id) * 0.5, r_out - 0.2))
    thickness = max(1e-4, float(t))
    ch = min(max(0.0, float(chamfer)), r_out - r_in - 0.1, thickness * 0.45) if r_in > 0 else min(max(0.0, float(chamfer)), thickness * 0.45)
    body = chamfered_cylinder(s, r=r_out, h=thickness, c_bot=0.0, c_top=ch, r_inner=0.0)
    if r_in > 1e-4:
        bore = _get_prim("CYLINDER")(s, R=r_in, H=thickness + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * thickness))
    return body


def hex_bolt(s, d, length, head_af=None, head_h=None, tip_chamfer=None, anchor="bottom"):
    """外六角螺栓（螺杆位于 Z=[0, length]，六角头位于 Z=[length, length + head_h]）。

    anchor='bottom' 时螺杆末端位于 Z=0；'under_head' 时支承面位于 Z=0；'center' 时整体居中。
    """
    dia = max(1e-4, float(d))
    L = max(1e-4, float(length))
    af = float(head_af) if head_af is not None else dia * 1.5
    hh = float(head_h) if head_h is not None else dia * 0.65
    tc = min(dia * 0.12, L * 0.25) if tip_chamfer is None else max(0.0, float(tip_chamfer))

    head = hex_prism(s, across_flats=af, h=hh, anchor="bottom")
    head.translate((0.0, 0.0, L))
    shank = chamfered_cylinder(s, r=dia * 0.5, h=L, c_bot=tc, c_top=0.0, r_inner=0.0)
    body = unite_all([shank, head])

    mode = str(anchor).lower()
    if mode == "under_head":
        body.translate((0.0, 0.0, -L))
    elif mode == "center":
        body.translate((0.0, 0.0, -0.5 * (L + hh)))
    return body


def stud_bolt(s, d, length, nut_af=None, nut_h=None, nut_offset=None,
              with_nuts=True, anchor="center"):
    """双头螺柱（可选两端六角螺母），默认沿 Z 轴居中。"""
    dia = max(1e-4, float(d))
    L = max(1e-4, float(length))
    tc = min(dia * 0.1, L * 0.1)
    rod = chamfered_cylinder(s, r=dia * 0.5, h=L, c_bot=tc, c_top=tc, r_inner=0.0)
    parts = [rod]
    if with_nuts:
        af = float(nut_af) if nut_af is not None else dia * 1.5
        nh = float(nut_h) if nut_h is not None else dia * 0.85
        off = max(0.0, min(float(nut_offset), 0.45 * L)) if nut_offset is not None else min(dia * 0.25, max(0.0, 0.15 * L))
        if L > 2.0 * (nh + off) + 0.5:
            n_bot = hex_prism(s, across_flats=af, h=nh, anchor="bottom")
            n_bot.translate((0.0, 0.0, off))
            n_top = hex_prism(s, across_flats=af, h=nh, anchor="bottom")
            n_top.translate((0.0, 0.0, L - off - nh))
            parts.extend([n_bot, n_top])
    body = unite_all(parts)
    mode = str(anchor).lower()
    if mode == "center":
        body.translate((0.0, 0.0, -0.5 * L))
    elif mode == "top":
        body.translate((0.0, 0.0, -L))
    return body


def u_bolt(s, pipe_od, rod_d, leg_extra=40.0, center_to_leg=None, anchor="center"):
    """管卡 U 型螺栓（半圆弓在 XZ 平面开口朝 -Z，两腿平行于 Z）。"""
    od = max(1.0, float(pipe_od))
    rd = max(1.0, float(rod_d))
    r_arc = 0.5 * (od + rd)
    leg = max(r_arc + 1.0, float(center_to_leg) if center_to_leg is not None else (0.5 * od + float(leg_extra)))
    cyl_fn = _get_prim("CYLINDER")

    # 尝试使用 ARC3D 构建真圆弧半圆弓，否则退化为分段圆弧
    arc_fn = _get_prim("ARC3D")
    parts = []
    # 左右两直腿：从 Z=-leg 到 Z=0
    for sx in (-1.0, 1.0):
        cyl = cyl_fn(s, R=0.5 * rd, H=leg, O=0.0)
        cyl.translate((sx * r_arc, 0.0, -leg))
        parts.append(cyl)

    if arc_fn is not None and r_arc > 0.5 * rd + 0.5:
        # 原生 ARC3D(A=90°) 的圆心位于局部 (+r_arc, +r_arc, 0)，端点在 (+r_arc, 0) 与 (0, +r_arc)。
        # 先将圆心移至原点，再旋至 XY 第一/二象限并绕 X 轴翻入 XZ 平面 (Z >= 0)。
        for ang_z in (180.0, 270.0):
            q = arc_fn(s, D=0.5 * rd, R=r_arc, A=90.0)
            q.translate((-r_arc, -r_arc, 0.0))
            q.rotateZ(ang_z)
            q.rotateX(90.0)
            parts.append(q)
    else:
        n_seg = 12
        prev = (-r_arc, 0.0, 0.0)
        for i in range(1, n_seg + 1):
            ang = math.pi * (1.0 - float(i) / float(n_seg))
            cur = (r_arc * math.cos(ang), 0.0, r_arc * math.sin(ang))
            seg = rod_between(s, prev, cur, r=0.5 * rd, r_inner=0.0)
            if seg is not None:
                parts.append(seg)
            prev = cur

    body = unite_all(parts)
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, 0.5 * (leg - r_arc)))
    elif str(anchor).lower() == "bottom":
        body.translate((0.0, 0.0, leg))
    return body
