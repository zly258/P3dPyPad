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

@activate(Group="Valve", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK CV型精小型直通卡套止回阀", TooltipLong=u"盛兴洛克 SHXI-LOK CV型精小型直通式卡套止回阀(3000-6000PSI)，同形涵盖SUS316(S)与黄铜(B)材质。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK CV型直通止回阀主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"两端卡套连接导管外径 (mm)")
@param(D_BORE=LENGTH, TooltipShort=u"通径 D_BORE", TooltipLong=u"样本册标注的 T 通径 (mm)")
@param(L=LENGTH, TooltipShort=u"总长 L", TooltipLong=u"两端卡套螺母外端面总长度 L (mm)", Ask4Dist=True)
@param(L_BODY=LENGTH, TooltipShort=u"阀体长度 L_BODY", TooltipLong=u"中部六角阀体长度 l (mm)")
@param(H=LENGTH, TooltipShort=u"螺母六角 H", TooltipLong=u"两端卡套螺母六角对边宽度 H (mm)")
@param(H1=LENGTH, TooltipShort=u"阀体六角 H1", TooltipLong=u"中部六角阀体对边宽度 H1 (mm)")
def SHXI_CV(s, T=3.18, D_BORE=2.4, L=62.0, L_BODY=30.0, H=12.0, H1=19.0, ID=u'SHXI_CV', **kw):
    T = max(2.0, float(T))
    D_BORE = max(1.0, float(D_BORE))
    L = max(30.0, float(L))
    L_BODY = max(12.0, min(float(L_BODY), L - 8.0))
    H = max(T + 2.0, float(H))
    H1 = max(H, float(H1))

    x_half = L / 2.0
    r_bore = max(0.4, min(D_BORE / 2.0, T / 2.0 - 0.2))
    r_neck = max(T / 2.0 + 0.9, H * 0.42)
    l_nut = max(4.5, min((L - L_BODY) * 0.40, H * 0.62))

    # 两段式对接六角阀体（进口侧阀体 + 出口侧阀盖，中缝带微缩颈环槽以还原真实止回阀外形）
    l_b1 = L_BODY * 0.62
    l_b2 = L_BODY - l_b1
    o_body = _hex_x(s, H1, l_b1 - 0.6, -L_BODY / 2.0)
    o_ring = _cyl_x(s, H1 * 0.44, 2.0, -L_BODY / 2.0 + l_b1 - 1.0)
    o_body.uniteWith(o_ring)
    o_ring.erase()

    o_cap = _hex_x(s, H1, l_b2 - 0.6, -L_BODY / 2.0 + l_b1 + 0.6)
    o_body.uniteWith(o_cap)
    o_cap.erase()

    o_ports = _cyl_x(s, r_neck, L - 1.0, -x_half + 0.5)
    o_body.uniteWith(o_ports)
    o_ports.erase()

    o_nl = _hex_x(s, H, l_nut, -x_half)
    o_body.uniteWith(o_nl)
    o_nl.erase()

    o_nr = _hex_x(s, H, l_nut, x_half - l_nut)
    o_body.uniteWith(o_nr)
    o_nr.erase()

    o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
