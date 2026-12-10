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
from varmain.valvsub.cpvl000sub.cpvl000_util import *


@activate(Group="Support", TooltipShort="CPVL000000", TooltipLong="CPVL000000", LengthUnit="mm", Ports=1)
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
@param(D4=LENGTH, TooltipShort="D4")
@param(H4=LENGTH, TooltipShort="H4")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(ID=STRING, TooltipShort="组件标识")
def CPVL000000(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, D4=180.0, H4=0.0, A=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, ID='CPVL000000', **kw):
    vC = CPVL000CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, D4=D4, H4=H4, A=A, OF=OF, L4=0.0, L5=0.0, L6=0.0, I1=None, I2=None, I3=None)
    R01 = vC[0] / 2.0
    R04 = R01 - getThickness(D=vC[0], OF=vC[28], Ever=1)
    R07 = vC[55] / 2.0
    R02 = vC[1] / 2.0
    R05 = R02 - getThickness(D=vC[1], OF=vC[28], Ever=1)
    R08 = vC[57] / 2.0
    R03 = vC[2] / 2.0
    R06 = R03 - getThickness(D=vC[2], OF=vC[28], Ever=1)
    R09 = vC[59] / 2.0
    L1 = vC[3]
    L2 = vC[4]
    L3 = vC[5]
    oC1 = CON_CPV_Offset_Sub(s, R1=R01, DS=vC[23], L=L1, FR=vC[55], FB=vC[45], FW=vC[56], FA=vC[52], DR=R04).rotateY(180.0)
    oC2 = CON_CPV_Offset_Sub(s, R1=R02, DS=vC[23], L=L2, FR=vC[57], FB=vC[46], FW=vC[58], FA=vC[53], DR=R05).translate((0.0, -vC[24], 0.0)).rotateY(vC[15])
    oF3 = None
    if vC[47] > 0.0:
        oF3 = (((CPFLO(s, L=vC[47], D1=vC[59], D2=R06 * 2.0, W=vC[60])).rotateX(vC[54])).rotateZ(-90.0)).translate((0.0, -vC[24] - (L3 - vC[47]), 0.0))
    oC3 = CYLINDER(s, R=R03, H=L3, O=0.0).rotateX(270.0).translate((0.0, -vC[24] - L3, 0))
    oC0 = CYLINDER(s, R=vC[42], H=vC[24], O=0.0).rotateX(90.0)
    oC0.uniteWith(oC1)
    oC1.erase()
    oC0.uniteWith(oC2)
    oC2.erase()
    oC0.uniteWith(oC3)
    oC3.erase()
    if oF3:
        oC0.uniteWith(oF3)
        oF3.erase()
    if vC[28] > 0.0:
        oC5 = CPVL000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], H4=vC[24], OF=vC[28], A=vC[15])
        oC0.subtractFrom(oC5)
        oC5.erase()
    s.setPoint(vC[16], vC[17], vC[52])
    s.setPoint(vC[18], vC[19], vC[53])
    s.setPoint(vC[20], vC[21], vC[54])
