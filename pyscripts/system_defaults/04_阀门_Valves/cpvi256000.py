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
from varmain.valvsub.cpvi256sub.cpvi256_util import *


@activate(Group="Support", TooltipShort="CPVI256000", TooltipLong="CPVI256000", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI256000(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H11=220.0, H12=0.0, H21=160.0, H22=0.0, W1=0.0, W2=0.0, OF=-1.0, B1=22.0, B2=0.0, ID='CPVI256000', **kw):
    vC = CPVI256CORRV(D1=D1, D2=D2, L=L, LS=LS, H11=H11, H12=H12, H21=H21, H22=H22, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=0.0, L2=0.0, I1=None, I2=None)
    R1 = vC[37] / 2.0
    R2 = vC[39] / 2.0
    R3 = vC[0] / 2.0
    R4 = vC[1] / 2.0
    R5 = vC[28] / 2.0
    R6 = vC[29] / 2.0
    if vC[31] > 0.0:
        oF1 = (CPFLO(s, L=vC[31], D1=vC[37], D2=(R3 - vC[17]) * 2.0, W=vC[38])).rotateX(vC[35])
    else:
        oF1 = None
    if vC[32] > 0.0:
        oF2 = ((CPFLO(s, L=vC[32], D1=vC[39], D2=(R4 - vC[17]) * 2.0, W=vC[40])).rotateX(vC[36])).translate(((vC[3] + vC[4]) + vC[31], 0, 0))
    else:
        oF2 = None
    oC1 = CONE(s, R1=R5, R2=R6, H=vC[2], O=0.0).rotateY(90).translate((0, 0, 0))
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if vC[17] > 0.0:
        oC2 = CONE(s, R1=R3, R2=R4, H=vC[2], O=0.0).rotateY(90).translate((0, 0, 0))
        oC5 = CPVI256000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[3], L2=vC[4], H1=vC[37], H2=vC[39], OF=vC[17]).translate((vC[31], 0.0, 0.0))
        oC2.uniteWith(oC5)
        oC5.erase()
        oC1.subtractFrom(oC2)
        oC2.erase()
    s.setPoint(vC[11], vC[12], vC[35])
    s.setPoint(vC[13], vC[14], vC[36])
