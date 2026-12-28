# -*- coding: utf-8 -*-
"""Plant 3D 阀门与执行机构高频宏件库 (valve_ext)。

沉淀阀门家族脚本重复构建的 ISO 5211 顶台、手轮、扳手柄、阀盖法兰、
填料函与波纹管套筒等参数化组件。
"""

from __future__ import division

import math

from p3d_cad_ext.advanced_shapes import revolve_profile
from p3d_cad_ext.csg_core import (
    cut_all,
    orient_z_to_vector,
    polar_array,
    should_ignore_wall_thickness,
    unite_all,
)
from p3d_cad_ext.primitives_ext import (
    box_xyz,
    chamfered_cylinder,
    flange_ring,
    rod_between,
    rounded_box,
)


def valve_ext(s):
    """单独运行本文件时，用 ISO 5211 顶台与手轮组合验证阀门宏件。"""
    pad = iso5211_pad(s, od=70.0, height=12.0, pcd=50.0, bolt_d=7.0, bolt_n=4, bore_d=14.0, anchor="bottom")
    cyl = _get_prim("CYLINDER")
    stem = cyl(s, R=9.0, H=48.0, O=0.0)
    stem.translate((0.0, 0.0, 12.0))
    wheel = handwheel(s, wheel_d=140.0, rim_d=16.0, hub_d=28.0, hub_h=20.0, spoke_n=4, anchor="bottom")
    wheel.translate((0.0, 0.0, 50.0))
    body = unite_all([pad, stem, wheel])
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    return body


def _get_prim(name):
    """按需解析 varmain.primitiv 原语，避免在宿主注入前导入时被永久固化为 None。"""
    try:
        import varmain.primitiv as _vp
        return getattr(_vp, name, None)
    except ImportError:
        return None


def iso5211_pad(s, od, height, pcd, bolt_d, bolt_n=4, bore_d=0.0,
                square=False, corner_r=0.0, start_deg=45.0, anchor="bottom"):
    """ISO 5211 执行机构安装顶台（圆形或圆角方形，带中心孔与螺栓孔）。"""
    d_out = max(1e-4, float(od))
    h = max(1e-4, float(height))
    if square:
        cr = float(corner_r) if float(corner_r) > 0.0 else d_out * 0.14
        body = rounded_box(s, d_out, d_out, h, r=cr, anchor="bottom")
    else:
        body = chamfered_cylinder(s, r=0.5 * d_out, h=h, c_bot=0.0, c_top=min(1.0, h * 0.15), r_inner=0.0)

    cyl_fn = _get_prim("CYLINDER")
    cutters = []
    if float(bore_d) > 1e-4:
        bore = cyl_fn(s, R=0.5 * float(bore_d), H=h + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cutters.append(bore)
    nb = int(bolt_n)
    if nb > 0 and float(pcd) > 1e-4 and float(bolt_d) > 1e-4:
        r_bolt = 0.5 * float(bolt_d)
        r_pcd = 0.5 * float(pcd)
        holes = polar_array(
            s,
            lambda hdl: _shifted_hole(cyl_fn, hdl, r_bolt, h + 2.0),
            count=nb,
            radius=r_pcd,
            start_deg=float(start_deg),
            sweep_deg=360.0,
            axis="Z",
            unite=True,
        )
        if holes is not None:
            cutters.append(holes)
    if cutters:
        cut_all(body, cutters)
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * h))
    return body


def _shifted_hole(cyl_fn, handle, r, h):
    c = cyl_fn(handle, R=r, H=h, O=0.0)
    c.translate((0.0, 0.0, -1.0))
    return c


