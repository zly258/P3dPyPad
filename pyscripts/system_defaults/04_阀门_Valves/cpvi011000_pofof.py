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
from varmain.valvsub.cpvi011sub.cpvi011_util import *
from varmain.valvsub.cpvi011sub.cpvi011000sub.cpvi011000 import *


@activate(Group="Support", TooltipShort="CPVI011000_POFOF", TooltipLong="CPVI011000_POFOF", LengthUnit="mm", Ports=1)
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
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI011000_POFOF(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, ID='CPVI011000_POFOF', **kw):
    vC = CPVI011CORRV(D1=D1, D2=D2, L=L, LS=LS, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=None, L2=None, I1=I1, I2=I2)
    oV = (CPVI011000(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[9], H1=vC[5], H2=vC[6], B1=vC[30], B2=vC[31], W1=vC[32], W2=vC[33], OF=vC[17], CONN=False)).translate((vC[26], 0, 0))
    s.setPoint(vC[11], vC[12], vC[34])
    s.setPoint(vC[13], vC[14], vC[35])
    oTMP = ((CYLINDER(s, R=(vC[0] * 0.01) / 2.0, H=0.001, O=0.0)).rotateY(90.0)).translate((vC[9] / 2, 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0 and vC[17] > 0.0:
        HD1 = vC[18] + vC[17]
        if HD1 < vC[30]:
            HD1 = vC[30]
        oL1 = (((CYLINDER(s, R=(vC[0] / 2.0) + vC[17], H=HD1, O=0.0)).rotateY(90.0)).rotateZ(180.0)).translate((vC[17], 0, 0))
        oTMP.subtractFrom(oL1)
        oL1.erase()
    if vC[16] == 0 and vC[17] > 0.0:
        HD1 = vC[19] + vC[17]
        if HD1 < vC[31]:
            HD1 = vC[31]
        oL2 = ((CYLINDER(s, R=(vC[1] / 2.0) + vC[17], H=HD1, O=0.0)).rotateY(90)).translate((L - vC[17], 0, 0))
        oTMP.subtractFrom(oL2)
        oL2.erase()
    if vC[17] > 0.0:
        oC5 = (CPVI011000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[9] - vC[30], L2=vC[10] - vC[31], H1=vC[5], H2=vC[6], OF=vC[17])).translate((vC[26] + vC[30], 0.0, 0.0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
