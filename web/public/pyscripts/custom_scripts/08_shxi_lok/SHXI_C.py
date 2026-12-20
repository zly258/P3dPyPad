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

@activate(Group="Cap", FirstPortEndtypes="PL", Ports="1", TooltipShort=u"SHXI-LOK C型卡套式管帽", TooltipLong=u"盛兴洛克 SHXI-LOK C型单口卡套式管帽(Cap)，SUS316L，公制3-25mm及英制1/8-1英寸。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK C型卡套管帽主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"封闭导管外径 Tube O.D. (mm)")
@param(A=LENGTH, TooltipShort=u"管帽总长 A", TooltipLong=u"管帽端面至封闭端总长 A (mm)", Ask4Dist=True)
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"导管插入深度 D (mm)")
@param(F=LENGTH, TooltipShort=u"本体六角 F", TooltipLong=u"封闭端本体六角对边宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"螺母六角 G", TooltipLong=u"卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"本体长度 H", TooltipLong=u"本体部分长度 H (mm)")
def SHXI_C(s, T=3.0, A=20.5, D=13.5, F=12.0, G=12.0, H=13.5, ID=u'SHXI_C', **kw):
    T = max(1.0, float(T))
    A = max(10.0, float(A))
    D = max(2.0, min(float(D), A - 2.0))
    F = max(T + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(4.0, min(float(H), A - 1.5))

    r_bore = max(0.3, T / 2.0)
    r_neck = max(T / 2.0 + 0.8, min(F, G) * 0.42)
    l_fhex = max(3.5, min(A * 0.42, H * 0.55))
    l_nut = max(3.5, min(A - l_fhex - 0.8, (A - H) * 1.45))

    # Port 1 在 (0,0,0) 朝 -X，本体沿 +X 延伸 [0, A]
    o_body = _hex_x(s, F, l_fhex, A - l_fhex)
    o_shank = _cyl_x(s, r_neck, A - l_fhex + 0.5, 0.5)
    o_body.uniteWith(o_shank)
    o_shank.erase()

    o_nut = _hex_x(s, G, l_nut, 0.0)
    o_body.uniteWith(o_nut)
    o_nut.erase()

    # 盲孔（导管插入腔）
    d_hole = min(D, A - 2.0)
    if d_hole > 1.0:
        o_core = _cyl_x(s, r_bore, d_hole + 0.5, -0.5)
        o_body.subtractFrom(o_core)
        o_core.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('A', (0.0, 0.0, 0.0), (A, 0.0, 0.0))
