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
from varmain.teesub.cptsesub.cptse import *


@activate(Group="Support", TooltipShort="CPTSE_MJMJF_", TooltipLong="CPTSE_MJMJF_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L12=LENGTH, TooltipShort="L12")
@param(L22=LENGTH, TooltipShort="L22")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(L43=LENGTH, TooltipShort="L43")
@param(B43=LENGTH, TooltipShort="B43")
@param(D43=LENGTH, TooltipShort="D43")
@param(D53=LENGTH, TooltipShort="D53")
@param(W3=LENGTH, TooltipShort="W3")
@param(O43=INT, TooltipShort="O43")
@param(E=LENGTH, TooltipShort="E")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTSE_MJMJF_(s, D1=114.3, D2=0.0, D3=60.3, L1=105.0, L2=0.0, L3=95.0, L12=35.0, L22=35.0, I1=20.0, I2=20.0, L43=45.0, B43=18.0, D43=165.0, D53=75.0, W3=0.0, O43=0, E=0.0, A=90.0, OF=-1.0, ID='CPTSE_MJMJF_', **kw):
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
    if L22 == 0.0:
        L22 = L12
    if L12 == -2:
        L12 = 0.0
        noLeft = 1
    if L22 == -2:
        L22 = 0.0
        noRight = 1
    else:
        if L22 == 0.0:
            L22 = L12
    if L43 == -2:
        L43 = 0.0
        noTop = 1
    if O43 == 0:
        L3 = L3 + L43
    if areEqual(W3, 0.0):
        W3 = D43
    if D43 < W3:
        WA3 = 90.0
    else:
        WA3 = 0.0
    if noLeft == 1:
        I1 = 0.0
    if noRight == 0:
        if I2 == 0.0:
            I2 = I1
    else:
        I2 = 0.0
    tL1 = L1 - (L12 - I1)
    tL2 = L2 - (L22 - I2)
    if E <= 0.0:
        if ((D1 / 2.0) - (D3 / 2.0)) == 0.0:
            E = (D1 / 2.0) - (D3 / 2.0)
        else:
            xD4 = (D1 / 2.0) - (D2 / 2.0)
            obL = sqrt(pow(xD4, 2) + (pow(L1 + L2, 2.0)))
            xL1 = pow(xD4, 2.0) / obL
            xL2 = obL - xL1
            xR = (D2 / 2.0) + (L2 * (tan(atan((sqrt(xL2 * xL1)) / xL2))))
            E = xR - (D3 / 2.0)
    o0 = CPTSE(s, D1=D1, D2=D2, D3=D3, L1=tL1, L2=tL2, L3=L3 - L43, I1=L12 - I1, I2=L22 - I2, I3=L43, A=A, E=E, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pP1 = mTransform().rotateZ(pD1.theta()) * (mPoint(L1 - (L12 - I1), 0, 0))
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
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
        if (not OF == 0.0):
            DI = getInsideDiameter(D=D3, OF=OF, Ever=1)
        else:
            DI = D3
        oF3 = CPFWO(s, L=L43, B=B43, D1=D43, D2=D3, D3=D53, W=W3).rotateZ(180.0)
        oC3 = (CYLINDER(s, R=D3 / 2.0, H=L43, O=DI / 2.0)).rotateY(-90)
        oC3.uniteWith(oF3)
        oF3.erase()
        oF3 = oC3
        pP3 = mTransform().rotateZ(pD3.theta()) * mPoint(L3, 0, -E)
        oF3.rotateZ(asDegrees(pD3.theta())).translate(pP3)
        oTMP.uniteWith(oF3)
        oF3.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3, WA3)
