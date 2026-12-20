# -*- coding: utf-8 -*-
import math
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

@activate(Group="Cross",
          TooltipShort=u"45°异径斜四通 True Wye (ASME B16.9 / GB/T 12459)",
          TooltipLong=u"ASME B16.9 / GB/T 12459 对焊 45° 异径斜四通 True Wye，含直通主管与上下对称斜向 45° 分支管",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"45°异径斜四通主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"主管公称外径 D_RUN (mm)")
@param(D_BR=LENGTH, TooltipShort=u"斜支管外径", TooltipLong=u"上下斜向 45° 支管外径 D_BR (mm)")
@param(L_LEFT=LENGTH, TooltipShort=u"中心至左端距", TooltipLong=u"交点至主管左端面距离 L_LEFT (mm)", Ask4Dist=True)
@param(L_RIGHT=LENGTH, TooltipShort=u"中心至右端距", TooltipLong=u"交点至主管右端面距离 L_RIGHT (mm)", Ask4Dist=True)
@param(L_BR=LENGTH, TooltipShort=u"斜支管长度", TooltipLong=u"交点至 45° 支管端面斜长 L_BR (mm)", Ask4Dist=True)
@param(WT=LENGTH, TooltipShort=u"壁厚", TooltipLong=u"公称壁厚 WT (mm)")
def CROSS_TRUE_WYE_45(
    s,
    D_RUN=168.3,
    D_BR=114.3,
    L_LEFT=120.0,
    L_RIGHT=240.0,
    L_BR=240.0,
    WT=7.11,
    ID=u"CROSS_TRUE_WYE_45",
    **kw
):
    u"""45° 异径斜四通 True Wye (交点在原点, 主管沿 X 轴, 两个支管分别在 +X/+Z 45° 与 +X/-Z 45°)。"""
    D_RUN = max(32.0, float(D_RUN))
    D_BR = max(25.0, min(D_RUN, float(D_BR)))
    L_LEFT = max(D_RUN * 0.5, float(L_LEFT))
    L_RIGHT = max(D_RUN * 0.9, float(L_RIGHT))
    L_BR = max(D_RUN * 0.9, float(L_BR))
    WT = max(2.5, min(D_BR * 0.25, float(WT)))

    r_run = D_RUN / 2.0
    r_br = D_BR / 2.0
    r_run_in = r_run - WT
    r_br_in = r_br - WT
    c45 = math.cos(math.radians(45.0))
    s45 = math.sin(math.radians(45.0))

    # 1. 先并外壳
    o_body = CYLINDER(s, R=r_run, H=L_LEFT + L_RIGHT, O=0.0).rotateY(90.0).translate((-L_LEFT, 0.0, 0.0))
    for ang in (45.0, 135.0):
        o_b = CYLINDER(s, R=r_br, H=L_BR, O=0.0).rotateY(ang)
        o_body.uniteWith(o_b)
        o_b.erase()

    # 2. 再并内芯
    o_core = CYLINDER(s, R=r_run_in, H=L_LEFT + L_RIGHT + 4.0, O=0.0).rotateY(90.0).translate((-L_LEFT - 2.0, 0.0, 0.0))
    for ang in (45.0, 135.0):
        o_cb = CYLINDER(s, R=r_br_in, H=L_BR + 2.0, O=0.0).rotateY(ang)
        o_core.uniteWith(o_cb)
        o_cb.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-L_LEFT, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_RIGHT, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((L_BR * c45, 0.0, L_BR * s45), (c45, 0.0, s45))
    s.setPoint((L_BR * c45, 0.0, -L_BR * s45), (c45, 0.0, -s45))
    s.setLinearDimension('L_LEFT', (0.0, 0.0, 0.0), (-L_LEFT, 0.0, 0.0))
    s.setLinearDimension('L_RIGHT', (0.0, 0.0, 0.0), (L_RIGHT, 0.0, 0.0))
    s.setLinearDimension('L_BR', (0.0, 0.0, 0.0), (L_BR * c45, 0.0, L_BR * s45))
