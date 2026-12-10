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
from varmain.couplingsub.cpjb import *
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPJB_OFF_", TooltipLong="CPJB_OFF_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(D23=LENGTH, TooltipShort="D23")
@param(W2=LENGTH, TooltipShort="W2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_OFF_(s, D1=114.3, D2=0.0, L=100.0, OF=-1.0, L1=35.0, I1=25.0, L2=44.0, B2=22.0, D22=220.0, D23=170.0, W2=0.0, ID='CPJB_OFF_', **kw):
    if D2 <= 0.0:
        D2 = D1
    noLeft = 0
    OF = getThickness(D=D1, OF=OF, Ever=1)
    if L1 == -2:
        L1 = 0.0
        I1 = 0.0
        noLeft = 1
    xD1 = D1 + (getThickness(D=D1, OF=OF, Ever=None) * 2.0)
    noRight = 0
    if areEqual(W2, 0.0):
        W2 = D22
    if L2 == -2:
        L2 = 0.0
        noRight = 1
    o0 = (CPJB(s, D1=D1, D2=D2, L=(L - (L1 - I1)) - L2, OF=OF)).translate((L1 - I1, 0, 0))
    oTMP = ((CYLINDER(s, R=xD1 / 2.0, H=0.001, O=(xD1 - 1.0) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if D22 < W2:
        WA2 = 90.0
    else:
        WA2 = 0.0
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D1, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=1, mustCalc=True)
        oL2 = CPFWO(s, L=L2, B=B2, D1=D22, D2=D2, D3=D23, W=W2).rotateZ(180).translate((L, 0, 0))
        oI2 = ((CYLINDER(s, R=D2 / 2.0, H=L2, O=DI2 / 2.0)).rotateY(90)).translate((L - L2, 0, 0))
        oI2.uniteWith(oL2)
        oL2.erase()
        oTMP.uniteWith(oI2)
        oI2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0), (1, 0, 0), WA2)
