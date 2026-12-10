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
from varmain.supportssub.csgdsub.csgd_util import *


@activate(Group="Support", TooltipShort="CSGD001_OF", TooltipLong="CSGD001_OF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(I=LENGTH, TooltipShort="I")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CSGD001_OF(s, D=90.0, L=400.0, L1=30.0, I=20.0, OF=-1.0, ID='CSGD001_OF', **kw):
    if L <= 0.0:
        L = defaultPipeLength
    OF = getThickness(D=D, OF=OF, Ever=1)
    DI = getInsideDiameter(D=D, OF=OF, Ever=1)
    oTH = ((CYLINDER(s, R=D / 2.0, H=L - (L1 - I), O=DI / 2.0)).rotateY(90)).translate((L1 - I, 0, 0))
    oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF).rotateY(180).translate((L1 - I, 0, 0))
    oTH.uniteWith(oL1)
    oL1.erase()
    if OF > 0.0:
        oTE = ((CYLINDER(s, R=D / 2.0, H=OF, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
        oTH.uniteWith(oTE)
        oTE.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setLinearDimension('L', (0, 0, 0), (L, 0, 0))
