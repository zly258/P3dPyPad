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

@activate(Group="Blind",
          TooltipShort=u"大直径管道盲板法兰 (ASME B16.47 A/B)",
          TooltipLong=u"ASME B16.47 Series A / Series B 大直径钢制管法兰盖（盲法兰），覆盖 DN650~DN1500 大口径管端封堵",
          LengthUnit="mm",
          Ports="1",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"ASME B16.47 大口径盲法兰主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称直径", TooltipLong=u"配接大口径管道公称外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"盲板法兰外径 O (mm)")
@param(C_FL=LENGTH, TooltipShort=u"盲板厚度", TooltipLong=u"盲板主体厚度 C (mm)", Ask4Dist=True)
@param(D_RF=LENGTH, TooltipShort=u"突面外径", TooltipLong=u"密封突面外径 R (mm)")
@param(H_RF=LENGTH, TooltipShort=u"突面高度", TooltipLong=u"突面高度 H_RF (mm)")
def BLIND_B1647_AB(
    s,
    D=762.0,
    D_FL=985.0,
    C_FL=74.7,
    D_RF=857.2,
    H_RF=1.6,
    ID=u"BLIND_B1647_AB",
    **kw
):
    u"""ASME B16.47 A/B 大口径盲法兰 (密封面在 X=0 朝 -X)。"""
    D = max(300.0, float(D))
    D_FL = max(D + 80.0, float(D_FL))
    C_FL = max(25.0, float(C_FL))
    D_RF = max(D + 20.0, min(D_FL - 10.0, float(D_RF)))
    H_RF = max(0.0, float(H_RF))

    r_fl = D_FL / 2.0
    r_rf = D_RF / 2.0

    if H_RF > 0.2:
        o_main = CYLINDER(s, R=r_rf, H=H_RF + 1.0, O=0.0).rotateY(90.0)
        o_disc = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((H_RF, 0.0, 0.0))
        o_main.uniteWith(o_disc)
        o_disc.erase()
    else:
        o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0)

    o_main.setColor(155)


    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('C_FL', (0.0, 0.0, 0.0), (C_FL + H_RF, 0.0, 0.0))
