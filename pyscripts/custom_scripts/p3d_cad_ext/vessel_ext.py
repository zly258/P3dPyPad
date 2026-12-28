# -*- coding: utf-8 -*-
"""Plant 3D 容器与设备高频特征库 (vessel_ext)。

提供标准椭圆/碟形/半球封头、卧式容器鞍座、立式容器吊耳/支耳与裙座等
常用压力容器参数化组件。
"""

from __future__ import division

import math

from p3d_cad_ext.csg_core import (
    cut_all,
    should_ignore_wall_thickness,
    unite_all,
)
from p3d_cad_ext.primitives_ext import box_xyz, chamfered_cylinder


def vessel_ext(s):
    """单独运行本文件时，用原生解析曲面 2:1 椭圆封头的短筒体演示容器特征。"""
    cyl = _get_prim("CYLINDER")
    shell = cyl(s, R=60.0, H=80.0, O=0.0)
    head = ellipsoidal_head(s, od=120.0, wall_t=0.0, ratio=0.25, straight_h=12.0, orientation="top")
    head.translate((0.0, 0.0, 80.0))
    body = unite_all([shell, head])
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    return body


def _get_prim(name):
    """按需解析 varmain.primitiv / varmain.var_basic 原语，避免提前导入固化为 None。"""
    for mod_name in ("varmain.primitiv", "varmain.var_basic"):
        try:
            mod = __import__(mod_name, fromlist=[name])
            val = getattr(mod, name, None)
            if val is not None:
                return val
        except ImportError:
            pass
    return None


def _make_ellipsoid_head(s, r, h_dome):
    """调用原生解析椭球封头 ELLIPSOIDHEAD（避免分段 CONE 折面近似）。"""
    fn = _get_prim("ELLIPSOIDHEAD")
    if fn is None:
        return None
    if abs(float(h_dome) - 0.5 * float(r)) < 1e-4:
        return fn(s, R=float(r))
    try:
        return fn(s, R=float(r), H=float(h_dome))
    except TypeError:
        return fn(s, R=float(r))


def _assemble_analytic_head(s, r_out, straight_h, outer_dome, inner_dome, r_in, wall_t, orientation):
    """拼装直边段 + 原生解析曲面封头，并按需切出内腔与翻转朝向。"""
    cyl_fn = _get_prim("CYLINDER")
    sh = max(0.0, float(straight_h))
    parts = []
    if sh > 1e-4:
        parts.append(cyl_fn(s, R=r_out, H=sh, O=0.0))
        # 微量重叠避免底面共面求并退化
        outer_dome.translate((0.0, 0.0, sh))
    parts.append(outer_dome)
    body = unite_all(parts)

    wt = max(0.0, float(wall_t))
    if wt > 1e-4 and inner_dome is not None and not should_ignore_wall_thickness():
        cut_parts = []
        if sh > 1e-4:
            cut_cyl = cyl_fn(s, R=r_in, H=sh + 2.0, O=0.0)
            cut_cyl.translate((0.0, 0.0, -1.0))
            cut_parts.append(cut_cyl)
            inner_dome.translate((0.0, 0.0, sh))
        else:
            inner_dome.translate((0.0, 0.0, -1.0))
        cut_parts.append(inner_dome)
        cut_all(body, cut_parts)

    if str(orientation).lower() == "bottom":
        body.rotateX(180.0)
    return body


def ellipsoidal_head(s, od, wall_t=0.0, ratio=0.25, straight_h=0.0,
                     orientation="top", segments=14):
    """标准椭球封头（原生 ELLIPSOIDHEAD 真曲面，默认 2:1 椭圆，曲面高 = od * ratio）。

    orientation='top' 时直边位于 Z=[0, straight_h]，凸面朝 +Z；'bottom' 时绕 X 翻至 -Z。
    segments 参数仅保留向后兼容，已改用原生解析曲面不再做折面近似。
    """
    _ = segments
    r_out = max(1.0, float(od) * 0.5)
    h_dome = max(1.0, float(od) * float(ratio))
    wt = max(0.0, min(float(wall_t), r_out * 0.45, h_dome * 0.45))

    outer_dome = _make_ellipsoid_head(s, r_out, h_dome)
    inner_dome = None
    r_in = max(0.5, r_out - wt)
    if wt > 1e-4 and not should_ignore_wall_thickness():
        h_in = max(0.5, h_dome - wt + (0.0 if float(straight_h) > 1e-4 else 1.0))
        inner_dome = _make_ellipsoid_head(s, r_in, h_in)
    return _assemble_analytic_head(s, r_out, straight_h, outer_dome, inner_dome, r_in, wt, orientation)


