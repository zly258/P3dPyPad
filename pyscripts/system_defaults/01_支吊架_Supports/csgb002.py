# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
from aqa.math import *
from varmain.supportssub.csgcsub.csgc002 import *


@activate(Group="Support", TooltipShort="CSGB002", TooltipLong="CSGB002", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(W=LENGTH, TooltipShort="W")
@param(K=LENGTH, TooltipShort="K")
@param(SL=LENGTH, TooltipShort="SL")
@param(SW=LENGTH, TooltipShort="SW")
@param(ST=LENGTH, TooltipShort="ST")
@param(SD=LENGTH, TooltipShort="SD")
@param(SH=LENGTH, TooltipShort="SH")
@param(E=LENGTH, TooltipShort="E")
@param(HL=LENGTH, TooltipShort="HL")
@param(HW=LENGTH, TooltipShort="HW")
@param(HH=LENGTH, TooltipShort="HH")
@param(ID=STRING, TooltipShort="组件标识")
def CSGB002(s, D=116.0, L=30.0, W=4.0, K=0.0, SL=180.0, SW=200.0, ST=8.0, SD=0.0, SH=150.0, E=0.0, HL=0.0, HW=0.0, HH=0.0, ID='CSGB002', **kw):
    R1 = D / 2.0
    if SD <= 0.0:
        SD = (D / 3.0) * 2.0
    SD = SD - ST
    HS = SH - (sqrt(pow(R1, 2) - (pow((SD - ST) / 2.0, 2))))
    o1 = BOX(s, L=ST, W=SL, H=HS).translate((SH - (HS / 2.0), SD / 2.0, 0))
    o2 = BOX(s, L=ST, W=SL, H=HS).translate((SH - (HS / 2.0), 0 - (SD / 2.0), 0))
    o3 = BOX(s, L=SW, W=SL, H=ST).translate((SH - (ST / 2.0), 0, 0))
    o1.uniteWith(o2)
    o2.erase()
    o1.uniteWith(o3)
    o3.erase()
    if HL > 0.0 and HW > 0.0:
        if HH <= 0.0:
            HH = ST * 2.0
        HW1 = (HW - SD) / 2.0
        o4 = BOX(s, L=HW1, W=HL, H=HH).translate((SH - (HH / 2.0), (HW1 / 2.0) + (SD / 2.0), 0))
        o1.uniteWith(o4)
        o4.erase()
        o5 = BOX(s, L=HW1, W=HL, H=HH).translate((SH - (HH / 2.0), 0 - ((HW1 / 2.0) + (SD / 2.0)), 0))
        o1.uniteWith(o5)
        o5.erase()
    if L > 0.0 and W > 0.0:
        LS = (SL - L) - (E * 2.0)
        o6 = CSGC002(s, D=D, L=L, W=W, K=K).rotateY(-90).translate((0, 0, 0 - (LS / 2.0)))
        o1.uniteWith(o6)
        o6.erase()
        o7 = CSGC002(s, D=D, L=L, W=W, K=K).rotateY(-90).translate((0, 0, LS / 2.0))
        o1.uniteWith(o7)
        o7.erase()
    o1.rotateY(90)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (0, 0, 0), (0, 0, -SH))
