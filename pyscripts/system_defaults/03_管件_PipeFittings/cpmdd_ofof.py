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
from varmain.miscellaneoussub.cpmdsub.cpmddsub.cpmdd import *


@activate(Group="Support", TooltipShort="CPMDD_OFOF", TooltipLong="CPMDD_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H1=LENGTH, TooltipShort="H1")
@param(R2=LENGTH, TooltipShort="R2")
@param(E=LENGTH, TooltipShort="E")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDD_OFOF(s, D=114.3, L=500.0, H1=0.0, R2=150.0, E=0.0, OF=-1.0, L1=35.0, L2=35.0, I1=25.0, I2=25.0, ID='CPMDD_OFOF', **kw):
    noLeft = 0
    noRight = 0
    if H1 <= 0.0:
        H1 = L / 2.0
    H2 = L - H1
    if R2 <= 0.0:
        R2 = D * 1.5
    if E <= 0.0:
        E = D * 1.25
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
    o0 = (CPMDD(s, D=D, L=(L - (L1 - I1)) - (L2 - I2), H1=H1 - (L1 - I1), R2=R2, E=E, OF=OF)).translate((L1 - I1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = ((CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 1.0) / 2.0)).rotateY(90)).translate((L1 - I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        oL1 = CON_OF(s, D1=D, D2=0.0, L=L1, OF=OF, NOEXT=1).rotateY(180).translate((L1 - I1, 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D, D2=0.0, L=L2, OF=OF, NOEXT=1).rotateY(180).rotateZ(180.0).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, E), (1.0, 0.0, 0.0), 0.0)
