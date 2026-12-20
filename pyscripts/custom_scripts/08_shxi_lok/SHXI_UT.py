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

@activate(Group="Tee", FirstPortEndtypes="PL", Ports="3", TooltipShort=u"SHXI-LOK UT型卡套式三通接头", TooltipLong=u"盛兴洛克 SHXI-LOK UT型双卡套式等径三通接头(Union Tee)，SUS316L，公制3-25mm及英制1/8-1英寸。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK UT型卡套式三通主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"连接导管外径 Tube O.D. (mm)")
@param(A=LENGTH, TooltipShort=u"中心到支端 A", TooltipLong=u"三通中心至端口螺母外端面距离 A (mm)", Ask4Dist=True)
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"导管插入深度 D (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部流道最小内径 E (mm)")
@param(F=LENGTH, TooltipShort=u"本体扳手宽 F", TooltipLong=u"锻造三通本体扳手平面宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"螺母六角 G", TooltipLong=u"卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"中心到本体端 H", TooltipLong=u"中心至本体端面距离 H (mm)")
@param(J=LENGTH, TooltipShort=u"本体总长 J", TooltipLong=u"主管方向本体总长 J (mm)")
@param(K=LENGTH, TooltipShort=u"主管总长 K", TooltipLong=u"主管方向两端螺母外端面总长 K (mm)", Ask4Dist=True)
def SHXI_UT(s, T=3.0, A=22.7, D=13.5, E=2.4, F=9.5, G=12.0, H=15.7, J=31.4, K=45.4, ID=u'SHXI_UT', **kw):
    T = max(1.0, float(T))
    A = max(10.0, float(A))
    D = max(2.0, float(D))
    E = max(0.8, float(E))
    F = max(T + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(5.0, min(float(H), A - 1.5))
    J = max(10.0, float(J))
    K = max(20.0, float(K))

    x_half = K / 2.0
    r_bore = max(0.3, min(E / 2.0, T / 2.0 - 0.15))
    r_neck = max(T / 2.0 + 0.8, G * 0.42)
    l_nut = max(3.5, min(A - F / 2.0 - 1.0, (A - H) * 1.45))

    # 1. 先并外壳
    o_body = CORNERBOX(s, L=F, W=F, H=F).translate((-F / 2.0, -F / 2.0, -F / 2.0))
    o_run = _cyl_x(s, r_neck, K - 1.0, -x_half + 0.5)
    o_body.uniteWith(o_run)
    o_run.erase()

    o_branch = _cyl_y(s, r_neck, A - 0.5, 0.0)
    o_body.uniteWith(o_branch)
    o_branch.erase()

    o_n1 = _hex_x(s, G, l_nut, -x_half)
    o_body.uniteWith(o_n1)
    o_n1.erase()

    o_n2 = _hex_x(s, G, l_nut, x_half - l_nut)
    o_body.uniteWith(o_n2)
    o_n2.erase()

    o_n3 = _hex_y(s, G, l_nut, A - l_nut)
    o_body.uniteWith(o_n3)
    o_n3.erase()

    # 2. 内芯合并后一次性差集（铁律7）
    o_core = _cyl_x(s, r_bore, K + 1.0, -x_half - 0.5)
    o_core_b = _cyl_y(s, r_bore, A + 0.5, 0.0)
    o_core.uniteWith(o_core_b)
    o_core_b.erase()
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, A, 0.0), (0.0, 1.0, 0.0))
    s.setLinearDimension('K', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
    s.setLinearDimension('A', (0.0, 0.0, 0.0), (0.0, A, 0.0))
