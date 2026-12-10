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
from varmain.miscellaneoussub.cpmdsub.cpmdr2sub.cpmdr2 import *


@activate(Group="Support", TooltipShort="CPMDR2_POFOFOFOF", TooltipLong="CPMDR2_POFOFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR2_POFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, H2=0.0, R2=75.0, OF=-1.0, I1=25.0, I2=25.0, I3=15.0, I4=15.0, ID='CPMDR2_POFOFOFOF', **kw):
    noLeft = False
    noRight = False
    noVent1 = False
    noVent2 = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D1
    if D4 <= 0.0:
        D4 = D2
    if H1 <= 0.0:
        H1 = H / 2.0
    if H2 <= 0.0:
        H2 = H1
    if R2 <= 0.0:
        R2 = (H / 2.0) - (D1 * 0.0001)
    if (L - (R2 * 4.0)) < 0.0:
        R2 = (L / 4.0) - (D1 * 0.0001)
    if LL <= 0.0:
        LL = (L - (R2 * 2.0)) / 2.0
    if LL <= R2:
        LL = R2 + (D1 * 0.0001)
    if LR <= 0.0:
        LR = LL
    if LR <= R2:
        LR = R2 + (D1 * 0.0001)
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
        if noLeft:
            I3 = -2
        else:
            I3 = I1
    if I3 == -2:
        I3 = 0.0
        noVent1 = True
    if I4 == 0.0:
        if noRigth:
            I4 = -2
        else:
            I4 = I2
    if I4 == -2:
        I4 = 0.0
        noVent2 = True
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF3 = getThickness(D=D3, OF=OF, Ever=1, mustCalc=True)
    sF4 = getThickness(D=D4, OF=OF, Ever=1, mustCalc=True)
    xD1 = D1
    xD2 = D2
    xD3 = D3
    xD4 = D4
    if (not noLeft):
        xD1 = D1 + (sF * 2.0)
    if (not noRight):
        xD2 = D2 + (sF * 2.0)
    if (not noVent1):
        xD3 = D3 + (sF3 * 2.0)
    if (not noVent2):
        xD4 = D4 + (sF4 * 2.0)
    o0 = (CPMDR2(s, D1=xD1, D2=xD2, D3=xD3, D4=xD4, L=(L + I1) + I2, LL=LL + I1, LR=LR + I2, H=H, H1=H1 + I3, H2=H2 + I4, R2=R2, OF=OF)).translate((-I1, 0, 0))
    xL1 = o0.pointAt(2).x()
    xL2 = o0.pointAt(3).x()
    oTMP = ((CYLINDER(s, R=xD1 / 2.0, H=0.001, O=(xD1 - 1.0) / 2.0)).rotateY(90)).translate((-I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((xL2, 0.0, H2), (0.0, 0.0, 1.0), 0.0)
