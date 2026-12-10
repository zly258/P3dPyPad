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
from varmain.flangesub.cpflr import *
from varmain.reducersub.cpjrelsub.cpjrel import *


@activate(Group="Support", TooltipShort="CPJREL_N_N_", TooltipLong="CPJREL_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(E=LENGTH, TooltipShort="E")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(L1=LENGTH, TooltipShort="L1")
@param(D12=LENGTH, TooltipShort="D12")
@param(L2=LENGTH, TooltipShort="L2")
@param(D22=LENGTH, TooltipShort="D22")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJREL_N_N_(s, D1=114.3, D2=60.3, L=210.0, E=0.0, LL=0.0, LR=0.0, L1=0.0, D12=0.0, L2=0.0, D22=0.0, OF=-1.0, ID='CPJREL_N_N_', **kw):
    if E == 0.0:
        E = (D1 / 2.0) - (D2 / 2.0)
    noLeft = 0
    noRight = 0
    OF = getThickness(D=D1, OF=OF, Ever=1)
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    if L1 == 0.0 or (L1 == -1):
        L1 = sF
    if L1 == -2:
        L1 = 0.0
        noLeft = 1
    if L2 == 0.0:
        if noLeft == 1:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2:
        L2 = 0.0
        noRight = 1
    else:
        if L2 == -1:
            L2 = sF
    if D12 == 0:
        D12 = D1 + (sF * 2.0)
    if D22 == 0:
        D22 = D2 + (sF * 2.0)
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
        oL1 = CPFLR(s, L=L1, D1=D12, D2=DI1)
        oI1 = ((CYLINDER(s, R=D1 / 2.0, H=L1, O=DI1 / 2.0)).rotateY(270)).translate((L1, 0, 0))
        oI1.uniteWith(oL1)
        oL1.erase()
        oTMP.uniteWith(oI1)
        oI1.erase()
    if noRight == 0:
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        oL2 = CPFLR(s, L=L2, D1=D22, D2=DI2).translate((L - L2, 0, -E))
        oI2 = ((CYLINDER(s, R=D2 / 2.0, H=L2, O=DI2 / 2.0)).rotateY(90)).translate((L - L2, 0, -E))
        oI2.uniteWith(oL2)
        oL2.erase()
        oTMP.uniteWith(oI2)
        oI2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0 - E), (1, 0, 0))
