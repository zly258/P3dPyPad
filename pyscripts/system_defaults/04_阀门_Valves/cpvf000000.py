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
from varmain.valvsub.cpvf000sub.cpvf000_util import *


@activate(Group="Support", TooltipShort="CPVF000000", TooltipLong="CPVF000000", LengthUnit="mm", Ports=1)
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
@param(D5=LENGTH, TooltipShort="D5")
@param(H5=LENGTH, TooltipShort="H5")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(ID=STRING, TooltipShort="组件标识")
def CPVF000000(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, D5=200.0, H5=0.0, A=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, B4=0.0, ID='CPVF000000', **kw):
    vC = CPVF000CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, D5=D5, H5=H5, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, A=A, OF=OF, L5=0.0, L6=0.0, L7=0.0, L8=0.0, I1=None, I2=None, I3=None, I4=None)
    R01 = vC[0] / 2.0
    R05 = R01 - getThickness(D=vC[0], OF=vC[36], Ever=1)
    R09 = vC[71] / 2.0
    R02 = vC[1] / 2.0
    R06 = R02 - getThickness(D=vC[1], OF=vC[36], Ever=1)
    R10 = vC[73] / 2.0
    R03 = vC[2] / 2.0
    R07 = R03 - getThickness(D=vC[2], OF=vC[36], Ever=1)
    R11 = vC[75] / 2.0
    R04 = vC[3] / 2.0
    R08 = R04 - getThickness(D=vC[3], OF=vC[36], Ever=1)
    R12 = vC[77] / 2.0
    L1 = vC[4]
    L2 = vC[5]
    L3 = vC[6]
    L4 = vC[7]
    oC1 = CON_CPV_Offset_Sub(s, R1=R01, DS=vC[30], L=L1, FR=vC[71], FB=vC[57], FW=vC[72], FA=vC[67], DR=R05).rotateY(180.0)
    oC2 = CON_CPV_Offset_Sub(s, R1=R02, DS=vC[30], L=L2, FR=vC[73], FB=vC[58], FW=vC[74], FA=vC[68], DR=R06).rotateY(vC[20])
    oC3 = CON_CPV_Offset_Sub(s, R1=R03, DS=vC[30], L=L3, FR=vC[75], FB=vC[59], FW=vC[76], FA=vC[69], DR=R07).translate((0.0, -vC[31], 0.0)).rotateY(vC[61])
    oC4 = CON_CPV_Offset_Sub(s, R1=R04, DS=vC[30], L=L4, FR=vC[77], FB=vC[60], FW=vC[78], FA=vC[70], DR=R08).translate((0.0, -vC[31], 0.0)).rotateY(vC[62])
    oC0 = CYLINDER(s, R=vC[54], H=vC[31], O=0.0).rotateX(90.0)
    oC0.uniteWith(oC1)
    oC1.erase()
    oC0.uniteWith(oC2)
    oC2.erase()
    oC0.uniteWith(oC3)
    oC3.erase()
    oC0.uniteWith(oC4)
    oC4.erase()
    if vC[36] > 0.0:
        oC5 = CPVF000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], H5=vC[31], OF=vC[36], A=vC[29])
        oC0.subtractFrom(oC5)
        oC5.erase()
    s.setPoint(vC[21], vC[22], vC[67])
    s.setPoint(vC[23], vC[24], vC[68])
    s.setPoint(vC[25], vC[26], vC[69])
    s.setPoint(vC[27], vC[28], vC[70])