def hemispherical_head(s, od, wall_t=0.0, straight_h=0.0, orientation="top", segments=14):
    """半球形封头（原生 HALFSPHERE 真曲面，曲面高 = od/2）。"""
    _ = segments
    hs_fn = _get_prim("HALFSPHERE")
    r_out = max(1.0, float(od) * 0.5)
    wt = max(0.0, min(float(wall_t), r_out * 0.45))
    outer_dome = hs_fn(s, R=r_out)
    inner_dome = None
    r_in = max(0.5, r_out - wt)
    if wt > 1e-4 and not should_ignore_wall_thickness():
        inner_dome = hs_fn(s, R=r_in)
    return _assemble_analytic_head(s, r_out, straight_h, outer_dome, inner_dome, r_in, wt, orientation)


def torispherical_head(s, od, wall_t=0.0, crown_r=None, knuckle_r=None,
                       straight_h=0.0, orientation="top", segments=14):
    """碟形封头（优先原生 TORISPHERICHEAD/TORISPHERICHEADH 真曲面，回退 ELLIPSOIDHEAD）。

    crown_r / knuckle_r / segments 保留签名兼容，标准盘高按约 0.194*od。
    """
    _ = (crown_r, knuckle_r, segments)
    d_out = max(2.0, float(od))
    r_out = 0.5 * d_out
    h_dish = d_out * 0.194
    wt = max(0.0, min(float(wall_t), r_out * 0.4, h_dish * 0.45))

    th_fn = _get_prim("TORISPHERICHEAD") or _get_prim("TORISPHERICHEADH")
    if th_fn is not None:
        try:
            outer_dome = th_fn(s, R=r_out) if th_fn.__name__ == "TORISPHERICHEAD" else th_fn(s, R=r_out, H=h_dish)
            inner_dome = None
            r_in = max(0.5, r_out - wt)
            if wt > 1e-4 and not should_ignore_wall_thickness():
                h_in = max(0.5, h_dish - wt + (0.0 if float(straight_h) > 1e-4 else 1.0))
                inner_fn = _get_prim("TORISPHERICHEADH") or th_fn
                inner_dome = inner_fn(s, R=r_in, H=h_in) if inner_fn.__name__ == "TORISPHERICHEADH" else inner_fn(s, R=r_in)
            return _assemble_analytic_head(s, r_out, straight_h, outer_dome, inner_dome, r_in, wt, orientation)
        except Exception:
            pass
    return ellipsoidal_head(s, od=d_out, wall_t=wt, ratio=0.194, straight_h=straight_h, orientation=orientation)


def saddle_support(s, vessel_od, saddle_w, saddle_h, saddle_t,
                   base_l, base_w, base_t, wrap_deg=120.0):
    """卧式容器鞍座（底板 + 腹板，顶部按容器外径弧面切槽）。

    底板底面落在 Z=0，筒体中心轴沿 Y 轴位于 (0, 0, saddle_h + vessel_od/2)。
    """
    od = max(10.0, float(vessel_od))
    r_v = 0.5 * od
    sw = max(4.0, float(saddle_w))
    sh = max(4.0, float(saddle_h))
    st = max(2.0, float(saddle_t))
    bl = max(sw, float(base_l))
    bw = max(st, float(base_w))
    bt = max(2.0, float(base_t))

    half_wrap = math.radians(max(20.0, min(160.0, float(wrap_deg))) * 0.5)
    z_axis = sh + r_v
    web_top_z = z_axis - r_v * math.cos(half_wrap)

    base = box_xyz(s, bl, bw, bt, anchor="bottom")
    web_h = max(2.0, web_top_z - bt)
    web = box_xyz(s, sw, st, web_h, anchor="bottom")
    web.translate((0.0, 0.0, bt))
    body = unite_all([base, web])

    # 用沿 Y 轴的圆柱切出贴合筒体外壁的弧槽
    cyl_fn = _get_prim("CYLINDER")
    cut_cyl = cyl_fn(s, R=r_v, H=max(st, bw) + 4.0, O=0.0)
    cut_cyl.rotateX(-90.0)
    cut_cyl.translate((0.0, -0.5 * (max(st, bw) + 4.0), z_axis))
    cut_all(body, [cut_cyl])
    return body


