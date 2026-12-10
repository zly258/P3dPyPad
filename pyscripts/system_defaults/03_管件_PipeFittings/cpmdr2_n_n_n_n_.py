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
from varmain.miscellaneoussub.cpmdsub.cpmdr2sub.cpmdr2 import *


@activate(Group="Support", TooltipShort="CPMDR2_N_N_N_N_", TooltipLong="CPMDR2_N_N_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(D12=LENGTH, TooltipShort="D12")
@param(L2=LENGTH, TooltipShort="L2")
@param(D22=LENGTH, TooltipShort="D22")
@param(L3=LENGTH, TooltipShort="L3")
@param(D32=LENGTH, TooltipShort="D32")
@param(L4=LENGTH, TooltipShort="L4")
@param(D42=LENGTH, TooltipShort="D42")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR2_N_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, H2=0.0, R2=75.0, OF=-1.0, L1=0.0, D12=0.0, L2=0.0, D22=0.0, L3=0.0, D32=0.0, L4=0.0, D42=0.0, ID='CPMDR2_N_N_N_N_', **kw):
    noLeft = False
    noRight = False
    noVent1 = False
    noVent2 = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D1
    if D4 <= 0.0:
        D4 = D2
    if H1 <= 0.0:
        H1 = H / 2.0
    if H2 <= 0.0:
        H2 = H1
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
    sF1 = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D2, OF=OF, Ever=1, mustCalc=True)
    sF3 = getThickness(D=D3, OF=OF, Ever=1, mustCalc=True)
    sF4 = getThickness(D=D4, OF=OF, Ever=1, mustCalc=True)
    if L1 == 0.0 or (L1 == -1):
        L1 = sF1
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
            L2 = sF1
    if L3 == 0.0:
        if noLeft:
            L3 = -2
        else:
            L3 = L1
    if L3 == -2:
        L3 = 0.0
        noVent1 = True
    if L4 == 0.0:
        if noRight:
            L4 = -2
        else:
            L4 = L2
    if L4 == -2:
        L4 = 0.0
        noVent2 = True
    if D12 == 0:
        D12 = D1 + (sF1 * 2.0)
    if D22 == 0:
        D22 = D2 + (sF2 * 2.0)
    if D32 == 0:
        D32 = D3 + (sF3 * 2.0)
    if D42 == 0:
        D42 = D4 + (sF4 * 2.0)
    o0 = CPMDR2(s, D1=D1, D2=D2, D3=D3, D4=D4, L=L, LL=LL, LR=LR, H=H, H1=H1, H2=H2, R2=R2, OF=OF)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    xL1 = o0.pointAt(2).x()
    xL2 = o0.pointAt(3).x()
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
        DI3 = D3 - ((sF3 * 2) - 0)
        oL3 = CPFLR(s, L=L3, D1=D32, D2=DI3).rotateY(90.0).translate((xL1, 0.0, H1))
        oTMP.uniteWith(oL3)
        oL3.erase()
    if (not noVent2):
        DI4 = D4 - ((sF4 * 2) - 0)
        oL4 = CPFLR(s, L=L4, D1=D42, D2=DI4).rotateY(90.0).translate((xL2, 0.0, H2))
        oTMP.uniteWith(oL4)
        oL4.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((xL2, 0.0, H2), (0.0, 0.0, 1.0), 0.0)
