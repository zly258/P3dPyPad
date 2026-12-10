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
from varmain.supportssub.csgdsub.csgd_util import *


@activate(Group="Support", TooltipShort="CSGD001_N_", TooltipLong="CSGD001_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(D1=LENGTH, TooltipShort="D1")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CSGD001_N_(s, D=90.0, L=400.0, L1=0.0, D1=0.0, OF=-1.0, ID='CSGD001_N_', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if L1 == 0.0 or (L1 == -1):
        L1 = sF
    if D1 == 0:
        D1 = D + (sF * 2.0)
    if L <= 0.0:
        L = defaultPipeLength
    DI = getInsideDiameter(D=D, OF=OF, Ever=1)
    oTH = (CYLINDER(s, R=D / 2.0, H=L - L1, O=DI / 2.0)).rotateY(90)
    oTH.translate((L1, 0, 0))
    oF1 = CPFLR(s, L=L1, D1=D1, D2=DI)
    oTH.uniteWith(oF1)
    oF1.erase()
    if OF > 0.0:
        oTE = ((CYLINDER(s, R=D / 2.0, H=OF, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
        oTH.uniteWith(oTE)
        oTE.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setLinearDimension('L', (0, 0, 0), (L, 0, 0))
