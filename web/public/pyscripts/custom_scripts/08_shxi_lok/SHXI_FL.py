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

@activate(Group="Filter", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK FL型同轴直通过滤器", TooltipLong=u"盛兴洛克 SHXI-LOK FL系列同轴配置直通过滤器(6000PSI)，同形涵盖不锈钢与黄铜材质，兼容卡套端与内螺纹端。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK FL型直通过滤器主要尺寸")
@param(T=LENGTH, TooltipShort=u"接口管径 T", TooltipLong=u"连接导管外径或内螺纹公称外径 (mm)")
@param(L_BODY=LENGTH, TooltipShort=u"壳体长 L_BODY", TooltipLong=u"中部滤芯壳体六角长度 l (mm)")
@param(L=LENGTH, TooltipShort=u"总长 L", TooltipLong=u"过滤器端面至端面总长度 L (mm)", Ask4Dist=True)
@param(L1=LENGTH0, TooltipShort=u"本体长 L1", TooltipLong=u"含卡套接头本体长度 L1（内螺纹型号填0.0）(mm)")
@param(H1=LENGTH, TooltipShort=u"壳体六角 H1", TooltipLong=u"中部主壳体六角对边宽度 H1 (mm)")
@param(H2=LENGTH0, TooltipShort=u"螺母六角 H2", TooltipLong=u"两端卡套螺母六角对边宽度 H2（内螺纹型号填0.0）(mm)")
def SHXI_FL(s, T=6.0, L_BODY=26.0, L=76.5, L1=41.0, H1=19.0, H2=14.0, ID=u'SHXI_FL', **kw):
    T = max(2.0, float(T))
    L_BODY = max(10.0, float(L_BODY))
    L = max(L_BODY + 6.0, float(L))
    L1 = float(L1)
    H1 = max(T + 3.0, float(H1))
    H2 = float(H2)

    x_half = L / 2.0
    r_bore = max(0.8, min(T * 0.35, H1 * 0.25))

    if H2 <= 0.0:
        # 内螺纹型 (FL-02F / 03F / 04F)：整段加长六角壳体 + 内螺纹端腔
        o_body = _hex_x(s, H1, L, -x_half)
        r_fthd = max(r_bore + 0.5, min(T * 0.44, H1 / 2.0 - 1.2))
        d_thd = min(14.0, (L - L_BODY) * 0.45)
        o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
        if d_thd > 2.0:
            o_c1 = _cyl_x(s, r_fthd, d_thd + 0.5, -x_half - 0.5)
            o_core.uniteWith(o_c1)
            o_c1.erase()
            o_c2 = _cyl_x(s, r_fthd, d_thd + 0.5, x_half - d_thd)
            o_core.uniteWith(o_c2)
            o_c2.erase()
        o_body.subtractFrom(o_core)
        o_core.erase()
    else:
        # 卡套型 (FL-*OD)：两段对接六角主壳体 + 两端卡套颈段与六角螺母
        H2 = max(T + 2.0, H2)
        if L1 <= L_BODY:
            L1 = L_BODY + (L - L_BODY) * 0.45
        r_neck = max(T / 2.0 + 0.9, H2 * 0.42)
        l_nut = max(4.5, min((L - L_BODY) * 0.36, H2 * 0.65))

        l_shell = max(L_BODY, min(L1, L - 2.0 * l_nut - 2.0))
        l_left = l_shell * 0.62
        l_right = l_shell - l_left
        o_body = _hex_x(s, H1, l_left - 0.5, -l_shell / 2.0)
        o_seam = _cyl_x(s, H1 * 0.44, 2.0, -l_shell / 2.0 + l_left - 1.0)
        o_body.uniteWith(o_seam)
        o_seam.erase()

        o_cap = _hex_x(s, H1, l_right - 0.5, -l_shell / 2.0 + l_left + 0.5)
        o_body.uniteWith(o_cap)
        o_cap.erase()

        o_ports = _cyl_x(s, r_neck, L - 1.0, -x_half + 0.5)
        o_body.uniteWith(o_ports)
        o_ports.erase()

        o_nl = _hex_x(s, H2, l_nut, -x_half)
        o_body.uniteWith(o_nl)
        o_nl.erase()

        o_nr = _hex_x(s, H2, l_nut, x_half - l_nut)
        o_body.uniteWith(o_nr)
        o_nr.erase()

        o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
        o_body.subtractFrom(o_core)
        o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
