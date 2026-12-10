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


@activate(Group="Support", TooltipShort="CPC_MJ", TooltipLong="CPC_MJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(I=LENGTH, TooltipShort="I")
@param(DISP=INT, TooltipShort="DISP")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPC_MJ(s, D=114.3, L=64.0, I=20.0, DISP=0, OF=-1.0, ID='CPC_MJ', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    D1 = D + (sF * 2.0)
    o0 = CPC(s, D=D1, L=L, DISP=DISP, OF=OF).translate((-I, 0.0, 0.0))
    R2 = D1 / 2.0
    o1 = ((CYLINDER(s, R=R2 + (R2 - (D / 2.0)), H=sF, O=R2)).rotateY(90)).translate((-I, 0.0, 0.0))
    o1.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
