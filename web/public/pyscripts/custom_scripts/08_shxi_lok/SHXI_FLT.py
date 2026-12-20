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

@activate(Group="Filter", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK FLT型三通T型过滤器", TooltipLong=u"盛兴洛克 SHXI-LOK FLT系列三通型(T型)气体过滤器(6000PSI)，底部可拆滤芯筒，同形涵盖不锈钢与黄铜材质。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK FLT型T型过滤器主要尺寸")
@param(T=LENGTH, TooltipShort=u"接口管径 T", TooltipLong=u"连接导管外径或内螺纹公称外径 (mm)")
@param(L_BODY=LENGTH, TooltipShort=u"主体宽度 L_BODY", TooltipLong=u"T型过滤器上阀体长度 l (mm)")
@param(L=LENGTH, TooltipShort=u"端到端总长 L", TooltipLong=u"进出口端面总长度 L (mm)", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"过滤器总高 H", TooltipLong=u"从主通道顶至底部滤芯螺母底面高度 H (mm)", Ask4Dist=True)
@param(H1=LENGTH0, TooltipShort=u"螺母六角 H1", TooltipLong=u"两端卡套螺母六角对边宽度 H1（内螺纹型号填0.0）(mm)")
@param(F=LENGTH, TooltipShort=u"底盖六角 F", TooltipLong=u"底部可拆滤芯筒六角对边宽度 F (mm)")
def SHXI_FLT(s, T=6.0, L_BODY=32.0, L=68.5, H=43.5, H1=14.0, F=24.0, ID=u'SHXI_FLT', **kw):
    T = max(2.0, float(T))
    L_BODY = max(16.0, float(L_BODY))
    L = max(L_BODY + 4.0, float(L))
    H = max(20.0, float(H))
    H1 = float(H1)
    F = max(14.0, float(F))

    x_half = L / 2.0
    r_bore = max(0.8, min(T * 0.35, F * 0.20))

    # 上方水平主体（方体），中心轴沿 X，Z=0 在流道中心，底滤筒沿 -Z 向下伸出
    w_top = max(T + 6.0, min(F * 0.92, 24.0))
    z_top = w_top / 2.0
    z_bot = z_top - H

    o_body = CORNERBOX(s, L=L_BODY, W=w_top, H=w_top).translate((-L_BODY / 2.0, -w_top / 2.0, -w_top / 2.0))

    # 底部滤芯杯与拆卸大六角螺母（Z 从 z_bot 到 0）
    h_cup = max(8.0, -z_bot)
    h_bot_hex = max(6.0, min(14.0, h_cup * 0.42))
    r_cup = max(F * 0.42, 6.0)
    o_cup = _cyl_z(s, r_cup, h_cup, z_bot)
    o_body.uniteWith(o_cup)
    o_cup.erase()

    o_bhex = _hex_z(s, F, h_bot_hex).translate((0.0, 0.0, z_bot))
    o_body.uniteWith(o_bhex)
    o_bhex.erase()

    if H1 <= 0.0:
        # 内螺纹型 (FLT-02F / 03F)
        o_ports = _cyl_x(s, max(T * 0.56, w_top * 0.44), L - 0.5, -x_half + 0.25)
        o_body.uniteWith(o_ports)
        o_ports.erase()

        r_fthd = max(r_bore + 0.5, min(T * 0.44, w_top / 2.0 - 1.2))
        d_thd = min(12.0, (L - L_BODY) * 0.48 + 4.0)
        o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
        o_c1 = _cyl_x(s, r_fthd, d_thd + 0.5, -x_half - 0.5)
        o_core.uniteWith(o_c1)
        o_c1.erase()
        o_c2 = _cyl_x(s, r_fthd, d_thd + 0.5, x_half - d_thd)
        o_core.uniteWith(o_c2)
        o_c2.erase()
        o_body.subtractFrom(o_core)
        o_core.erase()
    else:
        # 卡套型 (FLT-*OD)
        H1 = max(T + 2.0, H1)
        r_neck = max(T / 2.0 + 0.9, H1 * 0.42)
        l_nut = max(4.5, min((L - L_BODY) * 0.42, H1 * 0.65))

        o_ports = _cyl_x(s, r_neck, L - 1.0, -x_half + 0.5)
        o_body.uniteWith(o_ports)
        o_ports.erase()

        o_nl = _hex_x(s, H1, l_nut, -x_half)
        o_body.uniteWith(o_nl)
        o_nl.erase()

        o_nr = _hex_x(s, H1, l_nut, x_half - l_nut)
        o_body.uniteWith(o_nr)
        o_nr.erase()

        o_core = _cyl_x(s, r_bore, L + 1.0, -x_half - 0.5)
        o_body.subtractFrom(o_core)
        o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
    s.setLinearDimension('H', (0.0, 0.0, z_top), (0.0, 0.0, z_bot))
