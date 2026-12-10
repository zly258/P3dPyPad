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


@activate(Group="Support", TooltipShort="CPMW", TooltipLong="CPMW", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(ID=STRING, TooltipShort="组件标识")
def CPMW(s, D=114.3, L=2.0, ID='CPMW', **kw):
    R1 = D / 2.0
    R2 = L / 2.0
    o1 = TORUS(s, R1=R1, R2=R2).rotateY(90).translate((R2, 0, 0))
    o2 = CYLINDER(s, R=R1, H=L, O=0.0).rotateY(90)
    o1.subtractFrom(o2)
    o2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0), (1, 0, 0))
