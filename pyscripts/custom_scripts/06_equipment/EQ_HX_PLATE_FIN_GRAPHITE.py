# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Equipment",
          TooltipShort=u"特种换热器 (铝板翅式/板壳式/石墨块孔式)",
          TooltipLong=u"NB/T 47006 / HG/T 3112 深冷铝制板翅式换热器、全焊接板壳式换热器及圆筒/矩形石墨块孔式耐腐蚀换热器",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"特种换热器主要几何参数")
@param(L_CORE=LENGTH, TooltipShort=u"芯体长度", TooltipLong=u"换热器芯体或总长 L_CORE (mm)", Ask4Dist=True)
@param(W_CORE=LENGTH, TooltipShort=u"芯体宽度", TooltipLong=u"换热器芯体宽度 W_CORE (mm)", Ask4Dist=True)
@param(H_CORE=LENGTH, TooltipShort=u"芯体高度", TooltipLong=u"换热器芯体高度 H_CORE (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"接管外径", TooltipLong=u"冷热介质进出口接管外径 D_NOZ (mm)")
def EQ_HX_PLATE_FIN_GRAPHITE(
    s,
    L_CORE=2400.0,
    W_CORE=1100.0,
    H_CORE=1200.0,
    D_NOZ=219.1,
    ID=u"EQ_HX_PLATE_FIN_GRAPHITE",
    **kw
):
    u"""特种换热器 (底面 Z=0, 中心在 XY 原点, 4 个介质进出口法兰)。"""
    L_CORE = max(800.0, float(L_CORE))
    W_CORE = max(450.0, float(W_CORE))
    H_CORE = max(500.0, float(H_CORE))
    D_NOZ = max(50.0, float(D_NOZ))

    h_leg = 200.0
    # 1. 四角支座 + 矩形板翅芯体
    o_main = CORNERBOX(s, L=L_CORE, W=W_CORE, H=H_CORE).translate((-L_CORE / 2.0, -W_CORE / 2.0, h_leg))
    for sx in (-0.42, 0.42):
        for sy in (-0.40, 0.40):
            o_l = CORNERBOX(s, L=140.0, W=140.0, H=h_leg + 20.0).translate((L_CORE * sx - 70.0, W_CORE * sy - 70.0, 0.0))
            o_main.uniteWith(o_l)
            o_l.erase()

    # 2. 两端半圆封头分配箱 + 4 个接管
    r_hdr = min(220.0, W_CORE * 0.25)
    for sx in (-1.0, 1.0):
        px = sx * (L_CORE / 2.0)
        o_hdr = CYLINDER(s, R=r_hdr, H=W_CORE * 0.8, O=0.0).rotateX(-90.0).translate((px, -W_CORE * 0.4, h_leg + H_CORE * 0.5))
        o_main.uniteWith(o_hdr)
        o_hdr.erase()

    x1 = -L_CORE / 2.0 - r_hdr - 160.0
    x2 = L_CORE / 2.0 + r_hdr + 160.0
    z_m = h_leg + H_CORE * 0.5
    for px in (x1, x2):
        o_n = CYLINDER(s, R=D_NOZ / 2.0, H=200.0, O=0.0).rotateY(90.0).translate((px if px < 0 else px - 200.0, 0.0, z_m))
        o_main.uniteWith(o_n)
        o_n.erase()

    z_top = h_leg + H_CORE + 220.0
    for px in (-L_CORE * 0.35, L_CORE * 0.35):
        o_tn = CYLINDER(s, R=D_NOZ / 2.0, H=230.0, O=0.0).translate((px, 0.0, h_leg + H_CORE - 10.0))
        o_main.uniteWith(o_tn)
        o_tn.erase()

    o_main.setColor(155)
    s.setPoint((x1, 0.0, z_m), (-1.0, 0.0, 0.0))
    s.setPoint((x2, 0.0, z_m), (1.0, 0.0, 0.0))
    s.setPoint((-L_CORE * 0.35, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setPoint((L_CORE * 0.35, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_CORE', (-L_CORE / 2.0, 0.0, h_leg), (L_CORE / 2.0, 0.0, h_leg))
    s.setLinearDimension('W_CORE', (0.0, -W_CORE / 2.0, h_leg), (0.0, W_CORE / 2.0, h_leg))
    s.setLinearDimension('H_CORE', (0.0, 0.0, h_leg), (0.0, 0.0, h_leg + H_CORE))
