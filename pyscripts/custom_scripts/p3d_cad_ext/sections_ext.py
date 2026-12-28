# -*- coding: utf-8 -*-
"""Plant 3D 型钢与管廊常用截面库 (sections_ext)。

提供 H/I 型钢、槽钢、角钢、T 型钢与方/矩形管等高频结构构件，
默认沿 +Z 拉伸，底面落在 Z=0（anchor='bottom'）或整体居中（anchor='center'）。
"""

from __future__ import division

from p3d_cad_ext.csg_core import (
    cut_all,
    should_ignore_wall_thickness,
    unite_all,
)
from p3d_cad_ext.primitives_ext import box_xyz, rounded_box


def sections_ext(s):
    """单独运行本文件时，用一段 H 型钢短柱验证截面尺寸与并集质量。"""
    beam = i_beam(s, height=120.0, width=80.0, web_t=8.0, flange_t=10.0, length=200.0, anchor="bottom")
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    return beam


def _apply_anchor(body, length, anchor):
    if str(anchor).lower() == "center":
        body.translate((0.0, 0.0, -0.5 * float(length)))
    return body


def i_beam(s, height, width, web_t, flange_t, length, anchor="bottom"):
    """H/I 型钢（沿 +Z 拉伸 length，腹板高度 height 沿 X，翼缘宽度 width 沿 Y）。"""
    h = max(1e-4, float(height))
    w = max(1e-4, float(width))
    tw = max(1e-4, min(float(web_t), w))
    tf = max(1e-4, min(float(flange_t), 0.49 * h))
    L = max(1e-4, float(length))

    web_h = max(1e-4, h - 2.0 * tf)
    web = box_xyz(s, web_h, tw, L, anchor="bottom")
    f_lo = box_xyz(s, tf, w, L, anchor="bottom")
    f_lo.translate((-0.5 * (h - tf), 0.0, 0.0))
    f_hi = box_xyz(s, tf, w, L, anchor="bottom")
    f_hi.translate((0.5 * (h - tf), 0.0, 0.0))
    return _apply_anchor(unite_all([web, f_lo, f_hi]), L, anchor)


def channel_steel(s, height, width, web_t, flange_t, length, anchor="bottom"):
    """槽钢 C 型截面（沿 +Z 拉伸 length，高度 height 沿 X，腿宽 width 沿 +Y 伸出）。

    腹板外背面位于 Y = -width/2，整体在 XY 平面居中。
    """
    h = max(1e-4, float(height))
    w = max(1e-4, float(width))
    tw = max(1e-4, min(float(web_t), w))
    tf = max(1e-4, min(float(flange_t), 0.49 * h))
    L = max(1e-4, float(length))

    web = box_xyz(s, h, tw, L, anchor="bottom")
    web.translate((0.0, -0.5 * (w - tw), 0.0))
    leg_w = max(1e-4, w - tw)
    leg_y = 0.5 * tw
    f_lo = box_xyz(s, tf, leg_w, L, anchor="bottom")
    f_lo.translate((-0.5 * (h - tf), leg_y, 0.0))
    f_hi = box_xyz(s, tf, leg_w, L, anchor="bottom")
    f_hi.translate((0.5 * (h - tf), leg_y, 0.0))
    return _apply_anchor(unite_all([web, f_lo, f_hi]), L, anchor)


def angle_steel(s, leg_a, leg_b, thickness, length, anchor="bottom"):
    """等/不等边角钢 L 型截面（沿 +Z 拉伸，外角点落在 (0, 0) 并沿 +X/+Y 伸出）。"""
    a = max(1e-4, float(leg_a))
    b = max(1e-4, float(leg_b))
    t = max(1e-4, min(float(thickness), a, b))
    L = max(1e-4, float(length))

    p1 = box_xyz(s, a, t, L, anchor="bottom")
    p1.translate((0.5 * a, 0.5 * t, 0.0))
    parts = [p1]
    if b - t > 1e-4:
        p2 = box_xyz(s, t, b - t, L, anchor="bottom")
        p2.translate((0.5 * t, t + 0.5 * (b - t), 0.0))
        parts.append(p2)
    return _apply_anchor(unite_all(parts), L, anchor)


def t_beam(s, height, width, web_t, flange_t, length, anchor="bottom"):
    """T 型钢（翼缘宽度 width 沿 Y，总高 height 沿 +X 朝下/上居中布置）。"""
    h = max(1e-4, float(height))
    w = max(1e-4, float(width))
    tw = max(1e-4, min(float(web_t), w))
    tf = max(1e-4, min(float(flange_t), h))
    L = max(1e-4, float(length))

    flange = box_xyz(s, tf, w, L, anchor="bottom")
    flange.translate((0.5 * (h - tf), 0.0, 0.0))
    parts = [flange]
    web_h = h - tf
    if web_h > 1e-4:
        web = box_xyz(s, web_h, tw, L, anchor="bottom")
        web.translate((-0.5 * tf, 0.0, 0.0))
        parts.append(web)
    return _apply_anchor(unite_all(parts), L, anchor)


def rect_tube(s, dx, dy, wall_t, length, corner_r=0.0, anchor="bottom"):
    """方管 / 矩形管（沿 +Z 拉伸 length，支持外圆角与可选壁厚挖空）。"""
    x = max(1e-4, float(dx))
    y = max(1e-4, float(dy))
    L = max(1e-4, float(length))
    r_out = max(0.0, float(corner_r))
    body = rounded_box(s, x, y, L, r=r_out, anchor="bottom")

    wt = max(0.0, float(wall_t))
    if wt > 1e-4 and not should_ignore_wall_thickness():
        ix = x - 2.0 * wt
        iy = y - 2.0 * wt
        if ix > 1e-4 and iy > 1e-4:
            r_in = max(0.0, r_out - wt)
            inner = rounded_box(s, ix, iy, L + 2.0, r=r_in, anchor="bottom")
            inner.translate((0.0, 0.0, -1.0))
            cut_all(body, [inner])
    return _apply_anchor(body, L, anchor)
