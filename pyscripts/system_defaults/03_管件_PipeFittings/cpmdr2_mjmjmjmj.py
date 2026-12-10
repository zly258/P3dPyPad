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


@activate(Group="Support", TooltipShort="CPMDR2_MJMJMJMJ", TooltipLong="CPMDR2_MJMJMJMJ", LengthUnit="mm", Ports=1)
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
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(L3=LENGTH, TooltipShort="L3")
@param(I3=LENGTH, TooltipShort="I3")
@param(L4=LENGTH, TooltipShort="L4")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR2_MJMJMJMJ(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, H2=0.0, R2=75.0, OF=-1.0, L1=35.0, I1=25.0, L2=35.0, I2=25.0, L3=25.0, I3=15.0, L4=25.0, I4=15.0, ID='CPMDR2_MJMJMJMJ', **kw):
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
    if L3 == 0.0:
        if noLeft:
            L3 = -2
        else:
            L3 = L1
    if L3 == -2 or (I3 == -2):
        L3 = 0.0
        I3 = 0.0
        s3 = 0.0
        noVent1 = True
    s3 = L3 - I3
    if L4 == 0.0:
        if noRight:
            L4 = -2
        else:
            L4 = L2
    if L4 == -2 or (I4 == -2):
        L4 = 0.0
        I4 = 0.0
        s4 = 0.0
        noVent2 = True
    s4 = L4 - I4
    o0 = (CPMDR2(s, D1=D1, D2=D2, D3=D3, D4=D4, L=(L - s1) - s2, LL=LL - s1, LR=LR - s2, H=H, H1=H1 - s3, H2=H2 - s4, R2=R2, OF=OF)).translate((s1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    xL1 = o0.pointAt(2).x()
    xL2 = o0.pointAt(3).x()
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        oL1 = CON_MJ(s, D1=D1, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((s1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=L2, OF=OF, NOEXT=1).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if (not noVent1):
        oL3 = CON_MJ(s, D1=D3, D2=0.0, L=L3, OF=OF, NOEXT=1).rotateY(-90.0).translate((xL1, 0.0, H1 - s3))
        oTMP.uniteWith(oL3)
        oL3.erase()
    if (not noVent2):
        oL4 = CON_MJ(s, D1=D4, D2=0.0, L=L4, OF=OF, NOEXT=1).rotateY(-90.0).translate((xL2, 0.0, H2 - s4))
        oTMP.uniteWith(oL4)
        oL4.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((xL2, 0.0, H2), (0.0, 0.0, 1.0), 0.0)
