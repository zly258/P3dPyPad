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


@activate(Group="Support", TooltipShort="CPJB_Q_F_", TooltipLong="CPJB_Q_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(CW=LENGTH, TooltipShort="CW")
@param(CH=LENGTH, TooltipShort="CH")
@param(CC=LENGTH, TooltipShort="CC")
@param(L1=LENGTH, TooltipShort="L1")
@param(B=LENGTH, TooltipShort="B")
@param(D1=LENGTH, TooltipShort="D1")
@param(D3=LENGTH, TooltipShort="D3")
@param(W=LENGTH, TooltipShort="W")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_Q_F_(s, D=25.0, L=40.0, CW=40.0, CH=0.0, CC=0.0, L1=38.0, B=16.0, D1=105.0, D3=40.0, W=0.0, OF=-1.0, ID='CPJB_Q_F_', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    O = getInsideDiameter(D, OF=OF, Ever=1, mustCalc=True)
    noRight = False
    if L1 == -2 or (B == -2):
        noRight = True
        L1 = 0.0
    if L1 == 0.0:
        L1 = L
    if (not noRight):
        if L1 == 0.0:
            L1 = L
        if L <= L1:
            L1 = L1 - (D * 0.001)
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=D)
    o0 = (CYLINDER(s, R=D / 2.0, H=L, O=0.0)).rotateY(90.0)
    if areEqual(W, 0.0):
        W = D1
    if D1 < W:
        WA = 90.0
    else:
        WA = 0.0
    if (not noRight):
        DI1 = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True)
        o1 = CPFWO(s, L=L1, B=B, D1=D1, D2=D, D3=D3, W=W)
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
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), WA)
