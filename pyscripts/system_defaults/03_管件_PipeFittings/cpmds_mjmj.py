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
from varmain.miscellaneoussub.cpmdsub.cpmdssub.cpmds import *


@activate(Group="Support", TooltipShort="CPMDS_MJMJ", TooltipLong="CPMDS_MJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(SL=LENGTH, TooltipShort="SL")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(RHD=INT, TooltipShort="RHD")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDS_MJMJ(s, D=114.3, D2=0.0, L=500.0, SL=0.0, H1=200.0, H2=300.0, R2=75.0, OF=-1.0, RHD=1, L1=35.0, L2=35.0, I1=25.0, I2=25.0, ID='CPMDS_MJMJ', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if SL <= 0.0:
        SL = D2
    if H2 <= 0.0:
        H2 = H1
    if L1 == -2:
        L1 = 0.0
        I1 = 0.0
        noLeft = 1
    if L2 == 0.0:
        if noLeft == 1:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2:
        L2 = 0.0
        I2 = 0.0
        noRight = 1
    if RHD == 1:
        yP2 = SL
        yD2 = 1.0
        xR = -90.0
    else:
        yP2 = -SL
        yD2 = -1.0
        xR = 90.0
    o0 = (CPMDS(s, D=D, D2=D2, L=L - (L1 - I1), SL=SL - (L2 - I2), H1=H1, H2=H2, R2=R2, OF=OF, RHD=RHD)).translate((L1 - I1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 1.0) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        oL1 = CON_MJ(s, D1=D, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=L2, OF=OF, NOEXT=1).rotateY(-90.0).rotateX(xR).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, yP2, H2 - H1), (0.0, yD2, 0.0), 0.0)
