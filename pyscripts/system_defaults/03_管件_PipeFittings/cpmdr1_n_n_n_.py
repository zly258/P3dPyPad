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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *
from varmain.miscellaneoussub.cpmdsub.cpmdr1sub.cpmdr1 import *


@activate(Group="Support", TooltipShort="CPMDR1_N_N_N_", TooltipLong="CPMDR1_N_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(V1=INT, TooltipShort="V1")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(D12=LENGTH, TooltipShort="D12")
@param(L2=LENGTH, TooltipShort="L2")
@param(D22=LENGTH, TooltipShort="D22")
@param(L3=LENGTH, TooltipShort="L3")
@param(D32=LENGTH, TooltipShort="D32")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR1_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, V1=1, R2=75.0, OF=-1.0, L1=0.0, D12=0.0, L2=0.0, D22=0.0, L3=0.0, D32=0.0, ID='CPMDR1_N_N_N_', **kw):
    noLeft = False
    noRight = False
    noVent1 = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        if V1 == 1:
            D3 = D1
        else:
            D3 = D2
    if H1 <= 0.0:
        H1 = H / 2.0
    if R2 <= 0.0:
        R2 = (H / 2.0) - (D1 * 0.0001)
    if (L - (R2 * 4.0)) < 0.0:
        R2 = (L / 4.0) - (D1 * 0.0001)
    if LL <= 0.0:
        LL = (L - (R2 * 2.0)) / 2.0
    if LL <= R2:
        LL = R2 + (D1 * 0.0001)
    if LR <= 0.0:
        LR = LL
    if LR <= R2:
        LR = R2 + (D1 * 0.0001)
    OF = getThickness(D=D1, OF=OF, Ever=1)
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D3, OF=OF, Ever=1, mustCalc=True)
    if L1 == 0.0 or (L1 == -1):
        L1 = sF
    if L1 == -2:
        L1 = 0.0
        noLeft = True
    if L2 == 0.0:
        if noLeft:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2:
        L2 = 0.0
        noRight = True
    else:
        if L2 == -1:
            L2 = sF
    if L3 == 0.0:
        if V1 == 1:
            if noLeft:
                L3 = -2
            else:
                L3 = L1
        else:
            if noRight:
                L3 = -2
            else:
                L3 = L2
    if L3 == -2:
        L3 = 0.0
        noVent1 = True
    if D12 == 0:
        D12 = D1 + (sF * 2.0)
    if D22 == 0:
        D22 = D2 + (sF * 2.0)
    if D32 == 0:
        D32 = D3 + (sF2 * 2.0)
    o0 = CPMDR1(s, D1=D1, D2=D2, D3=D3, L=L, LL=LL, LR=LR, H=H, H1=H1, V1=V1, R2=R2, OF=OF)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    xL1 = o0.pointAt(2).x()
    oTMP = (CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)) / 2.0)).rotateY(90)
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        DI1 = getInsideDiameter(D=D1, OF=OF, Ever=1)
        oL1 = CPFLR(s, L=L1, D1=D12, D2=DI1)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        oL2 = CPFLR(s, L=L2, D1=D22, D2=DI2).rotateY(180.0).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if (not noVent1):
        DI3 = D3 - ((sF2 * 2) - 0)
        oL3 = CPFLR(s, L=L3, D1=D32, D2=DI3).rotateY(90.0).translate((xL1, 0.0, H1))
        oTMP.uniteWith(oL3)
        oL3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
