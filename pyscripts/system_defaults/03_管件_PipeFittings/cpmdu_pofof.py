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
from varmain.miscellaneoussub.cpmdsub.cpmdusub.cpmdu import *


@activate(Group="Support", TooltipShort="CPMDU_POFOF", TooltipLong="CPMDU_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDU_POFOF(s, D=114.3, D2=0.0, L=500.0, H1=200.0, H2=300.0, R2=75.0, OF=-1.0, I1=25.0, I2=25.0, ID='CPMDU_POFOF', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if H2 <= 0.0:
        H2 = H1
    if I1 == -2:
        I1 = 0.0
        noLeft = 1
    if I2 == 0.0:
        if noLeft == 1:
            I2 = -2
        else:
            I2 = I1
    if I2 == -2:
        I2 = 0.0
        noRight = 1
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    xD = D + (sF * 2.0)
    xD2 = D2 + (sF * 2.0)
    o0 = (CPMDU(s, D=xD, D2=xD2, L=L + I1, H1=H1, H2=H2 + I2, R2=R2, OF=OF)).translate((-I1, 0, 0))
    oTMP = ((CYLINDER(s, R=xD / 2.0, H=0.001, O=(xD - 1.0) / 2.0)).rotateY(90)).translate((-I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), 0.0)
