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


@activate(Group="Support", TooltipShort="CPI001", TooltipLong="CPI001", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(EX=LENGTH, TooltipShort="EX")
@param(EY=LENGTH, TooltipShort="EY")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPI001(s, D1=21.3, D2=100.0, L=150.0, L1=50.0, EX=0.0, EY=0.0, OF=-1.0, ID='CPI001', **kw):
    R1 = D1 / 2.0
    R2 = D2 / 2.0
    oA = ((CYLINDER(s, R=R2, H=L1, O=0.0).rotateY(90.0).translate((-(L1 / 2.0), 0.0, 0.0))).rotateZ(90.0)).translate((EX, EY, L - R2))
    o2 = CYLINDER(s, R=R1, H=L - R2, O=0.0)
    oA.uniteWith(o2)
    o2.erase()
    if OF == -1:
        OF = getThickness(D=D1, OF=OF)
    if OF > 0.0:
        oC = CYLINDER(s, R=R1 - OF, H=L - R2, O=0.0)
        oD = ((CYLINDER(s, R=R2, H=L1, O=0.0).rotateY(90.0).translate((-(L1 / 2.0), 0.0, 0.0))).rotateZ(90.0)).translate((EX, EY, L - R2))
        oC.subtractFrom(oD)
        oD.erase()
        oA.subtractFrom(oC)
        oC.erase()
    s.setPoint((0, 0, 0), (0, 0, -1))
