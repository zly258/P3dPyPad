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


@activate(Group="Support", TooltipShort="CPT2_MJPLMJ", TooltipLong="CPT2_MJPLMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L1=LENGTH, TooltipShort="L1")
@param(I=LENGTH, TooltipShort="I")
@param(L2=LENGTH, TooltipShort="L2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPT2_MJPLMJ(s, D=114.3, R=105.0, L1=35.0, I=25.0, L2=35.0, OF=-1.0, ID='CPT2_MJPLMJ', **kw):
    if L2 <= 0.0:
        L2 = L1
    sR = R - L2
    oR = sR + I
    sH = (R - sR) - (L1 - I)
    if OF == 0.0:
        OF = -1
    o0 = CPT2(s, D=D, R=sR, OF=OF)
    oL1 = CON_MJ(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(180).translate((0 - oR, 0, 0))
    oL4 = ((CYLINDER(s, R=D / 2.0, H=sH, O=CON_OF_DIV(D) / 2.0)).rotateY(-90)).translate((0 - sR, 0, 0))
    oL2 = CON_PL(s, D1=D, D2=0.0, L=L2, OF=OF).translate((sR, 0, 0))
    oL3 = CON_MJ(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(90).translate((0, oR, 0))
    oL5 = ((CYLINDER(s, R=D / 2.0, H=sH, O=CON_OF_DIV(D) / 2.0)).rotateX(-90)).translate((0, sR, 0))
    s.setPoint((-R, 0, 0), (-1, 0, 0))
    s.setPoint((R, 0, 0), (1, 0, 0))
    s.setPoint((0, R, 0), (0, 1, 0))
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 0.01) / 2.0)).rotateY(-90)).translate((-oR, 0, 0))
    oTMP.uniteWith(oL1)
    oL1.erase()
    oTMP.uniteWith(oL2)
    oL2.erase()
    oTMP.uniteWith(oL3)
    oL3.erase()
    oTMP.uniteWith(oL4)
    oL4.erase()
    oTMP.uniteWith(oL5)
    oL5.erase()
    oTMP.uniteWith(o0)
    o0.erase()
