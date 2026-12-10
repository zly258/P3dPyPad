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
from varmain.supportssub.csgdsub.csgd_util import *


@activate(Group="Support", TooltipShort="CSGD001_F_", TooltipLong="CSGD001_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(B=LENGTH, TooltipShort="B")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(OF=LENGTH, TooltipShort="OF")
@param(W=LENGTH, TooltipShort="W")
@param(ID=STRING, TooltipShort="组件标识")
def CSGD001_F_(s, D=90.0, L=400.0, L1=44.0, B=22.0, D2=220.0, D3=170.0, OF=-1.0, W=0.0, ID='CSGD001_F_', **kw):
    if L <= 0.0:
        L = defaultPipeLength
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if W == -1:
        W = D + (sF * 2.0)
    else:
        if W <= 0.0:
            W = D2
    DI = getInsideDiameter(D=D, OF=OF, Ever=1)
    DO = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True)
    oTH = (CYLINDER(s, R=D / 2.0, H=L, O=DI / 2.0)).rotateY(90)
    oF1 = CPFWO(s, L=L1, B=B, D1=D2, D2=DO, D3=D3, W=W)
    oTH.uniteWith(oF1)
    oF1.erase()
    if OF > 0.0:
        oTE = ((CYLINDER(s, R=D / 2.0, H=OF, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
        oTH.uniteWith(oTE)
        oTE.erase()
    if W >= D2:
        wA = 0.0
    else:
        wA = 90.0
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), wA)
    s.setLinearDimension('L', (0, 0, 0), (L, 0, 0))
