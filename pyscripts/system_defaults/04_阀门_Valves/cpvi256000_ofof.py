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
from varmain.valvsub.cpvi256sub.cpvi256_util import *
from varmain.valvsub.cpvi256sub.cpvi256000sub.cpvi256000 import *


@activate(Group="Support", TooltipShort="CPVI256000_OFOF", TooltipLong="CPVI256000_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(H11=LENGTH, TooltipShort="H11")
@param(H12=LENGTH, TooltipShort="H12")
@param(H21=LENGTH, TooltipShort="H21")
@param(H22=LENGTH, TooltipShort="H22")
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
def CPVI256000_OFOF(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H11=220.0, H12=0.0, H21=160.0, H22=0.0, W1=0.0, W2=0.0, OF=-1.0, L1=30.0, L2=0.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, ID='CPVI256000_OFOF', **kw):
    vC = CPVI256CORRV(D1=D1, D2=D2, L=L, LS=LS, H11=H11, H12=H12, H21=H21, H22=H22, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=L1, L2=L2, I1=I1, I2=I2)
    oV = (CPVI256000(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[9], H11=vC[5], H12=vC[6], H21=vC[28], H22=vC[29], B1=vC[31], B2=vC[32], W1=vC[33], W2=vC[34], OF=vC[17])).translate((vC[26], 0, 0))
    s.setPoint(vC[11], vC[12], vC[35])
    s.setPoint(vC[13], vC[14], vC[36])
    oTMP = ((CYLINDER(s, R=vC[0] * 0.01, H=vC[0] * 0.01, O=0.0)).rotateY(90.0)).translate((vC[3] + vC[31], 0.0, 0.0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        oL1 = CON_OF(s, D1=vC[0], D2=0.0, L=vC[7], OF=vC[17]).rotateY(180).translate((vC[26], 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if vC[16] == 0:
        oL2 = CON_OF(s, D1=vC[1], D2=0.0, L=vC[8], OF=vC[17]).translate((vC[2] - vC[27], 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    if vC[17] > 0.0:
        oC5 = CPVI256000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[3], L2=vC[4], H1=vC[5], H2=vC[6], OF=vC[17]).translate((vC[31], 0.0, 0.0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