def handwheel(s, wheel_d, rim_d, hub_d, hub_h, spoke_n=4, spoke_d=None,
              bore_d=0.0, rim_z=None, anchor="bottom"):
    """阀门手轮（轮毂 + 均布轮辐 + TORUS 轮缘，默认底面落在 Z=0）。"""
    wd = max(10.0, float(wheel_d))
    rd = max(2.0, min(float(rim_d), wd * 0.35))
    r_major = max(rd * 0.5 + 1.0, 0.5 * (wd - rd))
    hd = max(2.0, float(hub_d))
    hh = max(2.0, float(hub_h))
    sd = float(spoke_d) if spoke_d is not None else max(2.0, rd * 0.65)
    rz = 0.5 * hh if rim_z is None else float(rim_z)

    torus_fn = _get_prim("TORUS")
    cyl_fn = _get_prim("CYLINDER")

    hub = chamfered_cylinder(s, r=0.5 * hd, h=hh, c_bot=0.0, c_top=min(1.5, hh * 0.15), r_inner=0.0)
    parts = [hub]

    if torus_fn is not None:
        rim = torus_fn(s, R1=r_major, R2=0.5 * rd)
        rim.translate((0.0, 0.0, rz))
        parts.append(rim)
    else:
        n_rim = 24
        for i in range(n_rim):
            a0 = 2.0 * math.pi * float(i) / float(n_rim)
            a1 = 2.0 * math.pi * float(i + 1) / float(n_rim)
            p0 = (r_major * math.cos(a0), r_major * math.sin(a0), rz)
            p1 = (r_major * math.cos(a1), r_major * math.sin(a1), rz)
            seg = rod_between(s, p0, p1, r=0.5 * rd, r_inner=0.0)
            if seg is not None:
                parts.append(seg)

    ns = max(0, int(spoke_n))
    for i in range(ns):
        ang = 2.0 * math.pi * float(i) / float(ns)
        p0 = (0.25 * hd * math.cos(ang), 0.25 * hd * math.sin(ang), 0.5 * hh)
        p1 = (r_major * math.cos(ang), r_major * math.sin(ang), rz)
        sp = rod_between(s, p0, p1, r=0.5 * sd, r_inner=0.0)
        if sp is not None:
            parts.append(sp)

    body = unite_all(parts)
    if float(bore_d) > 1e-4 and not should_ignore_wall_thickness():
        bore = cyl_fn(s, R=0.5 * float(bore_d), H=hh + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])

    if str(anchor).lower() == "center":
        z_min = min(0.0, rz - 0.5 * rd)
        z_max = max(hh, rz + 0.5 * rd)
        body.translate((0.0, 0.0, -0.5 * (z_min + z_max)))
    return body


def lever_handle(s, length, width, thickness, hub_d, hub_h,
                 offset_z=0.0, grip_l=0.0, grip_d=0.0, anchor="bottom"):
    """阀门扳手柄（轮毂 + 扁钢臂 + 可选防滑圆握套，臂沿 +X 延伸）。"""
    L = max(10.0, float(length))
    w = max(2.0, float(width))
    t = max(1.0, float(thickness))
    hd = max(2.0, float(hub_d))
    hh = max(2.0, float(hub_h))
    oz = float(offset_z)

    hub = chamfered_cylinder(s, r=0.5 * hd, h=hh, c_bot=0.0, c_top=min(1.0, hh * 0.12), r_inner=0.0)
    arm_z = hh + oz
    arm = box_xyz(s, L, w, t, anchor="bottom")
    arm.translate((0.5 * L, 0.0, arm_z))
    parts = [hub, arm]

    if abs(oz) > 1e-4:
        riser = box_xyz(s, max(t, hd * 0.6), w, abs(oz) + t, anchor="bottom")
        riser.translate((0.0, 0.0, hh if oz > 0 else arm_z))
        parts.append(riser)

    gl = max(0.0, float(grip_l))
    gd = max(0.0, float(grip_d))
    if gl > 1e-4 and gd > 1e-4:
        cyl_fn = _get_prim("CYLINDER")
        grip = cyl_fn(s, R=0.5 * gd, H=gl, O=0.0)
        orient_z_to_vector(grip, (1.0, 0.0, 0.0))
        grip.translate((L - gl, 0.0, arm_z + 0.5 * t))
        parts.append(grip)

    body = unite_all(parts)
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * (arm_z + t)))
    return body


