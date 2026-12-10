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
from varmain.valvsub.cpvii001sub.cpvii001000sub.cpvii001000 import *
from varmain.valvsub.cpvii001sub.cpvii001_util import *


@activate(Group="Support", TooltipShort="CPVII001000_POFOF", TooltipLong="CPVII001000_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(DS=LENGTH, TooltipShort="DS")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(A=ANGLE, TooltipShort="A")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(N=LENGTH, TooltipShort="N")
@param(XROT=ANGLE, TooltipShort="XROT")
@param(ID=STRING, TooltipShort="组件标识")
def CPVII001000_POFOF(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, DS=0.0, H=250.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, A=0.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, N=1, XROT=0.0, ID='CPVII001000_POFOF', **kw):
    vC = CPVII001CORRV(D1=D1, D2=D2, L=L, LS=LS, DS=DS, H=H, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, A=A, N=N, L1=None, L2=None, I1=I1, I2=I2)
    oV = (CPVII001000(s, D1=vC[0] + (vC[17] * 2.0), D2=vC[1] + (vC[17] * 2.0), L=vC[9] + vC[10], DS=vC[4], LS=vC[9], H=H, H1=vC[5], H2=vC[6], B1=vC[28], B2=vC[29], W1=vC[33], W2=vC[34], A=vC[30], N=N, OF=vC[17], XROT=XROT)).translate((vC[26], 0.0, 0.0))
    s.setPoint(vC[11], vC[12], vC[35])
    s.setPoint(vC[13], vC[14], vC[36])
    oTMP = ((CYLINDER(s, R=(vC[0] + 0.01) / 2.0, H=0.001, O=vC[0] / 2.0)).rotateY(90.0)).translate((vC[26] + vC[28], 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0 and H1 > D1:
        HD1 = vC[18] + vC[17]
        HI1 = vC[17]
        if HD1 < vC[28]:
            HD1 = vC[28]
            HI1 = 0.0
        oL1 = (((CYLINDER(s, R=vC[0] / 2.0, H=HD1, O=0.0)).rotateY(90.0)).rotateZ(180.0)).translate((HI1, 0.0, 0.0))
        oTMP.subtractFrom(oL1)
        oL1.erase()
    if vC[16] == 0 and H2 > D2:
        HD1 = vC[19] + vC[17]
        HI1 = vC[17]
        if HD1 < vC[29]:
            HD1 = vC[29]
            HI1 = 0.0
        oL2 = ((CYLINDER(s, R=vC[1] / 2.0, H=HD1, O=0.0)).rotateY(90)).translate((vC[2] - HI1, 0.0, 0.0))
        oTMP.subtractFrom(oL2)
        oL2.erase()
    if vC[17] > 0.0:
        oC5 = CPVII001000_Drill(s, D1=vC[0], D2=vC[1], L=vC[2], OF=vC[17])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
