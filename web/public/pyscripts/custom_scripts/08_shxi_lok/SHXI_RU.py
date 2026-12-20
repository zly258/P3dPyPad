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

@activate(Group="Reducer", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK RU型卡套式异径直通接头", TooltipLong=u"盛兴洛克 SHXI-LOK RU型卡套式异径直通接头(Reducing Union)，支持公制转公制、公制转英制及英制转英制。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK RU型异径直通接头主要尺寸")
@param(T1=LENGTH, TooltipShort=u"左端管径 T1", TooltipLong=u"端口1连接导管外径 T1 (mm)")
@param(T2=LENGTH, TooltipShort=u"右端管径 T2", TooltipLong=u"端口2连接导管外径 T2 (mm)")
@param(A=LENGTH, TooltipShort=u"接头总长 A", TooltipLong=u"装配后两端总长 A (mm)", Ask4Dist=True)
@param(D1=LENGTH, TooltipShort=u"左端插深 D1", TooltipLong=u"端口1导管插入深度 D1 (mm)")
@param(D2=LENGTH, TooltipShort=u"右端插深 D2", TooltipLong=u"端口2导管插入深度 D2 (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部最小通径 E (mm)")
@param(G1=LENGTH, TooltipShort=u"左螺母六角 G1", TooltipLong=u"端口1卡套螺母六角对边宽度 G1 (mm)")
@param(G2=LENGTH, TooltipShort=u"右螺母六角 G2", TooltipLong=u"端口2卡套螺母六角对边宽度 G2 (mm)")
@param(F=LENGTH, TooltipShort=u"本体六角 F", TooltipLong=u"接头体中部六角对边宽度 F (mm)")
@param(H=LENGTH, TooltipShort=u"本体长度 H", TooltipLong=u"接头体端面到端面长度 H (mm)")
def SHXI_RU(s, T1=3.0, T2=6.0, A=40.0, D1=13.5, D2=15.8, E=2.4, G1=12.0, G2=14.0, F=14.0, H=25.2, ID=u'SHXI_RU', **kw):
    T1 = max(1.0, float(T1))
    T2 = max(1.0, float(T2))
    A = max(12.0, float(A))
    D1 = max(2.0, float(D1))
    D2 = max(2.0, float(D2))
    E = max(0.8, float(E))
    G1 = max(T1 + 2.0, float(G1))
    G2 = max(T2 + 2.0, float(G2))
    F = max(min(G1, G2), float(F))
    H = max(4.0, min(float(H), A - 2.0))

    r_bore = max(0.3, min(E / 2.0, min(T1, T2) / 2.0 - 0.15))
    r_n1 = max(T1 / 2.0 + 0.9, G1 * 0.42)
    r_n2 = max(T2 / 2.0 + 0.9, G2 * 0.42)
    l_hex_body = max(3.0, H * 0.34)
    x_half = A / 2.0
    l_nut1 = max(2.5, min((x_half - l_hex_body / 2.0) - 0.5, (A - l_hex_body) * 0.36))
    l_nut2 = max(2.5, min((x_half - l_hex_body / 2.0) - 0.5, (A - l_hex_body) * 0.40))

    o_body = _hex_x(s, F, l_hex_body, -l_hex_body / 2.0)
    o_s1 = _cyl_x(s, r_n1, x_half, -x_half + 0.5)
    o_body.uniteWith(o_s1)
    o_s1.erase()

    o_s2 = _cyl_x(s, r_n2, x_half, -0.5)
    o_body.uniteWith(o_s2)
    o_s2.erase()

    o_nut1 = _hex_x(s, G1, l_nut1, -x_half)
    o_body.uniteWith(o_nut1)
    o_nut1.erase()

    o_nut2 = _hex_x(s, G2, l_nut2, x_half - l_nut2)
    o_body.uniteWith(o_nut2)
    o_nut2.erase()

    o_core = _cyl_x(s, r_bore, A + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('A', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
