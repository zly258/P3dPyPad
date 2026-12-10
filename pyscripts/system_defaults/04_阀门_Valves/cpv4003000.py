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
from varmain.valvsub.cpv4003sub.cpv4003_util import *


@activate(Group="Support", TooltipShort="CPV4003000", TooltipLong="CPV4003000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(H4=LENGTH, TooltipShort="H4")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(W3=LENGTH, TooltipShort="W3")
@param(W4=LENGTH, TooltipShort="W4")
@param(HB=LENGTH, TooltipShort="HB")
@param(WB=LENGTH, TooltipShort="WB")
@param(LB=LENGTH, TooltipShort="LB")
@param(LO3=LENGTH, TooltipShort="LO3")
@param(LO4=LENGTH, TooltipShort="LO4")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(ID=STRING, TooltipShort="组件标识")
def CPV4003000(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, HB=220.0, WB=240.0, LB=260.0, LO3=0.0, LO4=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, B4=0.0, ID='CPV4003000', **kw):
    vC = CPV4003CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, HB=HB, WB=WB, LB=LB, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, LO3=LO3, LO4=LO4, OF=OF, L5=0.0, L6=0.0, L7=0.0, L8=0.0, I1=None, I2=None, I3=None, I4=None)
    R01 = vC[0] / 2.0
    R05 = R01 - getThickness(D=vC[0], OF=vC[35], Ever=1)
    R09 = vC[73] / 2.0
    R02 = vC[1] / 2.0
    R06 = R02 - getThickness(D=vC[1], OF=vC[35], Ever=1)
    R10 = vC[75] / 2.0
    R03 = vC[2] / 2.0
    R07 = R03 - getThickness(D=vC[2], OF=vC[35], Ever=1)
    R11 = vC[77] / 2.0
    R04 = vC[3] / 2.0
    R08 = R04 - getThickness(D=vC[3], OF=vC[35], Ever=1)
    R12 = vC[79] / 2.0
    L1 = vC[4]
    L2 = vC[5]
    L3 = vC[6]
    L4 = vC[7]
    oF1 = None
    oF2 = None
    oF3 = None
    oF4 = None
    if vC[53] > 0.0:
        oF1 = (((CPFLO(s, L=vC[53], D1=vC[73], D2=R05 * 2.0, W=vC[74])).rotateX(vC[69])).rotateZ(180.0)).translate((-(L1 - vC[53]), 0.0, 0.0))
    if vC[54] > 0.0:
        oF2 = ((CPFLO(s, L=vC[54], D1=vC[75], D2=R06 * 2.0, W=vC[76])).rotateX(vC[70])).translate((L2 - vC[54], 0.0, 0.0))
    if vC[55] > 0.0:
        oF3 = ((((CPFLO(s, L=vC[55], D1=vC[77], D2=R07 * 2.0, W=vC[78])).rotateX(vC[71])).translate((L3 - vC[55], 0.0, 0.0))).rotateZ(vC[20])).translate((-vC[59], 0.0, 0.0))
    if vC[56] > 0.0:
        oF4 = ((((CPFLO(s, L=vC[56], D1=vC[79], D2=R08 * 2.0, W=vC[80])).rotateX(vC[72])).translate((L4 - vC[56], 0.0, 0.0))).rotateZ(vC[57])).translate((vC[60], 0.0, 0.0))
    oC1 = BOX(s, L=vC[52], W=vC[30], H=vC[58])
    oC2 = (CONE(s, R1=R09, R2=R01, H=vC[61]).rotateY(-90.0).translate((L1 - vC[53], 0.0, 0.0))).rotateZ(180.0)
    oC3 = CONE(s, R1=R10, R2=R02, H=vC[62]).rotateY(-90.0).translate((L2 - vC[54], 0.0, 0.0))
    oC4 = ((CONE(s, R1=R11, R2=R03, H=vC[63]).rotateY(-90.0).translate((L3 - vC[55], 0.0, 0.0))).rotateZ(vC[20])).translate((-vC[59], 0.0, 0.0))
    oC5 = ((CONE(s, R1=R12, R2=R04, H=vC[64]).rotateY(-90.0).translate((L4 - vC[56], 0.0, 0.0))).rotateZ(vC[57])).translate((vC[60], 0.0, 0.0))
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    oC1.uniteWith(oC5)
    oC5.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if oF3:
        oC1.uniteWith(oF3)
        oF3.erase()
    if oF4:
        oC1.uniteWith(oF4)
        oF4.erase()
    if vC[35] > 0.0:
        oC7 = CPV4003000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], OF=vC[35], LO3=vC[59], LO4=vC[60], A=vC[20])
        oC1.subtractFrom(oC7)
        oC7.erase()
    s.setPoint(vC[21], vC[22], vC[69])
    s.setPoint(vC[23], vC[24], vC[70])
    s.setPoint(vC[25], vC[26], vC[71])
    s.setPoint(vC[27], vC[28], vC[72])
