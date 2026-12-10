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
from varmain.flangesub.cpfwo import *
from varmain.teesub.cptesub.cpte import *


@activate(Group="Support", TooltipShort="CPTE_F_F_F_", TooltipLong="CPTE_F_F_F_", LengthUnit="mm", Ports=1)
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
@param(L41=LENGTH, TooltipShort="L41")
@param(B41=LENGTH, TooltipShort="B41")
@param(D41=LENGTH, TooltipShort="D41")
@param(D51=LENGTH, TooltipShort="D51")
@param(W1=LENGTH, TooltipShort="W1")
@param(O41=INT, TooltipShort="O41")
@param(L42=LENGTH, TooltipShort="L42")
@param(B42=LENGTH, TooltipShort="B42")
@param(D42=LENGTH, TooltipShort="D42")
@param(D52=LENGTH, TooltipShort="D52")
@param(W2=LENGTH, TooltipShort="W2")
@param(O42=INT, TooltipShort="O42")
@param(L43=LENGTH, TooltipShort="L43")
@param(B43=LENGTH, TooltipShort="B43")
@param(D43=LENGTH, TooltipShort="D43")
@param(D53=LENGTH, TooltipShort="D53")
@param(W3=LENGTH, TooltipShort="W3")
@param(O43=INT, TooltipShort="O43")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTE_F_F_F_(s, D1=114.3, D2=0.0, D3=0.0, L1=200.0, LP1=0.0, L2=0.0, LP2=0.0, L3=0.0, LP3=0.0, L41=44.0, B41=22.0, D41=220.0, D51=170.0, W1=0.0, O41=1, L42=0.0, B42=0.0, D42=0.0, D52=0.0, W2=0.0, O42=1, L43=0.0, B43=0.0, D43=0.0, D53=0.0, W3=0.0, O43=1, OF=-1.0, ID='CPTE_F_F_F_', **kw):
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
    if B42 == 0.0:
        B42 = B41
    if B43 == 0.0:
        B43 = B41
    if D42 == 0.0:
        D42 = D41
    if D43 == 0.0:
        D43 = D41
    if D52 == 0.0:
        D52 = D51
    if D53 == 0.0:
        D53 = D51
    if L41 == -2:
        L41 = 0.0
        noLeft = 1
    if L42 == -2:
        L42 = 0.0
        noRight = 1
    else:
        if L42 == 0.0:
            L42 = L41
    if L43 == -2:
        L43 = 0.0
        noTop = 1
    else:
        if L43 == 0.0:
            L43 = L41
    if O41 == 0:
        L1 = L1 + L41
        LP1 = LP1 + L41
    if O42 == 0:
        L2 = L2 + L42
        LP2 = LP2 + L42
    if O43 == 0:
        L3 = L3 + L43
        LP3 = LP3 + L43
    if areEqual(W1, 0.0):
        W1 = D41
    if D41 < W1:
        WA1 = 90.0
    else:
        WA1 = 0.0
    if areEqual(W2, 0.0):
        W2 = D42
    if D42 < W2:
        WA2 = 90.0
    else:
        WA2 = 0.0
    if areEqual(W3, 0.0):
        W3 = D43
    if D43 < W3:
        WA3 = 90.0
    else:
        WA3 = 0.0
    o0 = CPTE(s, D1=D1, D2=D2, D3=D3, L1=L1 - L41, LP1=LP1 - L41, L2=L2 - L42, LP2=LP2 - L42, L3=L3 - L43, LP3=LP3 - L43, I1=L41, I2=L42, I3=L43, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(L1, 0, 0)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.01, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        if (not OF == 0.0):
            DI = getInsideDiameter(D=D1, OF=OF, Ever=1)
        else:
            DI = D1
        oF1 = CPFWO(s, L=L41, B=B41, D1=D41, D2=D1, D3=D51, W=W1).rotateZ(180.0)
        oC1 = (CYLINDER(s, R=D1 / 2.0, H=L41, O=DI / 2.0)).rotateY(-90)
        oC1.uniteWith(oF1)
        oF1.erase()
        oF1 = oC1
        oF1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
        oTMP.uniteWith(oF1)
        oF1.erase()
    if noRight == 0:
        if (not OF == 0.0):
            DI = getInsideDiameter(D=D2, OF=OF, Ever=1)
        else:
            DI = D2
        oF2 = CPFWO(s, L=L42, B=B42, D1=D42, D2=D2, D3=D52, W=W2).rotateZ(180.0)
        oC2 = (CYLINDER(s, R=D2 / 2.0, H=L42, O=DI / 2.0)).rotateY(-90)
        oC2.uniteWith(oF2)
        oF2.erase()
        oF2 = oC2
        pP2 = mTransform().rotateZ(pD2.theta()) * mPoint(L2, 0, 0)
        oF2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
        oTMP.uniteWith(oF2)
        oF2.erase()
    if noTop == 0:
        if (not OF == 0.0):
            DI = getInsideDiameter(D=D3, OF=OF, Ever=1)
        else:
            DI = D3
        oF3 = CPFWO(s, L=L43, B=B43, D1=D43, D2=D3, D3=D53, W=W3).rotateZ(180.0)
        oC3 = (CYLINDER(s, R=D3 / 2.0, H=L43, O=DI / 2.0)).rotateY(-90)
        oC3.uniteWith(oF3)
        oF3.erase()
        oF3 = oC3
        pP3 = mTransform().rotateZ(asRadiants(A)) * mPoint(0, L3, 0)
        pP3 = mTransform().rotateZ(pD3.theta()) * mPoint(L3, 0, 0)
        oF3.rotateZ(asDegrees(pD3.theta())).translate(pP3)
        oTMP.uniteWith(oF3)
        oF3.erase()
    oCut = CPTE_tmp(s, D1=D1, D2=D2, D3=D3, I1=0.0, I2=0.0, I3=0.0, pA1=pA1, pA2=pA2, pA3=pA3, pD1=pD1, pD2=pD2, pD3=pD3)
    oTMP.subtractFrom(oCut)
    oCut.erase()
    s.setPoint(pA1, pD1, WA1)
    s.setPoint(pA2, pD2, WA2)
    s.setPoint(pA3, pD3, WA3)
