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


@activate(Group="Support", TooltipShort="CPC_OM", TooltipLong="CPC_OM", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(DISP=INT, TooltipShort="DISP")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPC_OM(s, D=114.3, L=64.0, L1=35.0, DISP=0, OF=-1.0, ID='CPC_OM', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    o0 = (CPC(s, D=D, L=L - L1, DISP=DISP, OF=OF)).translate((L1, 0.0, 0.0))
    o1 = CON_OM(s, D1=D, D2=0.0, L=L1, OF=OF).rotateZ(180.0).translate((L1, 0.0, 0.0))
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D / 2.0) - 0.01)).rotateY(90.0)).translate((L1, 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    oTMP.uniteWith(o1)
    o1.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
