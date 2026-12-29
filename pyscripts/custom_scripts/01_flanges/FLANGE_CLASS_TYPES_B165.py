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

@activate(Group="Flange",
          TooltipShort=u"Class体系全端型法兰 SO/SW/TH/LJ/BL (ASME B16.5 / HG/T 20615)",
          TooltipLong=u"ASME B16.5 / HG/T 20615 Class 150~2500 美标/化工体系带颈平焊(SO)、承插焊(SW)、螺纹(TH)、松套(LJ)及盲板(BL)法兰族",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"Class体系法兰主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"配接管道公称外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"法兰盘外径 O (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"法兰盘厚度（不含突面）C (mm)")
@param(Y_LEN=LENGTH, TooltipShort=u"法兰总长", TooltipLong=u"密封面至背面颈端总长度 Y (mm)", Ask4Dist=True)
@param(D_HUB=LENGTH, TooltipShort=u"颈部外径", TooltipLong=u"带颈台外径 X (mm)")
@param(D_RF=LENGTH, TooltipShort=u"突面外径", TooltipLong=u"密封突面外径 R (mm)")
@param(H_RF=LENGTH, TooltipShort=u"突面高度", TooltipLong=u"密封突面高度（1.6mm/6.4mm，小于等于0为FF）H_RF (mm)")
def FLANGE_CLASS_TYPES_B165(
    s,
    D=114.3,
    D_FL=230.0,
    C_FL=24.0,
    Y_LEN=33.0,
    D_HUB=135.0,
    D_RF=157.2,
    H_RF=1.6,
    ID=u"FLANGE_CLASS_TYPES_B165",
    **kw
):
    u"""ASME B16.5 / HG/T 20615 Class 体系法兰 (Port 1 在 X=0 密封面朝 -X, Port 2 在 X=Y_LEN 朝 +X)。"""
    D = max(16.0, float(D))
    D_FL = max(D + 30.0, float(D_FL))
    C_FL = max(10.0, float(C_FL))
    Y_LEN = max(C_FL + 2.0, float(Y_LEN))
    D_HUB = max(D + 6.0, min(D_FL - 10.0, float(D_HUB)))
    D_RF = max(D + 4.0, min(D_FL - 4.0, float(D_RF)))
    H_RF = max(0.0, float(H_RF))

    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_hub = D_HUB / 2.0
    r_rf = D_RF / 2.0

    # 1. 突面 + 法兰盘 + 颈部台肩
    x_disc = H_RF
    if H_RF > 0.2:
        o_main = CYLINDER(s, R=r_rf, H=H_RF + 1.0, O=0.0).rotateY(90.0)
        o_disc = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((x_disc, 0.0, 0.0))
        o_main.uniteWith(o_disc)
        o_disc.erase()
    else:
        o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0)

    hub_l = Y_LEN - (x_disc + C_FL)
    if hub_l > 1.0:
        o_hub = CONE(s, R1=r_hub * 1.05, R2=r_hub, H=hub_l + 2.0, E=0.0).rotateY(90.0).translate((x_disc + C_FL - 2.0, 0.0, 0.0))
        o_main.uniteWith(o_hub)
        o_hub.erase()

    # 2. 贯通内孔
    r_bore = max(4.0, r_p - 4.5)
    o_bore = CYLINDER(s, R=r_bore, H=Y_LEN + 4.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_main.subtractFrom(o_bore)
    o_bore.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((Y_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('Y_LEN', (0.0, 0.0, 0.0), (Y_LEN, 0.0, 0.0))
