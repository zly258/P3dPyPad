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
from varmain.valvsub.cpva003sub.cpva003000sub.cpva003000 import *
from varmain.valvsub.cpva003sub.cpva003_util import *


@activate(Group="Support", TooltipShort="CPVA003000_POFOF", TooltipLong="CPVA003000_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(HB=LENGTH, TooltipShort="HB")
@param(WB=LENGTH, TooltipShort="WB")
@param(LB=LENGTH, TooltipShort="LB")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVA003000_POFOF(s, D1=114.3, D2=0.0, L1=175.0, L2=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, HB=220.0, WB=240.0, LB=260.0, A=0.0, OF=-1.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, ID='CPVA003000_POFOF', **kw):
    vC = CPVA003CORRV(D1=D1, D2=D2, L1=L1, L2=L2, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, LB=LB, WB=WB, HB=HB, A=A, OF=OF, L3=None, L4=None, I1=I1, I2=I2)
    oV = CPVA003000(s, **{'D1': vC[0], 'D2': vC[1], 'L1': vC[8], 'L2': vC[9], 'LB': vC[33], 'WB': vC[34], 'HB': vC[35], 'H1': vC[4], 'H2': vC[5], 'B1': vC[29], 'B2': vC[30], 'W1': vC[38], 'W2': vC[39], 'A': vC[11], 'OF': vC[18]})
    s.setPoint(vC[12], vC[13], vC[40])
    s.setPoint(vC[14], vC[15], vC[41])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[16] == 0:
        HD1 = vC[19] + vC[18]
        if HD1 < vC[29]:
            HD1 = vC[29]
        oL3 = (((CYLINDER(s, R=(vC[0] / 2.0) - vC[18], H=HD1, O=0.0)).rotateY(90.0)).translate(((vC[2] - HD1) + vC[19], 0, 0))).rotateZ(vC[10])
        oTMP.subtractFrom(oL3)
        oL3.erase()
    if vC[17] == 0:
        HD2 = vC[20] + vC[18]
        if HD2 < vC[30]:
            HD2 = vC[30]
        oL4 = ((CYLINDER(s, R=(vC[1] / 2.0) - vC[18], H=HD2, O=0.0)).rotateX(90)).translate((0, -((vC[3] - HD2) + vC[20]), 0))
        oTMP.subtractFrom(oL4)
        oL4.erase()
    if vC[18] > 0.0:
        oC7 = CPVA003000_Drill(s, D1=vC[0], D2=vC[1], OF=vC[18], L1=vC[2], L2=vC[3], A=vC[10])
        oTMP.subtractFrom(oC7)
        oC7.erase()
        return
