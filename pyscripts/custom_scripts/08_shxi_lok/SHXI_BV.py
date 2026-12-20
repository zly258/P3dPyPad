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

@activate(Group="Valve", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK BV型精小型高压直通卡套球阀", TooltipLong=u"盛兴洛克 SHXI-LOK BV型精小型仪表高压直通卡套球阀(3000/6000PSI)，同形涵盖SUS316与黄铜材质。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK BV型直通卡套球阀主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"两端卡套连接导管外径 (mm)")
@param(A=LENGTH, TooltipShort=u"结构总长 A", TooltipLong=u"两端卡套螺母外端面结构总长 A (mm)", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"阀体长度 B", TooltipLong=u"主阀体方块长度 B (mm)")
@param(D1=LENGTH, TooltipShort=u"内孔通径 D1", TooltipLong=u"阀门内部通径 D1 (mm)")
@param(C=LENGTH, TooltipShort=u"手柄总长 C", TooltipLong=u"扳手式流量控制柄总长 C (mm)")
@param(D=LENGTH, TooltipShort=u"阀门总高 D", TooltipLong=u"从阀体中心轴线至手柄顶面高度 D (mm)", Ask4Dist=True)
@param(E=LENGTH, TooltipShort=u"最大面板厚 E", TooltipLong=u"面板安装允许最大厚度 E (mm)")
@param(F=LENGTH, TooltipShort=u"面板孔径 F", TooltipLong=u"面板安装开孔直径 F (mm)")
def SHXI_BV(s, T=3.18, A=63.0, B=31.0, D1=2.4, C=50.0, D=47.0, E=5.0, F=14.0, ID=u'SHXI_BV', **kw):
    T = max(2.0, float(T))
    A = max(30.0, float(A))
    B = max(12.0, min(float(B), A - 8.0))
    D1 = max(1.0, float(D1))
    C = max(20.0, float(C))
    D = max(20.0, float(D))
    E = max(1.0, float(E))
    F = max(8.0, float(F))

    x_half = A / 2.0
    r_bore = max(0.4, min(D1 / 2.0, T / 2.0 - 0.2))
    w_body = max(T + 8.0, min(B * 0.85, F * 1.45))
    g_nut = max(T + 4.0, min(w_body * 0.95, T * 1.4 + 4.5))
    l_nut = max(4.5, min((A - B) * 0.38, g_nut * 0.62))
    r_neck = max(T / 2.0 + 0.9, g_nut * 0.40)

    # 1. 方形主阀体 + 终端接头六角 + 卡套螺母
    o_body = CORNERBOX(s, L=B, W=w_body, H=w_body).translate((-B / 2.0, -w_body / 2.0, -w_body / 2.0))

    o_ports = _cyl_x(s, r_neck, A - 1.0, -x_half + 0.5)
    o_body.uniteWith(o_ports)
    o_ports.erase()

    o_nl = _hex_x(s, g_nut, l_nut, -x_half)
    o_body.uniteWith(o_nl)
    o_nl.erase()

    o_nr = _hex_x(s, g_nut, l_nut, x_half - l_nut)
    o_body.uniteWith(o_nr)
    o_nr.erase()

    # 2. 顶部面板固定螺母 + 阀杆 + 扳手手柄（顶面精确到达 Z = D）
    z_top_body = w_body / 2.0
    h_handle = max(6.0, min(12.0, (D - z_top_body) * 0.30))
    w_handle = max(8.0, min(14.0, F * 0.72))
    h_neck_tot = max(4.0, D - z_top_body - h_handle)

    o_panel_cyl = _cyl_z(s, F / 2.0, h_neck_tot + 1.0, z_top_body - 0.5)
    o_body.uniteWith(o_panel_cyl)
    o_panel_cyl.erase()

    h_pnut = max(3.0, min(6.0, h_neck_tot * 0.35))
    o_pnut = _hex_z(s, F * 1.25, h_pnut).translate((0.0, 0.0, z_top_body + min(E, h_neck_tot * 0.35)))
    o_body.uniteWith(o_pnut)
    o_pnut.erase()

    # 偏置流向指示扳手手柄（对称/略偏心，沿 +X 指示流向）
    x_h_start = -C * 0.30
    o_handle = CORNERBOX(s, L=C, W=w_handle, H=h_handle).translate((x_h_start, -w_handle / 2.0, D - h_handle))
    o_body.uniteWith(o_handle)
    o_handle.erase()

    # 3. 一次性挖穿内流道
    o_core = _cyl_x(s, r_bore, A + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('A', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
    s.setLinearDimension('D', (0.0, 0.0, 0.0), (0.0, 0.0, D))
