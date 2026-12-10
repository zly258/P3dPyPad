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
from varmain.miscellaneoussub.cpmdsub.cpmdnsub.cpmdn import *


@activate(Group="Support", TooltipShort="CPMDN_POFOFOF", TooltipLong="CPMDN_POFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L=LENGTH, TooltipShort="L")
@param(LN=LENGTH, TooltipShort="LN")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDN_POFOFOF(s, D1=114.3, D2=0.0, D3=60.3, L=500.0, LN=650.0, H1=200.0, H2=300.0, H3=100.0, R2=75.0, OF=-1.0, I1=25.0, I2=25.0, I3=15.0, ID='CPMDN_POFOFOF', **kw):
    noLeft = False
    noRight = False
    noTap = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D2
    if H2 <= 0.0:
        H2 = H1
    if H3 <= 0.0:
        H3 = H2 / 3.0
    if I1 == -2:
        I1 = 0.0
        noLeft = True
    if I2 == 0.0:
        if noLeft:
            I2 = -2
        else:
            I2 = I1
    if I2 == -2:
        I2 = 0.0
        noRight = True
    if I3 == 0.0:
        if noRigth:
            I3 = -2
        else:
            I3 = I2
    if I3 == -2:
        I3 = 0.0
        noRight = True
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D3, OF=OF, Ever=1, mustCalc=True)
    xD1 = D1
    xD2 = D2
    xD3 = D3
    if (not noLeft):
        xD1 = D1 + (sF * 2.0)
    if (not noRight):
        xD2 = D2 + (sF * 2.0)
    if (not noTap):
        xD3 = D3 + (sF2 * 2.0)
    o0 = (CPMDN(s, D1=xD1, D2=xD2, D3=xD3, L=L + I1, LN=(LN + I1) + I3, H1=H1, H2=H2 + I2, H3=H3 + I2, R2=R2, OF=OF)).translate((-I1, 0, 0))
    oTMP = ((CYLINDER(s, R=xD1 / 2.0, H=0.001, O=(xD1 - 1.0) / 2.0)).rotateY(90)).translate((-I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((LN, 0.0, (H2 - H1) - H3), (1.0, 0.0, 0.0), 0.0)
