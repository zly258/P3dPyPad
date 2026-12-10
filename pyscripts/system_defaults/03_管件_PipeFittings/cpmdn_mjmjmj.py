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


@activate(Group="Support", TooltipShort="CPMDN_MJMJMJ", TooltipLong="CPMDN_MJMJMJ", LengthUnit="mm", Ports=1)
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
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(L3=LENGTH, TooltipShort="L3")
@param(I3=LENGTH, TooltipShort="I3")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDN_MJMJMJ(s, D1=114.3, D2=0.0, D3=60.3, L=500.0, LN=650.0, H1=200.0, H2=300.0, H3=100.0, R2=75.0, OF=-1.0, L1=35.0, I1=25.0, L2=35.0, I2=25.0, L3=25.0, I3=15.0, ID='CPMDN_MJMJMJ', **kw):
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
        if noRight:
            L3 = -2
        else:
            L3 = L2
    if L3 == -2 or (I3 == -2):
        L3 = 0.0
        I3 = 0.0
        s3 = 0.0
        noTap = True
    s3 = L3 - I3
    o0 = (CPMDN(s, D1=D1, D2=D2, D3=D3, L=L - s1, LN=(LN - s1) - s3, H1=H1, H2=H2 - s2, H3=H3 - s2, R2=R2, OF=OF)).translate((s1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        oL1 = CON_MJ(s, D1=D1, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=L2, OF=OF, NOEXT=1).rotateY(-90.0).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if (not noTap):
        oL3 = CON_MJ(s, D1=D3, D2=0.0, L=L3, OF=OF, NOEXT=1).translate((LN - s3, 0.0, (H2 - H1) - H3))
        oTMP.uniteWith(oL3)
        oL3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((LN, 0.0, (H2 - H1) - H3), (1.0, 0.0, 0.0), 0.0)
