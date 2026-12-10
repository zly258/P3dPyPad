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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *
from varmain.miscellaneoussub.cpmdsub.cpmdnsub.cpmdn import *


@activate(Group="Support", TooltipShort="CPMDN_F_F_F_", TooltipLong="CPMDN_F_F_F_", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(W1=LENGTH, TooltipShort="W1")
@param(L2=LENGTH, TooltipShort="L2")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(D23=LENGTH, TooltipShort="D23")
@param(W2=LENGTH, TooltipShort="W2")
@param(L3=LENGTH, TooltipShort="L3")
@param(B3=LENGTH, TooltipShort="B3")
@param(D32=LENGTH, TooltipShort="D32")
@param(D33=LENGTH, TooltipShort="D33")
@param(W3=LENGTH, TooltipShort="W3")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDN_F_F_F_(s, D1=114.3, D2=0.0, D3=60.3, L=500.0, LN=650.0, H1=200.0, H2=300.0, H3=100.0, R2=75.0, OF=-1.0, L1=44.0, B1=22.0, D12=220.0, D13=170.0, W1=0.0, L2=44.0, B2=22.0, D22=220.0, D23=170.0, W2=0.0, L3=33.0, B3=18.0, D32=165.0, D33=115.0, W3=0.0, ID='CPMDN_F_F_F_', **kw):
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
    if L3 == 0.0:
        if noRight:
            L3 = -2
        else:
            L3 = L2
    if L3 == -2:
        L3 = 0.0
        noTap = True
    if D22 <= 0:
        D22 = D12
    if D32 <= 0:
        D32 = D22
    if D23 <= 0:
        D23 = D13
    if D33 <= 0:
        D33 = D23
    if B2 <= 0:
        B2 = B1
    if B3 <= 0:
        B2 = B2
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D2, OF=OF, Ever=1, mustCalc=True)
    sF3 = getThickness(D=D3, OF=OF, Ever=1, mustCalc=True)
    if W1 == -1:
        W1 = D1 + (sF * 2.0)
    else:
        if W1 <= 0.0:
            W1 = D12
    if W2 == -1:
        W2 = D2 + (sF2 * 2.0)
    else:
        if W2 <= 0.0:
            W2 = D22
    if W3 == -1:
        W3 = D3 + (sF3 * 2.0)
    else:
        if W3 <= 0.0:
            W3 = D32
    o0 = CPMDN(s, D1=D1, D2=D2, D3=D3, L=L, LN=LN, H1=H1, H2=H2, H3=H3, R2=R2, OF=OF)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = (CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)) / 2.0)).rotateY(90)
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        DI1 = D1 - ((sF * 2) - 0)
        oL1 = CPFWO(s, L=L1, B=B1, D1=D12, D2=DI1, D3=D13, W=W1).rotateX(90.0)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        DI2 = D2 - ((sF * 2) - 0)
        oL2 = CPFWO(s, L=L2, B=B2, D1=D22, D2=DI2, D3=D23, W=W2).rotateY(90.0).rotateZ(90.0).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if (not noTap):
        DI3 = D3 - ((sF2 * 2) - 0)
        oL3 = CPFWO(s, L=L3, B=B3, D1=D32, D2=DI3, D3=D33, W=W3).rotateX(90.0).rotateZ(180.0).translate((LN, 0.0, (H2 - H1) - H3))
        oTMP.uniteWith(oL3)
        oL3.erase()
    if W1 >= D12:
        wA1 = 90.0
    else:
        wA1 = 0.0
    if W2 >= D22:
        wA2 = 0.0
    else:
        wA2 = 90.0
    if W3 >= D32:
        wA3 = 0.0
    else:
        wA3 = 90.0
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), wA1)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), wA2)
    s.setPoint((LN, 0.0, (H2 - H1) - H3), (1.0, 0.0, 0.0), wA3)