def lifting_lug(s, width, height, thickness, hole_d, top_r=None, anchor="bottom"):
    """容器吊耳（矩形底板 + 顶部圆耳 + 吊孔）。

    宽度沿 X，厚度沿 Y（居中），高度沿 +Z。
    """
    w = max(4.0, float(width))
    h = max(4.0, float(height))
    t = max(1.0, float(thickness))
    hd = max(0.0, float(hole_d))
    tr = min(0.5 * w, 0.5 * h) if top_r is None else min(max(0.5 * hd + 1.0, float(top_r)), 0.5 * w, h * 0.9)

    cyl_fn = _get_prim("CYLINDER")
    rect_h = max(1.0, h - tr)
    plate = box_xyz(s, w, t, rect_h, anchor="bottom")
    cap = cyl_fn(s, R=tr, H=t, O=0.0)
    cap.rotateX(-90.0)
    cap.translate((0.0, -0.5 * t, rect_h))
    body = unite_all([plate, cap])

    if hd > 1e-4:
        hole = cyl_fn(s, R=0.5 * hd, H=t + 2.0, O=0.0)
        hole.rotateX(-90.0)
        hole.translate((0.0, -0.5 * t - 1.0, rect_h))
        cut_all(body, [hole])
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * h))
    return body


def support_lug(s, width, depth, height, thickness, rib_t=None, anchor="bottom"):
    """立式容器支耳（底承压板 + 两侧加强立板）。

    底板底面落在 Z=0，X 方向宽 width，Y 方向伸出 depth（从 0 到 depth），高 height。
    """
    w = max(4.0, float(width))
    d = max(4.0, float(depth))
    h = max(4.0, float(height))
    t = max(1.0, float(thickness))
    rt = t if rib_t is None else max(1.0, min(float(rib_t), 0.45 * w))

    base = box_xyz(s, w, d, t, anchor="bottom")
    base.translate((0.0, 0.5 * d, 0.0))
    parts = [base]
    if h > t + 1e-4:
        for sx in (-1.0, 1.0):
            rib = box_xyz(s, rt, d, h - t, anchor="bottom")
            rib.translate((sx * 0.5 * (w - rt), 0.5 * d, t))
            parts.append(rib)
    body = unite_all(parts)
    if str(anchor).lower() == "center":
        body.translate((0.0, -0.5 * d, -0.5 * h))
    return body


def skirt_support(s, od, height, wall_t=0.0, base_od=None, base_t=0.0, anchor="bottom"):
    """立式容器裙座（圆筒 + 可选底部环板，底面落在 Z=0）。"""
    r_out = max(2.0, float(od) * 0.5)
    h = max(2.0, float(height))
    bt = max(0.0, float(base_t)) if (base_od is not None and float(base_od) > 0.0) else 0.0
    cyl_fn = _get_prim("CYLINDER")

    parts = []
    if bt > 1e-4:
        r_base = max(r_out, float(base_od) * 0.5)
        ring = chamfered_cylinder(s, r=r_base, h=bt, c_bot=0.0, c_top=min(1.5, bt * 0.15), r_inner=0.0)
        parts.append(ring)

    shell = cyl_fn(s, R=r_out, H=h, O=0.0)
    if bt > 1e-4:
        shell.translate((0.0, 0.0, bt))
    parts.append(shell)
    body = unite_all(parts)

    total_h = h + bt
    wt = max(0.0, float(wall_t))
    if wt > 1e-4 and r_out - wt > 1.0 and not should_ignore_wall_thickness():
        bore = cyl_fn(s, R=r_out - wt, H=total_h + 2.0, O=0.0)
        bore.translate((0.0, 0.0, -1.0))
        cut_all(body, [bore])
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * total_h))
    return body