def bonnet_flange(s, od, t, neck_od=0.0, neck_h=0.0, pcd=0.0, bolt_d=0.0,
                  bolt_n=0, bore_d=0.0, chamfer=1.5, anchor="bottom"):
    """阀盖/中分合箱法兰（带可选上部脖颈与中心孔）。"""
    d_out = max(1e-4, float(od))
    th = max(1e-4, float(t))
    base = flange_ring(
        s, od=d_out, id=0.0, t=th, pcd=pcd, bolt_d=bolt_d, bolt_n=bolt_n,
        rf_od=0.0, rf_h=0.0, chamfer=chamfer, face_type="FF", anchor="bottom",
    )
    parts = [base]
    nh = max(0.0, float(neck_h))
    nd = max(0.0, float(neck_od))
    if nh > 1e-4 and nd > 1e-4:
        neck = chamfered_cylinder(s, r=0.5 * nd, h=nh, c_bot=0.0, c_top=min(1.5, nh * 0.12), r_inner=0.0)
        neck.translate((0.0, 0.0, th))
        parts.append(neck)
    body = unite_all(parts)
    if float(bore_d) > 1e-4 and not should_ignore_wall_thickness():
        bore = _get_prim("CYLINDER")(s, R=0.5 * float(bore_d), H=th + nh + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * (th + nh)))
    return body


def stuffing_box(s, od, id, height, gland_od=None, gland_h=None,
                 flange_w=None, flange_t=None, anchor="bottom"):
    """阀门填料函 + 顶部压盖与压盖法兰（默认底面在 Z=0）。"""
    d_out = max(2.0, float(od))
    d_in = max(0.0, min(float(id), d_out - 0.5))
    h = max(2.0, float(height))
    g_od = float(gland_od) if gland_od is not None else d_out * 0.78
    g_h = float(gland_h) if gland_h is not None else h * 0.35
    fw = float(flange_w) if flange_w is not None else d_out * 1.65
    ft = float(flange_t) if flange_t is not None else max(4.0, h * 0.22)

    body_cyl = chamfered_cylinder(s, r=0.5 * d_out, h=h, c_bot=0.0, c_top=min(1.0, h * 0.1), r_inner=0.0)
    gland = chamfered_cylinder(s, r=0.5 * g_od, h=g_h, c_bot=0.0, c_top=min(1.0, g_h * 0.15), r_inner=0.0)
    gland.translate((0.0, 0.0, h))
    g_flange = rounded_box(s, fw, d_out * 1.05, ft, r=d_out * 0.28, anchor="bottom")
    g_flange.translate((0.0, 0.0, h))
    body = unite_all([body_cyl, gland, g_flange])

    total_h = h + g_h
    if d_in > 1e-4 and not should_ignore_wall_thickness():
        bore = _get_prim("CYLINDER")(s, R=0.5 * d_in, H=total_h + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * total_h))
    return body


def bellows_sleeve(s, od, id, length, waves=6, wave_depth=None, anchor="bottom"):
    """波纹管套筒示意（基于 revolve_profile 高效叠拼波峰/波谷）。"""
    r_out = max(2.0, float(od) * 0.5)
    r_in = max(0.0, min(float(id) * 0.5, r_out - 0.5))
    L = max(4.0, float(length))
    nw = max(1, int(waves))
    wd = float(wave_depth) if wave_depth is not None else max(1.0, min(r_out * 0.18, (r_out - r_in) * 0.6 if r_in > 0 else r_out * 0.18))
    r_valley = max(r_in + 0.5 if r_in > 0 else 1.0, r_out - wd)

    pts = [(r_valley, 0.0)]
    step = L / float(nw)
    for i in range(nw):
        z0 = step * i
        pts.append((r_out, z0 + 0.25 * step))
        pts.append((r_out, z0 + 0.50 * step))
        pts.append((r_valley, z0 + 0.75 * step))
        pts.append((r_valley, z0 + step))
    body = revolve_profile(s, pts, r_inner=r_in)
    if body is not None and str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * L))
    return body
