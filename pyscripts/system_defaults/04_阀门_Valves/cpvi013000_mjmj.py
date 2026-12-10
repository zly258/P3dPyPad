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
from varmain.valvsub.cpvi013sub.cpvi013_util import *
from varmain.valvsub.cpvi013sub.cpvi013000sub.cpvi013000 import *


@activate(Group="Support", TooltipShort="CPVI013000_MJMJ", TooltipLong="CPVI013000_MJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI013000_MJMJ(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, L1=30.0, L2=0.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, ID='CPVI013000_MJMJ', **kw):
    vC = CPVI013CORRV(D1=D1, D2=D2, L=L, LS=LS, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=L1, L2=L2, I1=I1, I2=I2)
    oV = (CPVI013000(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[9], H1=vC[5], H2=vC[6], B1=vC[30], B2=vC[31], W1=vC[32], W2=vC[33], OF=vC[17])).translate((vC[26], 0, 0))
    s.setPoint(vC[11], vC[12], vC[34])
    s.setPoint(vC[13], vC[14], vC[35])
    oTMP = ((CYLINDER(s, R=vC[0] * 0.01, H=vC[0] * 0.01, O=0.0)).rotateY(90.0)).translate((vC[3] + vC[30], 0.0, 0.0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        oL1 = CON_MJ(s, D1=vC[0], D2=0.0, L=vC[7], OF=vC[17]).rotateY(180).translate((vC[26], 0, 0))
        oX3 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[9] - vC[26], O=0.0)).rotateY(90.0)).translate((vC[26], 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
        oTMP.uniteWith(oX3)
        oX3.erase()
    if vC[16] == 0:
        oL2 = CON_MJ(s, D1=vC[1], D2=0.0, L=vC[8], OF=vC[17]).translate((vC[2] - vC[27], 0, 0))
        oX4 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[10] - vC[27], O=0.0)).rotateY(-90.0)).translate((vC[2] - vC[27], 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
        oTMP.uniteWith(oX4)
        oX4.erase()
    if vC[17] > 0.0:
        oC5 = CPVI013000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[3], L2=vC[4], H1=vC[5], H2=vC[6], OF=vC[17]).translate((vC[30], 0.0, 0.0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
