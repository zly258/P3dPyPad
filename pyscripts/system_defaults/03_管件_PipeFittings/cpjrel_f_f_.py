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
from varmain.reducersub.cpjrelsub.cpjrel import *


@activate(Group="Support", TooltipShort="CPJREL_F_F_", TooltipLong="CPJREL_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(E=LENGTH, TooltipShort="E")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(L1=LENGTH, TooltipShort="L1")
@param(B1=LENGTH, TooltipShort="B1")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(W1=LENGTH, TooltipShort="W1")
@param(L2=LENGTH, TooltipShort="L2")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(D23=LENGTH, TooltipShort="D23")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJREL_F_F_(s, D1=114.3, D2=60.3, L=210.0, E=0.0, LL=0.0, LR=0.0, L1=44.0, B1=22.0, D12=220.0, D13=170.0, W1=0.0, L2=33.0, B2=16.0, D22=200.0, D23=150.0, W2=0.0, OF=-1.0, ID='CPJREL_F_F_', **kw):
    if E == 0.0:
        E = (D1 / 2.0) - (D2 / 2.0)
    noLeft = 0
    noRight = 0
    if L1 == -2:
        L1 = 0.0
        noLeft = 1
    if L2 == 0.0:
        if noLeft == 1:
            L2 = -2
        else:
            L2 = L1
    if areEqual(W1, 0.0):
        W1 = D12
    if D12 < W1:
        WA1 = 90.0
    else:
        WA1 = 0.0
    if L2 == -2:
        L2 = 0.0
        noRight = 1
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
    LS = (L - L1) - L2
    if LL == 0.0 and LR == 0.0:
        LL = LS / 3.0
        LR = LL
    else:
        if LL == 0.0:
            LL = (LS - LR) / 2.0
        else:
            if LR == 0.0:
                LR = (LS - LL) / 2.0
    o0 = (CPJREL(s, D1=D1, D2=D2, L=LS, LL=LL - L1, LR=LR - L2, E=E, OF=OF)).translate((L1, 0, 0))
    if noLeft == 0 or (noRight == 0):
        oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.001) / 2.0)).rotateY(90)).translate((L1, 0, 0))
        oTMP.uniteWith(o0)
        o0.erase()
    if noLeft == 0:
        DI1 = getInsideDiameter(D=D1, OF=OF, Ever=1)
        oL1 = CPFWO(s, L=L1, B=B1, D1=D12, D2=D1, D3=D13, W=W1)
        oI1 = ((CYLINDER(s, R=D1 / 2.0, H=L1, O=DI1 / 2.0)).rotateY(270)).translate((L1, 0, 0))
        oI1.uniteWith(oL1)
        oL1.erase()
        oTMP.uniteWith(oI1)
        oI1.erase()
    if noRight == 0:
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        oL2 = CPFWO(s, L=L2, B=B2, D1=D22, D2=D2, D3=D23, W=W2).rotateZ(180).translate((L, 0, -E))
        oI2 = ((CYLINDER(s, R=D2 / 2.0, H=L2, O=DI2 / 2.0)).rotateY(90)).translate((L - L2, 0, -E))
        oI2.uniteWith(oL2)
        oL2.erase()
        oTMP.uniteWith(oI2)
        oI2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0), WA1)
    s.setPoint((L, 0, 0 - E), (1, 0, 0), WA2)
