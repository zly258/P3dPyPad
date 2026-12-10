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
from varmain.flangesub.cpfbo import *
from varmain.valvsub.cpvi012sub.cpvi012_util import *


@activate(Group="Support", TooltipShort="CPVI012000", TooltipLong="CPVI012000", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(CONN=LENGTH, TooltipShort="CONN")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI012000(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, B1=22.0, B2=0.0, CONN=False, ID='CPVI012000', **kw):
    vC = CPVI012CORRV(D1=D1, D2=D2, L=L, LS=LS, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=0.0, L2=0.0, I1=None, I2=None)
    R1 = vC[36] / 2.0
    R2 = vC[38] / 2.0
    R3 = vC[0] / 2.0
    R4 = vC[1] / 2.0
    if vC[30] > 0.0:
        oF1 = CPFBO(s, L=vC[30], D=vC[36], W=vC[37]).rotateX(vC[34])
    else:
        oF1 = None
    if vC[31] > 0.0:
        oF2 = CPFBO(s, L=vC[31], D=vC[38], W=vC[39]).rotateX(vC[35]).translate(((vC[3] + vC[4]) + vC[30], 0, 0))
    else:
        oF2 = None
    R5 = vC[29] + vC[17]
    R6 = 0.0
    if CONN:
        R6 = R3
    R7 = 0.0
    if CONN:
        R7 = R4
    if (not oF1):
        oF1 = CPFBO(s, L=vC[42], D=vC[36], W=vC[37]).rotateX(vC[34])
    if (not oF2):
        oF2 = CPFBO(s, L=vC[42], D=vC[38], W=vC[39]).rotateX(vC[35]).translate(((vC[3] + vC[4]) + vC[42], 0, 0))
    oC1 = ((((CYLINDER(s, R=vC[42] / 2.0, H=vC[43], O=0.0)).rotateY(90.0)).rotateY(vC[45])).rotateZ(-vC[44])).translate(vC[46])
    oC2 = (SPHERE(s, R=vC[42] / 2.0)).translate(vC[46])
    oC3 = (SPHERE(s, R=vC[42] / 2.0)).translate(vC[47])
    oC4 = (SPHERE(s, R=vC[48] / 2.0)).translate((vC[3] + vC[30], 0.0, 0.0))
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if vC[17] > 0.0:
        oC5 = CPVI012000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[3], L2=vC[4], H1=vC[36], H2=vC[38], OF=vC[17]).translate((vC[30], 0.0, 0.0))
        oC1.subtractFrom(oC5)
        oC5.erase()
    s.setPoint(vC[11], vC[12], vC[34])
    s.setPoint(vC[13], vC[14], vC[35])
