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

@activate(Group="Coupling", FirstPortEndtypes="PL", Ports="2", TooltipShort=u"SHXI-LOK BU型卡套式穿板直通接头", TooltipLong=u"盛兴洛克 SHXI-LOK BU型卡套式穿板直通接头(Bulkhead Union)，带双六角穿板锁紧螺母，SUS316L。", LengthUnit="mm")
@group("MainDimensions", TooltipLong=u"SHXI-LOK BU型穿板直通接头主要尺寸")
@param(T=LENGTH, TooltipShort=u"导管外径 T", TooltipLong=u"连接导管外径 Tube O.D. (mm)")
@param(A=LENGTH, TooltipShort=u"接头总长 A", TooltipLong=u"穿板接头两端总长 A (mm)", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"穿板侧长 B", TooltipLong=u"穿板螺纹侧至端面长度 B (mm)")
@param(D=LENGTH, TooltipShort=u"管插入深度 D", TooltipLong=u"导管插入深度 D (mm)")
@param(E=LENGTH, TooltipShort=u"最小通径 E", TooltipLong=u"内部流道最小内径 E (mm)")
@param(F=LENGTH, TooltipShort=u"穿板螺母六角 F", TooltipLong=u"本体与穿板锁紧螺母六角对边宽度 F (mm)")
@param(G=LENGTH, TooltipShort=u"卡套螺母六角 G", TooltipLong=u"两端卡套螺母六角对边宽度 G (mm)")
@param(H=LENGTH, TooltipShort=u"本体长度 H", TooltipLong=u"接头本体总长度 H (mm)")
@param(PANEL_HOLE=LENGTH, TooltipShort=u"穿板开孔径", TooltipLong=u"建议安装面板开孔直径 PANEL HOLE SIZE (mm)")
@param(MAX_PANEL=LENGTH, TooltipShort=u"最大板厚", TooltipLong=u"允许安装的最大面板厚度 MAX PANEL THICK (mm)")
def SHXI_BU(s, T=3.0, A=52.1, B=24.6, D=13.5, E=2.4, F=12.0, G=12.0, H=38.1, PANEL_HOLE=8.3, MAX_PANEL=11.2, ID=u'SHXI_BU', **kw):
    T = max(1.0, float(T))
    A = max(20.0, float(A))
    B = max(6.0, min(float(B), A - 6.0))
    D = max(2.0, float(D))
    E = max(0.8, float(E))
    F = max(T + 2.0, float(F))
    G = max(T + 2.0, float(G))
    H = max(10.0, min(float(H), A - 2.0))
    PANEL_HOLE = max(T + 1.0, float(PANEL_HOLE))
    MAX_PANEL = max(2.0, float(MAX_PANEL))

    x_half = A / 2.0
    r_bore = max(0.3, min(E / 2.0, T / 2.0 - 0.15))
    r_bh = max(T / 2.0 + 0.9, min(PANEL_HOLE / 2.0 - 0.2, F * 0.44))
    l_nut = max(3.5, min(A * 0.18, (A - H) * 0.9 + 3.0))
    l_bh_hex = max(3.0, min(6.5, F * 0.28))

    # 主螺纹杆 + 穿板固定六角 + 穿板锁紧六角 + 两端卡套螺母
    o_body = _cyl_x(s, r_bh, A - 1.0, -x_half + 0.5)

    x_hex_fixed = -x_half + B - l_bh_hex
    x_hex_fixed = max(-x_half + l_nut + 0.5, min(x_hex_fixed, x_half - l_nut - l_bh_hex - 0.5))
    o_h1 = _hex_x(s, F, l_bh_hex, x_hex_fixed)
    o_body.uniteWith(o_h1)
    o_h1.erase()

    gap_panel = min(MAX_PANEL * 0.45, max(2.0, (x_half - l_nut - (x_hex_fixed + l_bh_hex)) - l_bh_hex - 1.0))
    if gap_panel > 0.5:
        o_h2 = _hex_x(s, F, l_bh_hex, x_hex_fixed + l_bh_hex + gap_panel)
        o_body.uniteWith(o_h2)
        o_h2.erase()

    o_nl = _hex_x(s, G, l_nut, -x_half)
    o_body.uniteWith(o_nl)
    o_nl.erase()

    o_nr = _hex_x(s, G, l_nut, x_half - l_nut)
    o_body.uniteWith(o_nr)
    o_nr.erase()

    o_core = _cyl_x(s, r_bore, A + 1.0, -x_half - 0.5)
    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-x_half, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_half, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('A', (-x_half, 0.0, 0.0), (x_half, 0.0, 0.0))
