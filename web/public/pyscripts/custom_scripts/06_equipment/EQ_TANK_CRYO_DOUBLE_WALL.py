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
          TooltipShort=u"低温双壁平底全容储罐 (API 620 / GB/T 26978)",
          TooltipLong=u"API 620 / GB/T 26978 LNG/液氨/液氧低温双壁平底全容储罐，含钢筋混凝土/钢制双壁外罐、穹顶结构、罐顶泵井与BOG/进出液工艺接管",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"低温双壁平底储罐主要几何参数")
@param(D_OUT=LENGTH, TooltipShort=u"外罐直径", TooltipLong=u"全容储罐外罐外径 D_OUT (mm)")
@param(H_WALL=LENGTH, TooltipShort=u"直壁高度", TooltipLong=u"储罐基础顶面至穹顶切线高度 H_WALL (mm)", Ask4Dist=True)
@param(H_DOME=LENGTH, TooltipShort=u"穹顶高度", TooltipLong=u"穹顶中心矢高 H_DOME (mm)")
@param(D_NOZ=LENGTH, TooltipShort=u"工艺口外径", TooltipLong=u"顶部进液/BOG/出液接管外径 D_NOZ (mm)")
def EQ_TANK_CRYO_DOUBLE_WALL(
    s,
    D_OUT=18000.0,
    H_WALL=14000.0,
    H_DOME=3200.0,
    D_NOZ=323.9,
    ID=u"EQ_TANK_CRYO_DOUBLE_WALL",
    **kw
):
    u"""低温双壁平底全容储罐 (底面 Z=0, 中心沿 Z 轴)。"""
    D_OUT = max(4000.0, float(D_OUT))
    H_WALL = max(3000.0, float(H_WALL))
    H_DOME = max(800.0, float(H_DOME))
    D_NOZ = max(100.0, float(D_NOZ))

    r_v = D_OUT / 2.0
    o_main = CYLINDER(s, R=r_v, H=H_WALL, O=0.0)
    # ELLIPSOIDHEAD 只认 (s, R, H)；原来传的 A=H_DOME/r_v 会被忽略，
    # 封头高度退回默认的 R*0.5 = 4500（而不是 H_DOME=3200），
    # 顶高 18 480 反而把 17 650 高的三个接管全吞进壳体里。用 H= 才能控高。
    o_dome = ELLIPSOIDHEAD(s, R=r_v, H=H_DOME).translate((0.0, 0.0, H_WALL - 20.0))
    o_main.uniteWith(o_dome)
    o_dome.erase()

    # 罐顶操作平台柱 + 3 个顶置接口（进液、BOG 气相、潜液泵出液）
    z_top = H_WALL + H_DOME + 450.0
    pts = [(-r_v * 0.25, 0.0), (0.0, 0.0), (r_v * 0.25, 0.0)]
    for px, py in pts:
        o_n = CYLINDER(s, R=D_NOZ / 2.0, H=z_top - H_WALL, O=0.0).translate((px, py, H_WALL))
        o_main.uniteWith(o_n)
        o_n.erase()

    for px, py in pts:
        s.setPoint((px, py, z_top), (0.0, 0.0, 1.0))

    s.setLinearDimension('H_WALL', (r_v, 0.0, 0.0), (r_v, 0.0, H_WALL))
