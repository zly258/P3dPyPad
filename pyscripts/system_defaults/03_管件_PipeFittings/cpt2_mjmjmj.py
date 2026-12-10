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
from varmain.teesub.cpt2sub.cpt2 import *


@activate(Group="Support", TooltipShort="CPT2_MJMJMJ", TooltipLong="CPT2_MJMJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(L3=LENGTH, TooltipShort="L3")
@param(I3=LENGTH, TooltipShort="I3")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPT2_MJMJMJ(s, D=114.3, R=105.0, L1=35.0, I1=25.0, L2=0.0, I2=0.0, L3=0.0, I3=0.0, OF=-1.0, ID='CPT2_MJMJMJ', **kw):
    noLeft = 0
    noRight = 0
    noTop = 0
    OF = getThickness(D=D, OF=OF, Ever=1)
    if L1 == -2:
        L1 = 0.0
        noLeft = 1
    if L2 == -2:
        L2 = 0.0
        noRight = 1
    else:
        if L2 == 0.0:
            L2 = L1
    if L3 == -2:
        L3 = 0.0
        noTop = 1
    else:
        if L3 == 0.0:
            L3 = L1
    if noLeft == 1:
        I1 = 0.0
    if noRight == 0:
        if I2 == 0.0:
            I2 = I1
    else:
        I2 = 0.0
    if noTop == 0:
        if I3 == 0.0:
            I3 = I1
    else:
        I3 = 0.0
    sR1 = (R - L1) + I1
    sR2 = (R - L2) + I2
    sR3 = (R - L3) + I3
    o0 = CPT2(s, D=D, R=sR1, OF=OF)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 0.01) / 2.0)).rotateY(-90)).translate((-sR1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noRight == 0:
        oL1 = CON_MJ(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(180).translate((0 - sR1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noLeft == 0:
        oL2 = CON_MJ(s, D1=D, D2=0.0, L=L2, OF=OF).translate((sR2, 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    if noTop == 0:
        oL3 = CON_MJ(s, D1=D, D2=0.0, L=L3, OF=OF).rotateZ(90).translate((0, sR3, 0))
        oTMP.uniteWith(oL3)
        oL3.erase()
    s.setPoint((-R, 0, 0), (-1, 0, 0))
    s.setPoint((R, 0, 0), (1, 0, 0))
    s.setPoint((0, R, 0), (0, 1, 0))
