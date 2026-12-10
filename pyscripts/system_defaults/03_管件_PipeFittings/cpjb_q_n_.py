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


@activate(Group="Support", TooltipShort="CPJB_Q_N_", TooltipLong="CPJB_Q_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(CW=LENGTH, TooltipShort="CW")
@param(CH=LENGTH, TooltipShort="CH")
@param(CC=LENGTH, TooltipShort="CC")
@param(L1=LENGTH, TooltipShort="L1")
@param(D1=LENGTH, TooltipShort="D1")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_Q_N_(s, D=25.0, L=10.0, CW=40.0, CH=0.0, CC=0.0, L1=-1.0, D1=-1.0, OF=-1.0, ID='CPJB_Q_N_', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    O = getInsideDiameter(D, OF=OF, Ever=1, mustCalc=True)
    noRight = False
    if L1 == -2:
        noRight = True
        L1 = 0.0
    if (not noRight):
        sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
        if L1 <= 0.0:
            L1 = sF
        if D1 <= 0:
            D1 = D + (sF * 2.0)
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=D)
    o0 = (CYLINDER(s, R=D / 2.0, H=L, O=0.0)).rotateY(90.0)
    if (not noRight):
        DI2 = getInsideDiameter(D=D, OF=OF, Ever=1)
        o1 = CPFLR(s, L=L1, D1=D1, D2=DI2)
        o0.uniteWith(o1)
        o1.erase()
    o2 = CON_Q_(s, CW=vC[0], CH=vC[1], CC=vC[2], O=vC[3]).translate((L, 0.0, 0.0))
    pt1 = o2.pointAt(1)
    di1 = o2.directionAt(1)
    o0.uniteWith(o2)
    o2.erase()
    if OF > 0.0:
        o3 = (CYLINDER(s, R=O / 2.0, H=L, O=0.0)).rotateY(90.0)
        o0.subtractFrom(o3)
        o3.erase()
    s.setPoint(pt1, di1, 0.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
