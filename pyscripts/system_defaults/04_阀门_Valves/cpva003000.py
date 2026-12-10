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
from varmain.flangesub.cpflo import *
from varmain.valvsub.cpva003sub.cpva003_util import *


@activate(Group="Support", TooltipShort="CPVA003000", TooltipLong="CPVA003000", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVA003000(s, D1=114.3, D2=0.0, L1=175.0, L2=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, HB=220.0, WB=240.0, LB=260.0, A=0.0, OF=-1.0, B1=22.0, B2=0.0, ID='CPVA003000', **kw):
    vC = CPVA003CORRV(D1=D1, D2=D2, L1=L1, L2=L2, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, LB=LB, WB=WB, HB=HB, A=A, OF=OF, L3=0.0, L4=0.0, I1=None, I2=None)
    R1 = vC[42] / 2.0
    R2 = vC[44] / 2.0
    R3 = vC[0] / 2.0
    R5 = vC[1] / 2.0
    if vC[29] > 0.0:
        L1 = vC[2] - vC[29]
        R4 = vC[0] / 2.0
        R3 = R4 + vC[18]
        oF1 = (((CPFLO(s, L=vC[29], D1=vC[42], D2=(R4 - vC[18]) * 2.0, W=vC[43])).rotateX(vC[40])).translate((L1, 0, 0))).rotateZ(vC[10])
    else:
        L1 = vC[2]
        R3 = vC[0] / 2.0
        R4 = R3 - vC[18]
        oF1 = None
    if vC[30] > 0.0:
        L2 = vC[3] - vC[30]
        R6 = vC[1] / 2.0
        R5 = R6 + vC[18]
        oF2 = (((CPFLO(s, L=vC[30], D1=vC[44], D2=(R6 - vC[18]) * 2.0, W=vC[45])).rotateX(vC[41])).rotateZ(-90.0)).translate((0, -L2, 0))
    else:
        L2 = vC[3]
        R5 = vC[1] / 2.0
        R6 = R5 - vC[18]
        oF2 = None
    R7 = (R4 + R6) / 2.0
    oC1 = CONE(s, R1=R1, R2=R3, H=vC[36]).rotateY(-90).translate((L1, 0, 0)).rotateZ(vC[10])
    oC2 = CONE(s, R1=R2, R2=R5, H=vC[37]).rotateY(-90).translate((L2, 0, 0)).rotateZ(-90.0)
    oC3 = BOX(s, L=vC[34], W=vC[35], H=vC[33])
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if vC[18] > 0.0:
        oC7 = CPVA003000_Drill(s, D1=vC[0], D2=vC[1], OF=vC[18], L1=vC[2], L2=vC[3], A=vC[10])
        oC1.subtractFrom(oC7)
        oC7.erase()
    s.setPoint(vC[12], vC[13], vC[40])
    s.setPoint(vC[14], vC[15], vC[41])
