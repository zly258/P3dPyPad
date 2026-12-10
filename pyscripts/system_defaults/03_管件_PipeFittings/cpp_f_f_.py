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
from varmain.pipesub.cpp_util import *


@activate(Group="Support", TooltipShort="CPP_F_F_", TooltipLong="CPP_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(B1=LENGTH, TooltipShort="B1")
@param(D12=LENGTH, TooltipShort="D12")
@param(W1=LENGTH, TooltipShort="W1")
@param(D13=LENGTH, TooltipShort="D13")
@param(L2=LENGTH, TooltipShort="L2")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(W2=LENGTH, TooltipShort="W2")
@param(D23=LENGTH, TooltipShort="D23")
@param(ID=STRING, TooltipShort="组件标识")
def CPP_F_F_(s, D=114.3, L=100.0, OF=-1.0, L1=44.0, B1=22.0, D12=220.0, W1=0.0, D13=170.0, L2=33.0, B2=16.0, D22=220.0, W2=0.0, D23=170.0, ID='CPP_F_F_', **kw):
    noLeft = 0
    noRight = 0
    if L1 == -2:
        L1 = 0.0
        noLeft = 1
    if L2 == -2:
        L2 = 0.0
        noRight = 1
    else:
        if L2 == 0:
            L2 = L1
    if D22 <= 0.0:
        D22 = D12
    xH1 = D12 + (OF * 2.0)
    if D12 < xH1:
        D12 = xH1
    if W1 == -1:
        W1 = xH1
    else:
        if W1 == 0.0:
            W1 = D12
    xH2 = D22 + (OF * 2.0)
    if D22 < xH2:
        D22 = xH2
    if W2 == -1.0:
        W2 = xH2
    else:
        if W2 == 0.0:
            W2 = D22
    if D23 <= 0.0:
        D23 = D13
    if B2 <= 0.0:
        B2 = B1
    if L == 0.0:
        L = defaultPipeLength
    DI = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True)
    DO = getInsideDiameter(D=D, OF=OF, Ever=1)
    if L > 0:
        oTH = (CYLINDER(s, R=D / 2.0, H=L, O=DO / 2.0)).rotateY(90.0)
    else:
        oTH = None
        L = -L
    if noLeft == 0:
        oF1 = CPFWO(s, L=L1, B=B1, D1=D12, D2=D, D3=D13, W=W1, OF=OF)
        if oTH:
            oTH.uniteWith(oF1)
            oF1.erase()
    if noRight == 0:
        oF2 = CPFWO(s, L=L2, B=B2, D1=D22, D2=D, D3=D23, W=W2, OF=OF).rotateZ(180).translate((L, 0.0, 0.0))
        if oTH:
            oTH.uniteWith(oF2)
            oF2.erase()
    if W1 <= D12:
        WA1 = 0.0
    else:
        WA1 = 90.0
    if W2 <= D22:
        WA2 = 0.0
    else:
        WA2 = 90.0
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), WA1, 0.0, L1)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), WA2, 0.0, L2)
