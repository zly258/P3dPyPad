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
from varmain.valvsub.cpve000sub.cpve000_util import *


@activate(Group="Support", TooltipShort="CPVE000000", TooltipLong="CPVE000000", LengthUnit="mm", Ports=1)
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
@param(H5=LENGTH, TooltipShort="H5")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(ID=STRING, TooltipShort="组件标识")
def CPVE000000(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, D4=180.0, H4=0.0, H5=0.0, A1=0.0, A2=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, ID='CPVE000000', **kw):
    vC = CPVE000CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, D4=D4, H4=H4, H5=H5, A1=A1, A2=A2, OF=OF, L4=0.0, L5=0.0, L6=0.0, I1=None, I2=None, I3=None)
    R01 = vC[0] / 2.0
    R04 = R01 - getThickness(D=vC[0], OF=vC[28], Ever=1)
    R07 = vC[58] / 2.0
    R02 = vC[1] / 2.0
    R05 = R02 - getThickness(D=vC[1], OF=vC[28], Ever=1)
    R08 = vC[60] / 2.0
    R03 = vC[2] / 2.0
    R06 = R03 - getThickness(D=vC[2], OF=vC[28], Ever=1)
    R09 = vC[62] / 2.0
    L1 = vC[3]
    L2 = vC[4]
    L3 = vC[5]
    oC1 = CON_CPV_Offset_Sub(s, R1=R01, DS=vC[23], L=L1, FR=vC[58], FB=vC[45], FW=vC[59], FA=vC[55], DR=R04).rotateY(180.0)
    oC2 = CON_CPV_Offset_Sub(s, R1=R02, DS=vC[23], L=L2, FR=vC[60], FB=vC[46], FW=vC[61], FA=vC[56], DR=R05).translate((0.0, -vC[24], 0.0)).rotateY(vC[15])
    oC3 = CON_CPV_Offset_Sub(s, R1=R03, DS=vC[23], L=L3, FR=vC[62], FB=vC[47], FW=vC[63], FA=vC[57], DR=R06).translate((0.0, -vC[51], 0.0)).rotateY(vC[48])
    oC0 = CYLINDER(s, R=vC[42], H=vC[51], O=0.0).rotateX(90)
    oC0.uniteWith(oC1)
    oC1.erase()
    oC0.uniteWith(oC2)
    oC2.erase()
    oC0.uniteWith(oC3)
    oC3.erase()
    if vC[28] > 0.0:
        oC5 = CPVE000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], H4=vC[24], H5=vC[49], OF=vC[28], A1=vC[22], A2=vC[50])
        oC0.subtractFrom(oC5)
        oC5.erase()
    s.setPoint(vC[16], vC[17], vC[55])
    s.setPoint(vC[18], vC[19], vC[56])
    s.setPoint(vC[20], vC[21], vC[57])
