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
from varmain.pipesub.cpp_util import *


@activate(Group="Support", TooltipShort="CPP_N_N_", TooltipLong="CPP_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(D1=LENGTH, TooltipShort="D1")
@param(L2=LENGTH, TooltipShort="L2")
@param(D2=LENGTH, TooltipShort="D2")
@param(ID=STRING, TooltipShort="组件标识")
def CPP_N_N_(s, D=114.3, L=100.0, OF=-1.0, L1=0.0, D1=0.0, L2=0.0, D2=0.0, ID='CPP_N_N_', **kw):
    noLeft = 0
    noRight = 0
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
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
    if D1 <= 0.0:
        D1 = D + (sF * 2.0)
    if D2 <= 0.0:
        D2 = D1
    if L == 0.0:
        L = defaultPipeLength
    DI = getInsideDiameter(D=D, OF=OF, Ever=1)
    if L > 0:
        oTH = (CYLINDER(s, R=D / 2.0, H=(L - L1) - L2, O=DI / 2.0)).rotateY(90.0)
    else:
        oTH = None
        L = -L
    if noLeft == 0:
        oF1 = CPFLR(s, L=L1, D1=D1, D2=DI)
        if oTH:
            oTH.translate((L1, 0.0, 0.0))
            oTH.uniteWith(oF1)
            oF1.erase()
    if noRight == 0:
        oF2 = CPFLR(s, L=L2, D1=D2, D2=DI).translate((L - L2, 0.0, 0.0))
        if oTH:
            oTH.uniteWith(oF2)
            oF2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0, 0.0, L1)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0, 0.0, L2)
