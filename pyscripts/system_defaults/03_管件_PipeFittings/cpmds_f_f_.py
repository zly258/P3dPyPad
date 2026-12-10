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
from varmain.miscellaneoussub.cpmdsub.cpmdssub.cpmds import *


@activate(Group="Support", TooltipShort="CPMDS_F_F_", TooltipLong="CPMDS_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(SL=LENGTH, TooltipShort="SL")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(RHD=INT, TooltipShort="RHD")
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
@param(ID=STRING, TooltipShort="组件标识")
def CPMDS_F_F_(s, D=114.3, D2=0.0, L=500.0, SL=0.0, H1=200.0, H2=300.0, R2=75.0, OF=-1.0, RHD=1, L1=44.0, B1=22.0, D12=220.0, D13=170.0, W1=0.0, L2=33.0, B2=16.0, D22=200.0, D23=150.0, W2=0.0, ID='CPMDS_F_F_', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if SL <= 0.0:
        SL = D2
    if H2 <= 0.0:
        H2 = H1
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
    if D22 <= 0:
        D22 = D12
    if D23 <= 0:
        D23 = D13
    if B2 <= 0:
        B2 = B1
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D2, OF=OF, Ever=1, mustCalc=True)
    if W1 == -1:
        W1 = D + (sF * 2.0)
    else:
        if W1 <= 0.0:
            W1 = D12
    if W2 == -1:
        W2 = D2 + (sF2 * 2.0)
    else:
        if W2 <= 0.0:
            W2 = D22
    if RHD == 1:
        yP2 = SL
        yD2 = 1.0
        xR = -90.0
    else:
        yP2 = -SL
        yD2 = -1.0
        xR = 90.0
    o0 = CPMDS(s, D=D, D2=D2, L=L, SL=SL, H1=H1, H2=H2, R2=R2, OF=OF, RHD=RHD)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = (CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 1.0) / 2.0)).rotateY(90)
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        DI1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        oL1 = CPFWO(s, L=L1, B=B1, D1=D12, D2=DI1, D3=D13, W=W1).rotateX(90.0)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        DI2 = getInsideDiameter(D=D, OF=OF, Ever=1)
        oL2 = CPFWO(s, L=L2, B=B2, D1=D22, D2=DI2, D3=D23, W=W2).rotateY(90.0).rotateZ(0.0).rotateX(xR).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if W1 >= D12:
        wA1 = 90.0
    else:
        wA1 = 0.0
    if W2 >= D22:
        wA2 = 0.0
    else:
        wA2 = 90.0
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), wA1)
    s.setPoint((L, yP2, H2 - H1), (0.0, yD2, 0.0), wA2)
