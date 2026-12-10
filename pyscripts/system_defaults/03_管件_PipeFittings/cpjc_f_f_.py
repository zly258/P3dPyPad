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
from varmain.crossoversub.cpjc import *


@activate(Group="Support", TooltipShort="CPJC_F_F_", TooltipLong="CPJC_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L11=LENGTH, TooltipShort="L11")
@param(B1=LENGTH, TooltipShort="B1")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(W1=LENGTH, TooltipShort="W1")
@param(L12=LENGTH, TooltipShort="L12")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(D23=LENGTH, TooltipShort="D23")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJC_F_F_(s, D1=114.3, D2=0.0, L1=0.0, L2=0.0, L11=44.0, B1=22.0, D12=220.0, D13=170.0, W1=0.0, L12=0.0, B2=0.0, D22=0.0, D23=0.0, W2=0.0, OF=-1.0, ID='CPJC_F_F_', **kw):
    if D2 <= 0.0:
        D2 = D1
    noLeft = 0
    noRight = 0
    if L11 == -2:
        L11 = 0.0
        noLeft = 1
    if L12 == 0.0:
        if noLeft == 1:
            L12 = -2
        else:
            L12 = L11
    if L12 == -2:
        L12 = 0.0
        noRight = 1
    if areEqual(W1, 0.0):
        W1 = D12
    if D12 < W1:
        WA1 = 90.0
    else:
        WA1 = 0.0
    if D22 <= 0:
        D22 = D12
    if D23 <= 0:
        D23 = D13
    if B2 <= 0:
        B2 = B1
    if areEqual(W2, 0.0):
        W2 = D22
    if D22 < W2:
        WA2 = 90.0
    else:
        WA2 = 0.0
    if L11 >= L12:
        xL = L11
    else:
        xL = L12
    Lx = (sin(asRadiants(60.0)) * (D1 + D2)) + xL
    if L1 <= 0.0:
        L1 = Lx
    if L2 <= 0.0:
        L2 = L1
    OF = getThickness(D=D1, OF=OF, Ever=True)
    DI = getInsideDiameter(D=D1, OF=OF, Ever=True)
    o0 = CPJC(s, D1=D1, D2=D2, L1=L1 - L11, L2=L2 - L12, OF=OF, I1=L11, I2=L12)
    pD0 = o0.directionAt(0)
    pD1 = o0.directionAt(1)
    pT0 = o0.pointAt(0)
    pT1 = o0.pointAt(1)
    oTMP = (((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90.0)).translate(pT0)).translate((L11, 0.0, 0.0))
    oTMP.uniteWith(o0)
    if noLeft == 0:
        oL1 = ((CYLINDER(s, R=D1 / 2.0, H=L11, O=DI / 2.0)).rotateY(90.0)).translate(pT0)
        oL3 = CPFWO(s, L=L11, B=B1, D1=D12, D2=D1, D3=D13, W=W1).translate(pT0)
        oL1.uniteWith(oL3)
        oL3.erase()
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = ((CYLINDER(s, R=D1 / 2.0, H=L12, O=DI / 2.0)).rotateY(-90.0)).translate(pT1)
        oL4 = CPFWO(s, L=L12, B=B2, D1=D22, D2=D1, D3=D23, W=W2).rotateZ(180.0).translate(pT1)
        oL2.uniteWith(oL4)
        oL4.erase()
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint(pT0, pD0, WA1)
    s.setPoint(pT1, pD1, WA2)
