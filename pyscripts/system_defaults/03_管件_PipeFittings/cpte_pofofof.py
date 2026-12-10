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


@activate(Group="Support", TooltipShort="CPTE_POFOFOF", TooltipLong="CPTE_POFOFOF", LengthUnit="mm", Ports=1)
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
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTE_POFOFOF(s, D1=114.3, D2=114.3, D3=114.3, L1=200.0, LP1=0.0, L2=0.0, LP2=0.0, L3=0.0, LP3=0.0, I1=20.0, I2=20.0, I3=20.0, OF=-1.0, ID='CPTE_POFOFOF', **kw):
    A = 90.0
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
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    D1p = D1 + (getThickness(D1, OF=OF, Ever=1) * 2.0)
    D2p = D2 + (getThickness(D2, OF=OF, Ever=1) * 2.0)
    D3p = D3 + (getThickness(D3, OF=OF, Ever=1) * 2.0)
    o0 = CPTE(s, D1=D1p, D2=D2p, D3=D3p, L1=L1 + I1, LP1=LP1 + I1, L2=L2 + I2, LP2=LP2 + I2, L3=L3 + I3, LP3=LP3 + I3, I1=-I1, I2=-I2, I3=-I3, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pD1 = o0.directionAt(0)
    pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(L1, 0, 0)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.01, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    oCut = CPTE_tmp(s, D1=D1, D2=D2, D3=D3, I1=I1, I2=I2, I3=I3, pA1=pA1, pA2=pA2, pA3=pA3, pD1=pD1, pD2=pD2, pD3=pD3)
    oTMP.subtractFrom(oCut)
    oCut.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
