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


@activate(Group="Support", TooltipShort="CPJB_Q_HM", TooltipLong="CPJB_Q_HM", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(H=LENGTH, TooltipShort="H")
@param(CW=LENGTH, TooltipShort="CW")
@param(CH=LENGTH, TooltipShort="CH")
@param(CC=LENGTH, TooltipShort="CC")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_Q_HM(s, D=25.0, H=38.5, CW=40.0, CH=0.0, CC=0.0, OF=-1.0, ID='CPJB_Q_HM', **kw):
    O = getInsideDiameter(D, OF=OF, Ever=1, mustCalc=True)
    O2 = getInsideDiameter(O, OF=OF, Ever=1)
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=O2)
    oX = CON_HM(s, D=D, H=H, O2=O2, OF=OF)
    o0 = (CYLINDER(s, R=(O / 2.0) - ((O / 2.0) * 0.001), H=H * 0.0001, O=(O2 / 2.0) + ((O2 / 2.0) * 0.001))).rotateY(-90.0)
    o0.uniteWith(oX)
    oX.erase()
    o1 = CON_Q_(s, CW=vC[0], CH=vC[1], CC=vC[2], O=vC[3])
    pt1 = o1.pointAt(1)
    di1 = o1.directionAt(1)
    o0.uniteWith(o1)
    o1.erase()
    if vC[32] > 0.0 and O2 > 0.0:
        o2 = ((CYLINDER(s, R=O2 / 2.0, H=H, O=0.0)).rotateY(90.0)).translate((-H, 0.0, 0.0))
        o0.subtractFrom(o2)
        o2.erase()
    s.setPoint(pt1, di1, 0.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
