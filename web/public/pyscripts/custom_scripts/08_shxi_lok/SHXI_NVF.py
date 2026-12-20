# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
import math
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *


def _hex_z(s, af, h):
    u"""沿 +Z 轴 [0, h] 生成对边宽为 af 的标准正六棱柱。"""
    af = max(2.0, float(af))
    h = max(0.5, float(h))
    d_cut = af * 1.35
    b1 = BOX(s, L=af, W=h, H=d_cut)
    b2 = BOX(s, L=af, W=h, H=d_cut).rotateZ(60.0)
    b1.intersectWith(b2)
    b2.erase()
    b3 = BOX(s, L=af, W=h, H=d_cut).rotateZ(120.0)
    b1.intersectWith(b3)
    b3.erase()
    b1.translate((0.0, 0.0, h / 2.0))
    return b1


def _hex_x(s, af, h, x0):
    u"""沿 +X 轴 [x0, x0 + h] 生成对边宽为 af 的标准正六棱柱。"""
    obj = _hex_z(s, af, h).rotateY(90.0).translate((float(x0), 0.0, 0.0))
    return obj


def _hex_y(s, af, h, y0):
    u"""沿 +Y 轴 [y0, y0 + h] 生成对边宽为 af 的标准正六棱柱。"""
    obj = _hex_z(s, af, h).rotateX(-90.0).translate((0.0, float(y0), 0.0))
    return obj


def _cyl_x(s, r, h, x0):
    u"""沿 +X 轴 [x0, x0 + h] 生成实心圆柱。"""
    r = max(0.2, float(r))
    h = max(0.2, float(h))
    return CYLINDER(s, R=r, H=h, O=0.0).rotateY(90.0).translate((float(x0), 0.0, 0.0))

# ---

def _cyl_y(s, r, h, y0):
    u"""沿 +Y 轴 [y0, y0 + h] 生成实心圆柱。"""
    r = max(0.2, float(r))
    h = max(0.2, float(h))
    return CYLINDER(s, R=r, H=h, O=0.0).rotateX(-90.0).translate((0.0, float(y0), 0.0))

# ---

def _cyl_z(s, r, h, z0):
    u"""沿 +Z 轴 [z0, z0 + h] 生成实心圆柱。"""
    r = max(0.2, float(r))
    h = max(0.2, float(h))
    return CYLINDER(s, R=r, H=h, O=0.0).translate((0.0, 0.0, float(z0)))

# ---

@activate(Group="Valve", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK NVF型卡套连接方体针阀", TooltipLong=u"盛兴洛克 SHXI-LOK NVF型螺丝阀帽高压方体卡套针阀(6000PSI)，同形涵盖316SS/碳钢/Monel400材质。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK NVF型卡套针阀主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"两端卡套连接导管外径 (mm)")
@param(D=LENGTH, TooltipShort=u"手柄总宽 D", TooltipLong=u"T型手柄总长度 D (mm)")
@param(D1=LENGTH, TooltipShort=u"流道通径 D1", TooltipLong=u"阀门内部通径 D1 (mm)")
@param(L=LENGTH, TooltipShort=u"结构长度 L", TooltipLong=u"两端卡套螺母外端面结构总长 L (mm)", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"阀门总高 H", TooltipLong=u"从阀体中心轴线至手柄顶部的总高度 H (mm)", Ask4Dist=True)
@param(S=LENGTH, TooltipShort=u"方体尺寸 S", TooltipLong=u"方形阀体截面边长 S (mm)")
@param(W=LENGTH, TooltipShort=u"手柄杆径 W", TooltipLong=u"T型手柄横杆直径/厚度 W (mm)")
def SHXI_NVF(s, T=6.35, D=55.0, D1=3.0, L=65.0, H=74.0, S=22.0, W=4.0, ID=u'SHXI_NVF', **kw):
    T = max(2.0, float(T))
    D = max(20.0, float(D))
    D1 = max(1.0, float(D1))
    L = max(30.0, float(L))
    H = max(30.0, float(H))
    S = max(T + 4.0, float(S))
    W = max(2.0, float(W))

    x_half = L / 2.0
    r_bore = max(0.4, min(D1 / 2.0, T / 2.0 - 0.2))
    l_block = max(S * 1.15, min(L * 0.56, S * 1.6))
    g_nut = max(T + 4.0, min(S * 0.92, T * 1.45 + 4.0))
    l_nut = max(5.0, min((L - l_block) * 0.42, g_nut * 0.62))
    r_neck = max(T / 2.0 + 1.0, g_nut * 0.40)

    # 1. 方形阀体 + 两端卡套接管与六角螺母
    o_body = CORNERBOX(s, L=l_block, W=S, H=S).translate((-l_block / 2.0, -S / 2.0, -S / 2.0))

    o_ports = _cyl_x(s, r_neck, L - 1.0, -x_half + 0.5)
    o_body.uniteWith(o_ports)
    o_ports.erase()

    o_nl = _hex_x(s, g_nut, l_nut, -x_half)
    o_body.uniteWith(o_nl)
    o_nl.erase()

    o_nr = _hex_x(s, g_nut, l_nut, x_half - l_nut)
    o_body.uniteWith(o_nr)
    o_nr.erase()

    # 2. 螺丝阀帽 + 填料锁紧螺母 + 阀杆 + T型手柄（顶面严格到达 Z = H）
    z_top_body = S / 2.0
    h_avail = max(10.0, H - z_top_body)
    h_bonnet = h_avail * 0.34
    h_pack = h_avail * 0.22
    r_handle = max(W / 2.0, 2.5)
    z_handle_c = H - r_handle
    h_stem = max(2.0, z_handle_c - z_top_body)

    o_bonnet = _hex_z(s, S * 0.78, h_bonnet + 1.0).translate((0.0, 0.0, z_top_body - 1.0))
    o_body.uniteWith(o_bonnet)
    o_bonnet.erase()

    o_pack = _hex_z(s, S * 0.58, h_pack + 1.0).translate((0.0, 0.0, z_top_body + h_bonnet - 1.0))
    o_body.uniteWith(o_pack)
    o_pack.erase()

    o_stem = _cyl_z(s, max(2.5, S * 0.16), h_stem + 1.0, z_top_body - 0.5)
    o_body.uniteWith(o_stem)
    o_stem.erase()

    o_hub = _cyl_z(s, r_handle * 1.45, r_handle * 2.0, z_handle_c - r_handle)
    o_body.uniteWith(o_hub)
    o_hub.erase()

    o_hbar = _cyl_x(s, r_handle, D, -D / 2.0).translate((0.0, 0.0, z_handle_c))
    o_body.uniteWith(o_hbar)
    o_hbar.erase()

    # 3. 一次性挖穿内流道
    o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, H))
