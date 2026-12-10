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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *
from varmain.miscellaneoussub.cpmdsub.cpmdrsub.cpmdr import *


@activate(Group="Support", TooltipShort="CPMDR_OFOF", TooltipLong="CPMDR_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR_OFOF(s, D=114.3, D2=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, R2=75.0, OF=-1.0, L1=35.0, I1=25.0, L2=35.0, I2=25.0, ID='CPMDR_OFOF', **kw):
    noLeft = False
    noRight = False
    if D2 <= 0.0:
        D2 = D
    if R2 <= 0.0:
        R2 = (H / 2.0) - (D * 0.0001)
    if (L - (R2 * 4.0)) < 0.0:
        R2 = (L / 4.0) - (D * 0.0001)
    if LL <= 0.0:
        LL = (L - (R2 * 2.0)) / 2.0
    if LR <= 0.0:
        LR = LL
    if L1 == -2 or (I1 == -2):
        L1 = 0.0
        I1 = 0.0
        s1 = 0.0
        noLeft = True
    s1 = L1 - I1
    if L2 == 0.0:
        if noLeft:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2 or (I2 == -2):
        L2 = 0.0
        I2 = 0.0
        s2 = 0.0
        noRight = True
    s2 = L2 - I2
    o0 = (CPMDR(s, D=D, D2=D2, L=(L - s1) - s2, LL=LL - s1, LR=LR - s2, H=H, R2=R2, OF=OF)).translate((s1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 1.0) / 2.0)).rotateY(90)).translate((s1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((s1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        oL2 = CON_OF(s, D1=D2, D2=0.0, L=L2, OF=OF, NOEXT=1).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
