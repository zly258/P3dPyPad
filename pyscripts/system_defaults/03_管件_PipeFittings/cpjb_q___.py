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


@activate(Group="Support", TooltipShort="CPJB_Q___", TooltipLong="CPJB_Q___", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(CW=LENGTH, TooltipShort="CW")
@param(CH=LENGTH, TooltipShort="CH")
@param(CC=LENGTH, TooltipShort="CC")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_Q___(s, D=25.0, L=10.0, CW=40.0, CH=0.0, CC=0.0, OF=-1.0, ID='CPJB_Q___', **kw):
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=D)
    OF = getThickness(D, OF=0.0, Ever=True, mustCalc=True)
    cO = 0.0
    if vC[33] > 0.0:
        cO = (D / 2.0) - OF
    o0 = ((CYLINDER(s, R=D / 2.0, H=L, O=cO)).rotateY(-90.0)).translate((L, 0.0, 0.0))
    o1 = CON_Q_(s, CW=vC[0], CH=vC[1], CC=vC[2], O=vC[3]).translate((L, 0.0, 0.0))
    pt1 = o1.pointAt(1)
    di1 = o1.directionAt(1)
    o0.uniteWith(o1)
    o1.erase()
    s.setPoint(pt1, di1, 0.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
