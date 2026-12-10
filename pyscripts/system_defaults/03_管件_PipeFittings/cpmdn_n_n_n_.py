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
from varmain.miscellaneoussub.cpmdsub.cpmdnsub.cpmdn import *


@activate(Group="Support", TooltipShort="CPMDN_N_N_N_", TooltipLong="CPMDN_N_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L=LENGTH, TooltipShort="L")
@param(LN=LENGTH, TooltipShort="LN")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(D12=LENGTH, TooltipShort="D12")
@param(L2=LENGTH, TooltipShort="L2")
@param(D22=LENGTH, TooltipShort="D22")
@param(L3=LENGTH, TooltipShort="L3")
@param(D32=LENGTH, TooltipShort="D32")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDN_N_N_N_(s, D1=114.3, D2=0.0, D3=60.3, L=500.0, LN=650.0, H1=200.0, H2=300.0, H3=100.0, R2=75.0, OF=-1.0, L1=0.0, D12=0.0, L2=0.0, D22=0.0, L3=0.0, D32=0.0, ID='CPMDN_N_N_N_', **kw):
    noLeft = False
    noRight = False
    noTap = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D2
    if H2 <= 0.0:
        H2 = H1
    if H3 <= 0.0:
        H3 = H2 / 3.0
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
        if noRight:
            L3 = -2
        else:
            L3 = L2
    if L3 == -2:
        L3 = 0.0
        noTap = True
    if D12 == 0:
        D12 = D1 + (sF * 2.0)
    if D22 == 0:
        D22 = D2 + (sF * 2.0)
    if D32 == 0:
        D32 = D3 + (sF2 * 2.0)
    o0 = CPMDN(s, D1=D1, D2=D2, D3=D3, L=L, LN=LN, H1=H1, H2=H2, H3=H3, R2=R2, OF=OF)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = (CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)) / 2.0)).rotateY(90)
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        DI1 = D1 - ((sF * 2) - 0)
        oL1 = CPFLR(s, L=L1, D1=D12, D2=DI1)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        DI2 = D2 - ((sF * 2) - 0)
        oL2 = CPFLR(s, L=L2, D1=D22, D2=DI2).rotateY(90).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if (not noTap):
        DI3 = D3 - ((sF2 * 2) - 0)
        oL3 = CPFLR(s, L=L3, D1=D32, D2=DI3).rotateZ(180.0).translate((LN, 0.0, (H2 - H1) - H3))
        oTMP.uniteWith(oL3)
        oL3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((LN, 0.0, (H2 - H1) - H3), (1.0, 0.0, 0.0), 0.0)
