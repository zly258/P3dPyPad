# -*- coding: utf-8 -*-
"""Plant 3D 端口与连接方向辅助层 (ports_ext)。

统一封装直通、任意轴线、弯头、三通/支管、四通等常见端口设置逻辑，
减少各构件脚本手写 s.setPoint() 时的坐标与外法向反向错误。
"""

from __future__ import division

import math

from p3d_cad_ext.csg_core import (
    _pt_coords,
    _vec_add,
    _vec_len,
    _vec_norm,
    _vec_scale,
    _vec_sub,
    orient_z_to_vector,
    unite_all,
)


def ports_ext(s):
    """单独运行本文件时，用带支管的简单三通验证多端口坐标与外法向。"""
    cyl = _get_prim("CYLINDER")
    run = cyl(s, R=20.0, H=120.0, O=0.0)
    run.rotateY(90.0)
    run.translate((-60.0, 0.0, 0.0))
    branch = cyl(s, R=14.0, H=55.0, O=0.0)
    orient_z_to_vector(branch, (0.0, 1.0, 0.0))
    body = unite_all([run, branch])
    set_branch_ports(s, run_len=120.0, branch_pt=(0.0, 55.0, 0.0), branch_dir=(0.0, 1.0, 0.0), centered=True)
    return body


def _get_prim(name):
    """按需解析 varmain.primitiv 原语，避免在宿主注入前导入时被永久固化为 None。"""
    try:
        import varmain.primitiv as _vp
        return getattr(_vp, name, None)
    except ImportError:
        return None


def set_port(session, pt, direction, angle=0.0):
    """设置单个端口，自动将方向归一化为单位外法向。"""
    p = _pt_coords(pt)
    d = _vec_norm(_pt_coords(direction))
    if _vec_len(d) < 1e-9:
        raise ValueError("端口方向向量不能为零向量")
    if abs(float(angle)) > 1e-9:
        session.setPoint(p, d, float(angle))
    else:
        session.setPoint(p, d)
    return (p, d)


def set_two_ports_x(session, length, centered=True, offset=(0.0, 0.0, 0.0)):
    """沿 X 轴设置一对相反方向的直通端口。

    centered=True 时端口位于 X = ±length/2；False 时位于 X = 0 与 X = length。
    """
    L = float(length)
    ox, oy, oz = _pt_coords(offset)
    x0 = -0.5 * L if centered else 0.0
    x1 = 0.5 * L if centered else L
    p0 = set_port(session, (ox + x0, oy, oz), (-1.0, 0.0, 0.0))
    p1 = set_port(session, (ox + x1, oy, oz), (1.0, 0.0, 0.0))
    return (p0, p1)


def set_two_ports_axis(session, p0, p1):
    """按任意空间线段两端 p0 -> p1 设置一对相背外法向端口。"""
    a = _pt_coords(p0)
    b = _pt_coords(p1)
    vec = _vec_sub(b, a)
    if _vec_len(vec) < 1e-9:
        raise ValueError("两个端口不能重合")
    u = _vec_norm(vec)
    port0 = set_port(session, a, _vec_scale(u, -1.0))
    port1 = set_port(session, b, u)
    return (port0, port1)


def set_elbow_ports(session, center, u1, u2, leg):
    """在弯头拐角交点 center 处，沿两切线方向 u1 / u2 各外推 leg 设置端口。

    u1、u2 均为从 center 指向各自端口方向的向量（函数内部自动归一化）。
    """
    c = _pt_coords(center)
    d1 = _vec_norm(_pt_coords(u1))
    d2 = _vec_norm(_pt_coords(u2))
    l_val = float(leg)
    p1 = _vec_add(c, _vec_scale(d1, l_val))
    p2 = _vec_add(c, _vec_scale(d2, l_val))
    return (set_port(session, p1, d1), set_port(session, p2, d2))


def set_branch_ports(session, run_len, branch_pt, branch_dir, centered=True, offset=(0.0, 0.0, 0.0)):
    """设置三通/支管台端口：主管沿 X 轴直通，支管位于 branch_pt 指向 branch_dir。"""
    p0, p1 = set_two_ports_x(session, run_len, centered=centered, offset=offset)
    p2 = set_port(session, branch_pt, branch_dir)
    return (p0, p1, p2)


def set_cross_ports(session, run_len, branch_len, centered=True, branch_axis="Y", offset=(0.0, 0.0, 0.0)):
    """设置正四通 4 个端口（主管沿 X，支管沿 branch_axis）。"""
    p0, p1 = set_two_ports_x(session, run_len, centered=centered, offset=offset)
    ox, oy, oz = _pt_coords(offset)
    cx = ox if centered else ox + 0.5 * float(run_len)
    hb = 0.5 * float(branch_len)
    ax = str(branch_axis).upper()
    if ax == "Z":
        p2 = set_port(session, (cx, oy, oz - hb), (0.0, 0.0, -1.0))
        p3 = set_port(session, (cx, oy, oz + hb), (0.0, 0.0, 1.0))
    else:
        p2 = set_port(session, (cx, oy - hb, oz), (0.0, -1.0, 0.0))
        p3 = set_port(session, (cx, oy + hb, oz), (0.0, 1.0, 0.0))
    return (p0, p1, p2, p3)
