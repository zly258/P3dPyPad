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
          TooltipShort=u"柱锥式钢制粉料仓/锥底料斗 Silo",
          TooltipLong=u"《粉体工程设计手册》/ HG/T 20580 柱锥式钢制粉料仓，含锥顶盖、圆柱筒体、大锥角活化卸料锥斗、4 根钢支腿、顶部除尘口与底部下料法兰",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"柱锥式粉料仓主要几何参数")
@param(D=LENGTH, TooltipShort=u"料仓直径", TooltipLong=u"圆柱仓体外径 D (mm)")
@param(H_CYL=LENGTH, TooltipShort=u"直筒段高", TooltipLong=u"圆柱筒体高度 H_CYL (mm)", Ask4Dist=True)
@param(H_CONE=LENGTH, TooltipShort=u"下锥斗高", TooltipLong=u"下部锥形卸料斗高度 H_CONE (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"料仓总高", TooltipLong=u"地面(Z=0)至顶部进料/除尘口法兰面总高 H_TOT (mm)", Ask4Dist=True)
@param(D_OUT=LENGTH, TooltipShort=u"下料口外径", TooltipLong=u"锥底卸料法兰外径 D_OUT (mm)")
def EQ_SILO_CONICAL_BIN(
    s,
    D=2800.0,
    H_CYL=4200.0,
    H_CONE=2200.0,
    H_TOT=7800.0,
    D_OUT=323.9,
    ID=u"EQ_SILO_CONICAL_BIN",
    **kw
):
    u"""柱锥式粉料仓 Silo (地面 Z=0, 中心沿 Z 轴)。"""
    D = max(1000.0, float(D))
    H_CYL = max(1500.0, float(H_CYL))
    H_CONE = max(800.0, float(H_CONE))
    H_TOT = max(H_CYL + H_CONE + 1000.0, float(H_TOT))
    D_OUT = max(150.0, float(D_OUT))

    r_v = D / 2.0
    z_out = 650.0
    z_cyl_bot = z_out + H_CONE
    z_cyl_top = z_cyl_bot + H_CYL
    h_roof = H_TOT - z_cyl_top - 220.0

    # 1. 圆柱筒体 + 下锥斗 + 锥顶盖
    o_main = CYLINDER(s, R=r_v, H=H_CYL, O=0.0).translate((0.0, 0.0, z_cyl_bot))
    o_cone = CONE(s, R1=D_OUT / 2.0, R2=r_v, H=H_CONE, E=0.0).translate((0.0, 0.0, z_out))
    o_main.uniteWith(o_cone)
    o_cone.erase()
    o_roof = CONE(s, R1=r_v, R2=D_OUT / 2.0, H=max(250.0, h_roof), E=0.0).translate((0.0, 0.0, z_cyl_top - 5.0))
    o_main.uniteWith(o_roof)
    o_roof.erase()

    # 2. 4 根落地支撑柱
    r_leg = r_v * 0.92
    for px, py in ((r_leg, 0.0), (-r_leg, 0.0), (0.0, r_leg), (0.0, -r_leg)):
        o_leg = CYLINDER(s, R=90.0, H=z_cyl_bot + 100.0, O=0.0).translate((px, py, 0.0))
        o_main.uniteWith(o_leg)
        o_leg.erase()

    # 3. 顶部中心进料口 + 偏置除尘口 + 底部卸料口
    o_in = CYLINDER(s, R=D_OUT / 2.0, H=240.0, O=0.0).translate((0.0, 0.0, H_TOT - 240.0))
    o_main.uniteWith(o_in)
    o_in.erase()
    o_vent = CYLINDER(s, R=D_OUT * 0.4, H=240.0, O=0.0).translate((r_v * 0.45, 0.0, z_cyl_top + 180.0))
    o_main.uniteWith(o_vent)
    o_vent.erase()
    o_out = CYLINDER(s, R=D_OUT / 2.0, H=200.0, O=0.0).translate((0.0, 0.0, z_out - 180.0))
    o_main.uniteWith(o_out)
    o_out.erase()

    o_main.setColor(252)
    s.setPoint((0.0, 0.0, H_TOT), (0.0, 0.0, 1.0))
    s.setPoint((r_v * 0.45, 0.0, z_cyl_top + 420.0), (0.0, 0.0, 1.0))
    s.setPoint((0.0, 0.0, z_out - 180.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('H_CYL', (r_v, 0.0, z_cyl_bot), (r_v, 0.0, z_cyl_top))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
