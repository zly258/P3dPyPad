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

@activate(Group="Coupling", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK FC型卡套式内螺纹接头", TooltipLong=u"盛兴洛克 SHXI-LOK FC型卡套式内螺纹直通接头(Female Connector, PT/NPT)，SUS316L，公制4-25mm及英制1/8-1英寸。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK FC型内螺纹接头主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"端口1卡套侧导管外径 Tube O.D. (mm)")
@param(P_OD=LENGTH, TooltipShort=u"内螺纹公称径 P_OD", TooltipLong=u"端口2 PT/NPT 内螺纹公称外径 (mm)")
@param(A=LENGTH, TooltipShort=u"接头总长 A", TooltipLong=u"卡套螺母端面至内螺纹端面总长 A (mm)", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"内螺纹深度 B", TooltipLong=u"端口2内螺纹有效深度 B (mm)")
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"端口1导管插入深度 D (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部流道最小内径 E (mm)")
@param(F=LENGTH, TooltipShort=u"本体六角 F", TooltipLong=u"内螺纹六角本体对边宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"螺母六角 G", TooltipLong=u"端口1卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"本体长度 H", TooltipLong=u"接头本体总长度 H (mm)")
def SHXI_FC(s, T=4.0, P_OD=10.29, A=30.6, B=10.0, D=13.7, E=3.0, F=14.0, G=12.0, H=23.9, ID=u'SHXI_FC', **kw):
    T = max(1.0, float(T))
    P_OD = max(4.0, float(P_OD))
    A = max(14.0, float(A))
    B = max(4.0, min(float(B), A - 6.0))
    D = max(2.0, float(D))
    E = max(0.8, float(E))
    F = max(P_OD + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(B + 2.0, min(float(H), A - 1.5))

    x_half = A / 2.0
    r_bore = max(0.3, min(E / 2.0, T / 2.0 - 0.15))
    r_fthd = max(r_bore + 0.5, min(P_OD / 2.0 * 0.90, F / 2.0 - 1.0))
    r_neck = max(T / 2.0 + 0.8, G * 0.42)

    l_fhex = max(B + 2.0, min(A * 0.58, H * 0.72))
    l_nut = max(3.5, min((A - l_fhex) - 0.8, (A - H) * 1.45))
    x_fhex_start = x_half - l_fhex

    o_body = _hex_x(s, F, l_fhex, x_fhex_start)
    o_shank = _cyl_x(s, r_neck, (x_fhex_start - (-x_half + 0.5)) + 0.5, -x_half + 0.5)
    o_body.uniteWith(o_shank)
    o_shank.erase()

    o_nut = _hex_x(s, G, l_nut, -x_half)
    o_body.uniteWith(o_nut)
    o_nut.erase()

    # 合并内通孔与内螺纹沉孔，一次性差集
    o_core = _cyl_x(s, r_bore, A + 1.0, -x_half - 0.5)
    o_fcore = _cyl_x(s, r_fthd, B + 0.5, x_half - B)
    o_core.uniteWith(o_fcore)
    o_fcore.erase()
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('A', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
