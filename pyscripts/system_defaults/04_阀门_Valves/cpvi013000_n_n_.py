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


@activate(Group="Support", TooltipShort="CPVI013000_N_N_", TooltipLong="CPVI013000_N_N_", LengthUnit="mm", Ports=1)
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
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI013000_N_N_(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, D31=-1.0, D32=0.0, L31=-1.0, L32=0.0, B1=0.0, B2=0.0, ID='CPVI013000_N_N_', **kw):
    vC = CPVI013CORRV(D1=D1, D2=D2, L=L, LS=LS, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L31=L31, L32=L32, D31=D31, D32=D32, I1=None, I2=None)
    oV = (CPVI013000(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[9], H1=vC[5], H2=vC[6], B1=vC[30], B2=vC[31], W1=vC[32], W2=vC[33], OF=vC[17])).translate(((vC[24] + vC[26]) - vC[20], 0, 0))
    s.setPoint(vC[11], vC[12], vC[34])
    s.setPoint(vC[13], vC[14], vC[35])
    oTMP = ((CYLINDER(s, R=vC[0] * 0.01, H=vC[0] * 0.01, O=0.0)).rotateY(90.0)).translate((vC[3] + vC[30], 0.0, 0.0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        oP3 = (CYLINDER(s, R=vC[0] / 2.0, H=vC[24], O=0.0)).rotateY(90.0)
        oL3 = (CYLINDER(s, R=vC[22] / 2.0, H=vC[20], O=vC[0] / 2.0)).rotateY(90.0)
        oX3 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[9] - vC[20], O=0.0)).rotateY(90.0)).translate((vC[24], 0, 0))
        oL3.uniteWith(oP3)
        oP3.erase()
        oTMP.uniteWith(oL3)
        oL3.erase()
        oTMP.uniteWith(oX3)
        oX3.erase()
    if vC[16] == 0:
        oP4 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[25], O=0.0)).rotateY(-90.0)).translate((((vC[3] + vC[4]) + vC[30]) + vC[31], 0, 0))
        oL4 = ((CYLINDER(s, R=vC[23] / 2.0, H=vC[21], O=vC[1] / 2.0)).rotateY(-90.0)).translate((((vC[3] + vC[4]) + vC[30]) + vC[31], 0, 0))
        oX4 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[10] - vC[21], O=0.0)).rotateY(90.0)).translate((vC[3] + vC[30], 0, 0))
        oL4.uniteWith(oP4)
        oP4.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
        oTMP.uniteWith(oX4)
        oX4.erase()
    if vC[17] > 0.0:
        oC5 = CPVI013000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[9], L2=vC[10], H1=vC[5], H2=vC[6], OF=vC[17]).translate((vC[24] + vC[26], 0.0, 0.0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
