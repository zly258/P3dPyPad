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

@activate(Group="Coupling", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK U型卡套式直通接头", TooltipLong=u"盛兴洛克 SHXI-LOK U型双卡套式直通接头(Union)，SUS316L，适用公制3-25mm及英制1/8-1英寸导管。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK U型卡套直通接头主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"连接导管外径 Tube O.D. (mm)")
@param(A=LENGTH, TooltipShort=u"接头总长 A", TooltipLong=u"装配后两端卡套螺母外端面总长度 A (mm)", Ask4Dist=True)
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"导管插入接头体深度 D (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部流体通道最小内径 E (mm)")
@param(F=LENGTH, TooltipShort=u"本体六角 F", TooltipLong=u"接头体中部六角对边宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"螺母六角 G", TooltipLong=u"两端卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"本体长度 H", TooltipLong=u"接头体端面到端面长度 H (mm)")
def SHXI_U(s, T=3.0, A=36.4, D=13.5, E=2.4, F=12.0, G=12.0, H=22.4, ID=u'SHXI_U', **kw):
    T = max(1.0, float(T))
    A = max(10.0, float(A))
    D = max(2.0, float(D))
    E = max(0.8, float(E))
    F = max(T + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(4.0, min(float(H), A - 2.0))

    r_bore = min(E / 2.0, T / 2.0 - 0.15)
    r_bore = max(0.3, r_bore)
    r_neck = max(T / 2.0 + 1.0, min(F, G) * 0.44)
    l_hex_body = max(3.0, H * 0.36)
    l_nut = max(4.0, (A - l_hex_body) * 0.42)
    l_nut = min(l_nut, (A - l_hex_body) / 2.0 - 0.5)
    l_nut = max(2.5, l_nut)
    x_half = A / 2.0

    o_body = _hex_x(s, F, l_hex_body, -l_hex_body / 2.0)
    o_shank = _cyl_x(s, r_neck, A - 1.0, -x_half + 0.5)
    o_body.uniteWith(o_shank)
    o_shank.erase()

    o_nut_l = _hex_x(s, G, l_nut, -x_half)
    o_body.uniteWith(o_nut_l)
    o_nut_l.erase()

    o_nut_r = _hex_x(s, G, l_nut, x_half - l_nut)
    o_body.uniteWith(o_nut_r)
    o_nut_r.erase()

    o_core = _cyl_x(s, r_bore, A + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('A', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
