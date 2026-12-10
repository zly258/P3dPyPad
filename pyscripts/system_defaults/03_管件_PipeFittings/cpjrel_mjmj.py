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
from varmain.reducersub.cpjrelsub.cpjrel import *


@activate(Group="Support", TooltipShort="CPJREL_MJMJ", TooltipLong="CPJREL_MJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(E=LENGTH, TooltipShort="E")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJREL_MJMJ(s, D1=114.3, D2=60.3, L=210.0, E=0.0, LL=0.0, LR=0.0, L1=35.0, L2=35.0, I1=25.0, I2=25.0, OF=-1.0, ID='CPJREL_MJMJ', **kw):
    noLeft = 0
    noRight = 0
    if L1 == -2:
        L1 = 0.0
        I1 = 0.0
        noLeft = 1
    if L2 == 0.0:
        if noLeft == 1:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2:
        L2 = 0.0
        I2 = 0.0
        noRight = 1
    if E == 0.0:
        E = (D1 / 2.0) - (D2 / 2.0)
    LS = (L - (L1 - I1)) - (L2 - I2)
    if LL == 0.0 and LR == 0.0:
        LL = LS / 3.0
        LR = LL
    else:
        if LL == 0.0:
            LL = (LS - LR) / 2.0
        else:
            if LR == 0.0:
                LR = (LS - LL) / 2.0
    if LL > 0.0:
        xD1 = D1
    else:
        xD1 = D1 + (getThickness(D=D1, OF=OF, Ever=None) * 2.0)
    if LR > 0.0:
        xD2 = D2
    else:
        xD2 = D2 + (getThickness(D=D2, OF=OF, Ever=None) * 2.0)
    o0 = CPJREL(s, D1=xD1, D2=xD2, L=LS, LL=LL - (L1 - I1), LR=LR - (L2 - I2), E=E, OF=OF)
    o0.translate((L1 - I1, 0, 0))
    if noLeft == 0 or (noRight == 0):
        oTMP = ((CYLINDER(s, R=xD1 / 2.0, H=0.001, O=(xD1 - 1.0) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(o0)
        o0.erase()
    if noLeft == 0:
        oL1 = CON_MJ(s, D1=D1, D2=0.0, L=L1, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=L2, NOEXT=1).translate(((L - L2) + I2, 0, -E))
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0 - E), (1, 0, 0))
