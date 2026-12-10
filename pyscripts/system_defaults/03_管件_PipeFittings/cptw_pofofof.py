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
from varmain.teesub.cptwsub.cptw import *


@activate(Group="Support", TooltipShort="CPTW_POFOFOF", TooltipLong="CPTW_POFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(A=LENGTH, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTW_POFOFOF(s, D1=114.3, D2=0.0, D3=0.0, L1=105.0, L2=0.0, L3=0.0, I1=20.0, I2=20.0, I3=20.0, A=90.0, OF=-1.0, ID='CPTW_POFOFOF', **kw):
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = L1
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    if OF == 0.0:
        OF = -1
    o0 = CPTW(s, D1=CON_OF_MULT(D1), D2=CON_OF_MULT(D2), D3=CON_OF_MULT(D3), L1=L1, L2=L2, L3=L3, I1=-I1, I2=-I2, I3=-I3, A=A, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    oTMP = ((CYLINDER(s, R=CON_OF_MULT(D1) / 2.0, H=0.001, O=(CON_OF_MULT(D1) - 0.01) / 2.0)).rotateY(-90)).translate(pA1)
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
