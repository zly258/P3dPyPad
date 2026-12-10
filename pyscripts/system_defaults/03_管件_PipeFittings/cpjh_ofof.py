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


@activate(Group="Support", TooltipShort="CPJH_OFOF", TooltipLong="CPJH_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(HH=LENGTH, TooltipShort="HH")
@param(HL=LENGTH, TooltipShort="HL")
@param(HT=LENGTH, TooltipShort="HT")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJH_OFOF(s, D=114.3, L=150.0, HH=0.0, HL=0.0, HT=0.0, OF=-1.0, L1=35.0, I1=25.0, L2=35.0, I2=25.0, ID='CPJH_OFOF', **kw):
    if L2 == 0.0:
        L2 = L1
    if I2 == 0.0:
        I2 = I1
    noLeft = 0
    OF = getThickness(D=D, OF=OF, Ever=1)
    if L1 <= 0.0 or (I1 == 0.2):
        L1 = 0.0
        I1 = 0.0
        noLeft = 1
    xD = D + (getThickness(D=D, OF=OF, Ever=None) * 2.0)
    noRight = 0
    if L2 <= 0.0 or (I2 == 0.2):
        L2 = 0.0
        I2 = 0.0
        noRight = 1
    o0 = (CPJH(s, D=D, L=(L - (L1 - I1)) - (L2 - I2), HH=HH, HL=HL, HT=HT, OF=OF)).translate((L1 - I1, 0, 0))
    oTMP = ((CYLINDER(s, R=(D - (D * 0.01)) / 2.0, H=D * 0.01, O=(D - ((D * 0.01) * 2.0)) / 2.0)).rotateY(90.0)).translate((L / 2.0, 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D, D2=0.0, L=L2, OF=OF, NOEXT=1).translate(((L - L2) + I2, 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0), (1, 0, 0))
