# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *


@activate(Group="Support", TooltipShort="CPVX128", TooltipLong="CPVX128", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(L=LENGTH, TooltipShort="L")
@param(D=LENGTH, TooltipShort="D")
@param(ID=STRING, TooltipShort="组件标识")
def CPVX128(s, L=345.0, D=225.0, ID='CPVX128', **kw):
    oC1 = ((CONE(s, R1=D / 2.0, R2=0.0, H=L)).rotateY(180)).translate((0, 0, L))
