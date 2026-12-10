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
from varmain.teesub.cptesub.cpte import *


@activate(Group="Support", TooltipShort="CPTE_MJMJMJ", TooltipLong="CPTE_MJMJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(LP1=LENGTH, TooltipShort="LP1")
@param(L2=LENGTH, TooltipShort="L2")
@param(LP2=LENGTH, TooltipShort="LP2")
@param(L3=LENGTH, TooltipShort="L3")
@param(LP3=LENGTH, TooltipShort="LP3")
@param(L12=LENGTH, TooltipShort="L12")
@param(L22=LENGTH, TooltipShort="L22")
@param(L32=LENGTH, TooltipShort="L32")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTE_MJMJMJ(s, D1=114.3, D2=0.0, D3=0.0, L1=200.0, LP1=0.0, L2=0.0, LP2=0.0, L3=0.0, LP3=0.0, L12=35.0, L22=0.0, L32=0.0, I1=20.0, I2=0.0, I3=0.0, OF=-1.0, ID='CPTE_MJMJMJ', **kw):
    A = 90.0
    noLeft = 0
    noRight = 0
    noTop = 0
    OF = getThickness(D=D1, OF=OF, Ever=1)
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = L1
    if LP1 <= 0.0:
        LP1 = L1 - D1
    if LP2 <= 0.0:
        LP2 = LP1
    if LP3 <= 0.0:
        LP3 = LP1
    if L22 == 0.0:
        L22 = L12
    if L32 == 0.0:
        L32 = L12
    if L12 == -2:
        L12 = 0.0
        noLeft = 1
    if L22 == -2:
        L22 = 0.0
        noRight = 1
    else:
        if L22 == 0.0:
            L22 = L12
    if L32 == -2:
        L32 = 0.0
        noTop = 1
    else:
        if L32 == 0.0:
            L32 = L12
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
    tL1 = L1 - (L12 - I1)
    tL11 = LP1 - (L12 - I1)
    tL2 = L2 - (L22 - I2)
    tL21 = LP2 - (L22 - I2)
    tL3 = L3 - (L32 - I3)
    tL31 = LP3 - (L32 - I3)
    o0 = CPTE(s, D1=D1, D2=D2, D3=D3, L1=tL1, LP1=tL11, L2=tL2, LP2=tL21, L3=tL3, LP3=tL31, I1=L12 - I1, I2=L22 - I2, I3=L32 - I3, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pP1 = mTransform().rotateZ(pD1.theta()) * (mPoint(L1 - (L12 - I1), 0, 0))
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.01, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        oL1 = CON_MJ(s, D1=D1, D2=0.0, L=L12, OF=OF)
        oL1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=L22, OF=OF)
        pP2 = mTransform().rotateZ(pD2.theta()) * (mPoint(L2 - (L22 - I2), 0, 0))
        oL2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if noTop == 0:
        oL3 = CON_MJ(s, D1=D3, D2=0.0, L=L32, OF=OF)
        pP3 = mTransform().rotateZ(pD3.theta()) * (mPoint(L3 - (L32 - I3), 0, 0))
        oL3.rotateZ(asDegrees(pD3.theta())).translate(pP3)
        oTMP.uniteWith(oL3)
        oL3.erase()
    oCut = CPTE_tmp(s, D1=D1, D2=D2, D3=D3, I1=I1, I2=I2, I3=I3, pA1=pA1, pA2=pA2, pA3=pA3, pD1=pD1, pD2=pD2, pD3=pD3)
    oTMP.subtractFrom(oCut)
    oCut.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
