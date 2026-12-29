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

@activate(Group="Elbow", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK UE型卡套式90度弯头", TooltipLong=u"盛兴洛克 SHXI-LOK UE型双卡套式90度等径弯头(Union Elbow)，SUS316L，公制3-25mm及英制1/8-1英寸。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK UE型卡套式弯头主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"连接导管外径 Tube O.D. (mm)")
@param(A=LENGTH, TooltipShort=u"中心到端面 A", TooltipLong=u"弯头中心线交点至螺母外端面距离 A (mm)", Ask4Dist=True)
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"导管插入深度 D (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部流道最小内径 E (mm)")
@param(F=LENGTH, TooltipShort=u"本体扳手宽 F", TooltipLong=u"锻造弯头本体方/扳手平面宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"螺母六角 G", TooltipLong=u"卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"中心到本体端 H", TooltipLong=u"中心线交点至本体端面距离 H (mm)")
def SHXI_UE(s, T=3.0, A=23.5, D=13.5, E=2.4, F=9.5, G=12.0, H=16.5, ID=u'SHXI_UE', **kw):
    T = max(1.0, float(T))
    A = max(10.0, float(A))
    D = max(2.0, float(D))
    E = max(0.8, float(E))
    F = max(T + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(5.0, min(float(H), A - 1.5))

    r_bore = max(0.3, min(E / 2.0, T / 2.0 - 0.15))
    r_hub = max(F / 2.0, T / 2.0 + 1.2)
    # 颈部外径不超过中心锻造方体半宽，避免圆柱穿出方体表面并在原点截断形成缺口
    r_neck = max(T / 2.0 + 0.8, min(G * 0.42, F / 2.0 - 0.15))
    l_nut = max(3.5, min(A - r_hub - 1.0, (A - H) * 1.45))

    # 1. 外壳先全部并集（中心块 + 两臂 + 两端六角螺母）
    o_body = CORNERBOX(s, L=F, W=F, H=F).translate((-F / 2.0, -F / 2.0, -F / 2.0))
    o_arm_x = _cyl_x(s, r_neck, A - 0.5, -A + 0.5)
    o_body.uniteWith(o_arm_x)
    o_arm_x.erase()

    o_arm_y = _cyl_y(s, r_neck, A - 0.5, -A + 0.5)
    o_body.uniteWith(o_arm_y)
    o_arm_y.erase()

    o_nut_x = _hex_x(s, G, l_nut, -A)
    o_body.uniteWith(o_nut_x)
    o_nut_x.erase()

    o_nut_y = _hex_y(s, G, l_nut, -A)
    o_body.uniteWith(o_nut_y)
    o_nut_y.erase()

    # 2. 内芯合并后一次性差集贯通90度流道（铁律7）
    o_core = _cyl_x(s, r_bore, A + r_bore + 0.5, -A - 0.5)
    o_core_y = _cyl_y(s, r_bore, A + r_bore + 0.5, -A - 0.5)
    o_core.uniteWith(o_core_y)
    o_core_y.erase()
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-A, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, -A, 0.0), (0.0, -1.0, 0.0))
    s.setLinearDimension('A', (0.0, 0.0, 0.0), (-A, 0.0, 0.0))
