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


@activate(Group="Support", TooltipShort="CPMDR_POFOF", TooltipLong="CPMDR_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR_POFOF(s, D=114.3, D2=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, R2=75.0, OF=-1.0, I1=25.0, I2=25.0, ID='CPMDR_POFOF', **kw):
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
    if I1 == -2:
        I1 = 0.0
        s1 = 0.0
        noLeft = True
    else:
        s1 = I1
    if I2 == 0.0:
        if noLeft:
            I2 = -2
        else:
            I2 = I1
    if I2 == -2:
        I2 = 0.0
        s2 = 0.0
        noRight = True
    else:
        s2 = I2
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    xD = D + (sF * 2.0)
    xD2 = D2 + (sF * 2.0)
    o0 = (CPMDR(s, D=xD, D2=xD2, L=(L + s1) + s2, LL=LL + s1, LR=LR + s2, H=H, R2=R2, OF=OF)).translate((-s1, 0, 0))
    oTMP = ((CYLINDER(s, R=xD / 2.0, H=0.001, O=(xD - 1.0) / 2.0)).rotateY(90)).translate((-s1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
