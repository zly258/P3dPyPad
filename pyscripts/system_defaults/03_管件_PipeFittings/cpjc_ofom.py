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
from varmain.crossoversub.cpjc import *


@activate(Group="Support", TooltipShort="CPJC_OFOM", TooltipLong="CPJC_OFOM", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L11=LENGTH, TooltipShort="L11")
@param(L12=LENGTH, TooltipShort="L12")
@param(I=LENGTH, TooltipShort="I")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJC_OFOM(s, D1=114.3, D2=0.0, L1=0.0, L2=0.0, L11=30.0, L12=0.0, I=15.0, OF=-1.0, ID='CPJC_OFOM', **kw):
    if D2 <= 0.0:
        D2 = D1
    noLeft = 0
    noRight = 0
    if L11 == -2:
        L11 = 0.0
        noLeft = 1
        I = 0.0
    if L12 == 0.0:
        if noLeft == 1:
            L12 = -2
        else:
            L12 = L11
    if L12 == -2:
        L12 = 0.0
        noRight = 1
    if (L11 - I) >= L12:
        xL = L11 - I
    else:
        xL = L12
    Lx = (sin(asRadiants(60.0)) * (D1 + D2)) + xL
    if L1 <= 0.0:
        L1 = Lx
    if L2 <= 0.0:
        L2 = L1
    OF = getThickness(D=D1, OF=OF, Ever=True)
    o0 = CPJC(s, D1=D1, D2=D2, L1=L1 - (L11 - I), L2=L2 - L12, OF=OF, I1=I, I2=L12)
    pD0 = o0.directionAt(0)
    pD1 = o0.directionAt(1)
    pT0 = o0.pointAt(0)
    pT1 = o0.pointAt(1)
    oTMP = (((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pT0)).translate((L11, 0.0, 0.0))
    oTMP.uniteWith(o0)
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D1, D2=0.0, L=L11, OF=OF).rotateY(180).translate(pT0).translate((I, 0.0, 0.0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_OM(s, D1=D1, D2=0.0, L=L12, OF=OF).translate(pT1).translate((-L12, 0.0, 0.0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint(pT0, pD0)
    s.setPoint(pT1, pD1)
