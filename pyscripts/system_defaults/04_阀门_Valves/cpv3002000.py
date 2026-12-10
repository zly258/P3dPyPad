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
from varmain.valvsub.cpv3002sub.cpv3002_util import *


@activate(Group="Support", TooltipShort="CPV3002000", TooltipLong="CPV3002000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(W3=LENGTH, TooltipShort="W3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(P=LENGTH, TooltipShort="P")
@param(ID=STRING, TooltipShort="组件标识")
def CPV3002000(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, A=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, P=0.0, ID='CPV3002000', **kw):
    vC = CPV3002CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, A=A, OF=OF, L4=0.0, L5=0.0, L6=0.0, I1=None, I2=None, I3=None)
    R1 = vC[44] / 2.0
    R2 = vC[46] / 2.0
    R3 = vC[48] / 2.0
    R4 = vC[0] / 2.0
    R5 = vC[1] / 2.0
    R6 = vC[2] / 2.0
    R7 = getInsideDiameter(D=vC[0], OF=vC[22], Ever=1) / 2.0
    R8 = getInsideDiameter(D=vC[1], OF=vC[22], Ever=1) / 2.0
    R9 = getInsideDiameter(D=vC[2], OF=vC[22], Ever=1) / 2.0
    R10 = ((R4 + R5) + R6) / 3.0
    R11 = ((R7 + R8) + R9) / 3.0
    L1 = vC[3]
    L2 = vC[4]
    L3 = vC[5]
    oF1 = None
    oF2 = None
    oF3 = None
    if vC[35] > 0.0:
        L1 = vC[3] - vC[35]
        oF1 = (((CPFLO(s, L=vC[35], D1=vC[44], D2=R7 * 2.0, W=vC[45])).rotateX(vC[41])).rotateZ(180.0)).translate((-(vC[12] - vC[35]), 0.0, 0.0))
    if vC[36] > 0.0:
        L2 = vC[4] - vC[36]
        oF2 = ((CPFLO(s, L=vC[36], D1=vC[46], D2=R8 * 2.0, W=vC[47])).rotateX(vC[42])).translate((vC[13] - vC[36], 0.0, 0.0))
    if vC[37] > 0.0:
        L3 = vC[5] - vC[37]
        oF3 = (((CPFLO(s, L=vC[37], D1=vC[48], D2=R9 * 2.0, W=vC[49])).rotateX(vC[43])).translate((vC[14] - vC[37], 0.0, 0.0))).rotateZ(vC[15])
    oC1 = CONE(s, R1=R1, R2=R10, H=L1).rotateY(-90).translate((L1, 0, 0)).rotateZ(180.0)
    oC2 = CONE(s, R1=R2, R2=R10, H=L2).rotateY(-90).translate((L2, 0, 0))
    oC3 = CONE(s, R1=R3, R2=R10, H=L3).rotateY(-90).translate((L3, 0, 0)).rotateZ(vC[15])
    oC4 = SPHERE(s, R=R10)
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC2.uniteWith(oF2)
        oF2.erase()
    if oF3:
        oC3.uniteWith(oF3)
        oF3.erase()
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    if vC[22] > 0.0:
        oC5 = CPV3002000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], OF=vC[22], A=vC[15])
        oC1.subtractFrom(oC5)
        oC5.erase()
    s.setPoint((-vC[3], 0.0, 0.0), (-1.0, 0.0, 0.0), vC[41])
    s.setPoint((vC[4], 0.0, 0.0), (1.0, 0.0, 0.0), vC[42])
    s.setPoint(vC[16], vC[17], vC[43])
