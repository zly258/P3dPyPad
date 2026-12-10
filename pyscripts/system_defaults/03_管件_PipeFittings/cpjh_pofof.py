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
from varmain.couplingsub.cpjh import *


@activate(Group="Support", TooltipShort="CPJH_POFOF", TooltipLong="CPJH_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(HH=LENGTH, TooltipShort="HH")
@param(HL=LENGTH, TooltipShort="HL")
@param(HT=LENGTH, TooltipShort="HT")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJH_POFOF(s, D=114.3, L=150.0, HH=0.0, HL=0.0, HT=0.0, OF=-1.0, I1=25.0, I2=25.0, ID='CPJH_POFOF', **kw):
    if I2 == 0.0:
        I2 = I1
    noLeft = 0
    OF = getThickness(D=D, OF=OF, Ever=1)
    xD1 = D + (getThickness(D=D, OF=OF, Ever=None) * 2.0)
    xD2 = D + (getThickness(D=D, OF=OF, Ever=None) * 2.0)
    if I1 <= 0.0:
        I1 = 0.0
        noLeft = 1
        xD1 = D
    noRight = 0
    if I2 <= 0.0:
        I2 = 0.0
        noRight = 1
        xD2 = D
    o0 = (CPJH(s, D=xD1, L=(L + I1) + I2, HH=HH, HL=HL, HT=HT, OF=OF, D2=xD2)).translate((-I1, 0, 0))
    oTMP = ((CYLINDER(s, R=(xD2 - (xD2 * 0.01)) / 2.0, H=xD2 * 0.01, O=(xD2 - ((xD2 * 0.01) * 2.0)) / 2.0)).rotateY(90.0)).translate((L / 2.0, 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0), (1, 0, 0))
