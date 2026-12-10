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
from varmain.capsub.cpc import *


@activate(Group="Support", TooltipShort="CPC_N_", TooltipLong="CPC_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(D1=LENGTH, TooltipShort="D1")
@param(L1=LENGTH, TooltipShort="L1")
@param(DISP=INT, TooltipShort="DISP")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPC_N_(s, D=114.3, L=64.0, D1=0.0, L1=0.0, DISP=0, OF=-1.0, ID='CPC_N_', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if D1 <= 0.0:
        D1 = D + (sF * 2.0)
    if L1 <= 0.0:
        L1 = sF
    o0 = CPC(s, D=D, L=L, DISP=DISP, OF=OF)
    O = getInsideDiameter(D, OF=OF, Ever=None) / 2.0
    o1 = (CYLINDER(s, R=D1 / 2.0, H=L1, O=O)).rotateY(90.0)
    o1.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
