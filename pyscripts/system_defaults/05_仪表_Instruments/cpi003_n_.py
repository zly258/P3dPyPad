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
from varmain.instrsub.cpi003sub.cpi003 import *


@activate(Group="Support", TooltipShort="CPI003_N_", TooltipLong="CPI003_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(L3=LENGTH, TooltipShort="L3")
@param(D3=LENGTH, TooltipShort="D3")
@param(EX=LENGTH, TooltipShort="EX")
@param(EY=LENGTH, TooltipShort="EY")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPI003_N_(s, D1=21.3, D2=100.0, L=150.0, L1=50.0, L3=-1, D3=-1, EX=0.0, EY=0.0, OF=-1.0, ID='CPI003_N_', **kw):
    if OF == -1:
        OF = getThickness(D=D1, OF=OF)
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    if L3 <= 0.0:
        L3 = sF
    if D3 <= 0.0:
        D3 = D1 + (sF * 2.0)
    oA = CPI003(s, D1=D1, D2=D2, L=L, L1=L1, EX=EX, EY=EX)
    oB = CYLINDER(s, R=D3 / 2.0, H=L3, O=0.0)
    oG = (CYLINDER(s, R=D1 * 0.01, H=D1 * 0.01, O=0.0)).translate((0.0, 0.0, L - (L1 / 2.0)))
    oG.uniteWith(oA)
    oA.erase()
    oG.uniteWith(oB)
    oB.erase()
    s.setPoint((0, 0, 0), (0, 0, -1))
