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


@activate(Group="Support", TooltipShort="CPMUB", TooltipLong="CPMUB", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(L=LENGTH, TooltipShort="L")
@param(B=LENGTH, TooltipShort="B")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(I=LENGTH, TooltipShort="I")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMUB(s, L=54.0, B=18.0, D1=158.0, D2=114.3, I=25.0, OF=-1.0, ID='CPMUB', **kw):
    if OF <= 0.0:
        OF = getThickness(D2, OF=OF, Ever=1)
    sF = getThickness(D2, OF=OF, Ever=1, mustCalc=True)
    R1 = D1 / 2.0
    if PnP3dACPAdapterIgnoreWallThickness or (OF <= 0.0):
        R3 = 0.0
    R3 = D2 / 2.0
    R2 = (D2 / 2.0) + sF
    o1 = ((CYLINDER(s, R=R2, H=L - B, O=R3)).rotateY(90)).translate((B, 0, 0))
    o0 = CYLINDER(s, R=R1, H=B, O=R3).rotateY(90)
    o0.uniteWith(o1)
    o1.erase()
    if OF > 0.0:
        o2 = CYLINDER(s, R=R3, H=L, O=0.0).rotateY(90)
        o0.subtractFrom(o2)
        o2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L - I, 0, 0), (1, 0, 0))
