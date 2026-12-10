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


@activate(Group="Support", TooltipShort="CPT2_OFOFOM", TooltipLong="CPT2_OFOFOM", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(L3=LENGTH, TooltipShort="L3")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPT2_OFOFOM(s, D=114.3, R=105.0, L1=35.0, I1=25.0, L2=0.0, I2=0.0, L3=0.0, OF=-1.0, ID='CPT2_OFOFOM', **kw):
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
    sR1 = (R - L1) + I1
    sR2 = (R - L2) + I2
    sR3 = R - L3
    if sR3 < sR1:
        tR = sR3
    else:
        tR = sR1
    o0 = CPT2(s, D=D, R=tR, OF=OF)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 0.01) / 2.0)).rotateY(-90)).translate((-sR1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noRight == 0:
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(180).translate((0 - sR1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
        sH = sR1 - tR
        if sH > 0.0:
            O = (D / 2.0) - OF
            oL4 = ((CYLINDER(s, R=D / 2.0, H=sH, O=O)).rotateY(-90)).translate((0 - tR, 0, 0))
            oTMP.uniteWith(oL4)
            oL4.erase()
    if noLeft == 0:
        oL2 = CON_OF(s, D1=D, D2=0.0, L=L2, OF=OF).translate((sR2, 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
        sH = sR2 - tR
        if sH > 0.0:
            O = (D / 2.0) - OF
            oL5 = ((CYLINDER(s, R=D / 2.0, H=sH, O=O)).rotateY(90)).translate((tR, 0, 0))
            oTMP.uniteWith(oL5)
            oL5.erase()
    if noTop == 0:
        oL3 = CON_OM(s, D1=D, D2=0.0, L=L3, OF=OF).rotateZ(90).translate((0, tR, 0))
        oTMP.uniteWith(oL3)
        oL3.erase()
        sH = sR3 - tR
        if sH > 0.0:
            O = (D / 2.0) - OF
            oL6 = (((CYLINDER(s, R=D / 2.0, H=sH, O=O)).rotateY(90)).rotateZ(90)).translate((0, sR3, 0))
            oTMP.uniteWith(oL6)
            oL6.erase()
    if L2 <= 0.0:
        L2 = L1
    sR = R - L2
    oR = sR + I1
    sH = (R - sR) - (L1 - I1)
    if OF == 0.0:
        OF = -1
    o0 = CPT2(s, D=D, R=sR, OF=OF)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 0.01) / 2.0)).rotateY(-90)).translate((-sR, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(180).translate((0 - oR, 0, 0))
        oL4 = ((CYLINDER(s, R=D / 2.0, H=sH, O=CON_OF_DIV(D) / 2.0)).rotateY(-90)).translate((0 - sR, 0, 0))
        oL4.uniteWith(oL1)
        oL1.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF).translate((oR, 0, 0))
        oL5 = ((CYLINDER(s, R=D / 2.0, H=sH, O=CON_OF_DIV(D) / 2.0)).rotateY(90)).translate((sR, 0, 0))
        oL5.uniteWith(oL2)
        oL2.erase()
        oTMP.uniteWith(oL5)
        oL5.erase()
    if noTop == 0:
        oL3 = CON_OM(s, D1=D, D2=0.0, L=L2, OF=OF).rotateZ(90).translate((0, sR, 0))
        oTMP.uniteWith(oL3)
        oL3.erase()
    s.setPoint((-R, 0, 0), (-1, 0, 0))
    s.setPoint((R, 0, 0), (1, 0, 0))
    s.setPoint((0, R, 0), (0, 1, 0))
