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
from varmain.pipesub.cpp_util import *


@activate(Group="Support", TooltipShort="CPP_OFOF", TooltipLong="CPP_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPP_OFOF(s, D=114.3, L=100.0, OF=-1.0, L1=30.0, I1=20.0, L2=25.0, I2=15.0, ID='CPP_OFOF', **kw):
    noLeft = 0
    noRight = 0
    if I2 <= 0:
        I2 = I1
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
    DI = getInsideDiameter(D=D, OF=OF, Ever=1)
    if L > 0:
        oTH = ((CYLINDER(s, R=D / 2.0, H=(L - (L1 - I1)) - (L2 - I2), O=DI / 2.0)).rotateY(90)).translate((L1 - I1, 0.0, 0.0))
    else:
        oTH = None
        L = -L
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF).rotateY(180).translate((L1 - I1, 0.0, 0.0))
        if oTH:
            oTH.uniteWith(oL1)
            oL1.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D, D2=0.0, L=L2, OF=OF).translate(((L - L2) + I2, 0.0, 0.0))
        if oTH:
            oTH.uniteWith(oL2)
            oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0, I1, L1 - I1)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0, I2, L2 - I2)
