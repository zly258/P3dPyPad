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
from varmain.divsub.cnut6_001 import *
from varmain.flangesub.cpflo import *
from varmain.valvsub.cpv4i000sub.cpv4i000_util import *


@activate(Group="Support", TooltipShort="CPV4I000000", TooltipLong="CPV4I000000", LengthUnit="mm", Ports=1)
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
@param(D11=LENGTH, TooltipShort="D11")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(D14=LENGTH, TooltipShort="D14")
@param(L11=LENGTH, TooltipShort="L11")
@param(L12=LENGTH, TooltipShort="L12")
@param(L13=LENGTH, TooltipShort="L13")
@param(L14=LENGTH, TooltipShort="L14")
@param(OF=LENGTH, TooltipShort="OF")
@param(A=ANGLE, TooltipShort="A")
@param(xClose=LENGTH, TooltipShort="xClose")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(DR1=INT, TooltipShort="DR1")
@param(DR2=INT, TooltipShort="DR2")
@param(DR3=INT, TooltipShort="DR3")
@param(DR4=INT, TooltipShort="DR4")
@param(ID=STRING, TooltipShort="组件标识")
def CPV4I000000(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, D11=0.0, D12=0.0, D13=0.0, D14=0.0, L11=0.0, L12=0.0, L13=0.0, L14=0.0, OF=-1.0, A=0.0, xClose=0.0, B1=22.0, B2=0.0, B3=0.0, B4=0.0, DR1=-4, DR2=0, DR3=-1, DR4=-2, ID='CPV4I000000', **kw):
    vC = CPV4I000CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, D11=D11, D12=D12, D13=D13, D14=D14, L11=L11, L12=L12, L13=L13, L14=L14, DR1=DR1, DR2=DR2, DR3=DR3, DR4=DR4, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, OF=OF, A=A, L5=0.0, L6=0.0, L7=0.0, L8=0.0, I1=0.0, I2=0.0, I3=0.0, I4=0.0)
    R01 = vC[0] / 2.0
    R05 = R01 - getThickness(D=vC[0], OF=vC[35], Ever=1)
    R09 = vC[8] / 2.0
    R02 = vC[1] / 2.0
    R06 = R02 - getThickness(D=vC[1], OF=vC[35], Ever=1)
    R10 = vC[9] / 2.0
    R03 = vC[2] / 2.0
    R07 = R03 - getThickness(D=vC[2], OF=vC[35], Ever=1)
    R11 = vC[10] / 2.0
    R04 = vC[3] / 2.0
    R08 = R04 - getThickness(D=vC[3], OF=vC[35], Ever=1)
    R12 = vC[11] / 2.0
    L1 = vC[4]
    L2 = vC[5]
    L3 = vC[6]
    L4 = vC[7]
    oC1 = CYLINDER(s, R=R01, H=L1, O=0.0).rotateY(90.0).translate((-L1, 0.0, 0.0))
    oC2 = CYLINDER(s, R=R02, H=L2, O=0.0).rotateY(-90.0).translate((L2, 0.0, 0.0))
    oC3 = CYLINDER(s, R=R03, H=L3, O=0.0).rotateY(-90.0).translate((L3, 0.0, 0.0)).rotateZ(vC[20])
    oC4 = CYLINDER(s, R=R04, H=L4, O=0.0).rotateY(-90.0).translate((L4, 0.0, 0.0)).rotateZ(vC[57])
    oC5 = SPHERE(s, R=vC[30] / 2.0)
    oF1 = None
    oF2 = None
    oF3 = None
    oF4 = None
    if vC[53] > 0.0:
        oF1 = (((CPFLO(s, L=vC[53], D1=vC[108], D2=R05 * 2.0, W=vC[109])).rotateX(vC[104])).rotateZ(180.0)).translate((-(L1 - vC[53]), 0.0, 0.0))
    if vC[54] > 0.0:
        oF2 = ((CPFLO(s, L=vC[54], D1=vC[110], D2=R06 * 2.0, W=vC[111])).rotateX(vC[105])).translate((L2 - vC[54], 0.0, 0.0))
    if vC[55] > 0.0:
        oF3 = (((CPFLO(s, L=vC[55], D1=vC[112], D2=R07 * 2.0, W=vC[113])).rotateX(vC[106])).translate((L3 - vC[55], 0.0, 0.0))).rotateZ(vC[20])
    if vC[56] > 0.0:
        oF4 = (((CPFLO(s, L=vC[56], D1=vC[114], D2=R08 * 2.0, W=vC[115])).rotateX(vC[107])).translate((L4 - vC[56], 0.0, 0.0))).rotateZ(vC[57])
    oFL1 = None
    oFL2 = None
    oFL3 = None
    oFL4 = None
    if vC[70]:
        oFL1 = CYLINDER(s, R=vC[58] / 2.0, H=vC[63], O=R05)
        if vC[63] < vC[62]:
            sL = (vC[62] - vC[63]) / 2.0
            oFL11 = ((CONE(s, R1=vC[58] / 2.0, R2=R01, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL1.translate((0.0, 0.0, sL))
            oFL12 = (CONE(s, R1=vC[58] / 2.0, R2=R01, H=sL)).translate((0.0, 0.0, vC[62] - sL))
            oFL1.uniteWith(oFL11)
            oFL11.erase()
            oFL1.uniteWith(oFL12)
            oFL12.erase()
        oFL1.rotateY(-90.0).translate((-((L1 - vC[53]) - vC[62]), 0.0, 0.0))
    if vC[71]:
        oFL2 = CYLINDER(s, R=vC[59] / 2.0, H=vC[65], O=R06)
        if vC[65] < vC[64]:
            sL = (vC[64] - vC[65]) / 2.0
            oFL21 = ((CONE(s, R1=vC[59] / 2.0, R2=R02, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL2.translate((0.0, 0.0, sL))
            oFL22 = (CONE(s, R1=vC[59] / 2.0, R2=R02, H=sL)).translate((0.0, 0.0, vC[64] - sL))
            oFL2.uniteWith(oFL21)
            oFL21.erase()
            oFL2.uniteWith(oFL22)
            oFL22.erase()
        oFL2.rotateY(90.0).translate(((L2 - vC[54]) - vC[64], 0.0, 0.0))
    if vC[72]:
        oFL3 = CYLINDER(s, R=vC[60] / 2.0, H=vC[67], O=R07)
        if vC[67] < vC[66]:
            sL = (vC[66] - vC[67]) / 2.0
            oFL31 = ((CONE(s, R1=vC[60] / 2.0, R2=R03, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL3.translate((0.0, 0.0, sL))
            oFL32 = (CONE(s, R1=vC[60] / 2.0, R2=R03, H=sL)).translate((0.0, 0.0, vC[66] - sL))
            oFL3.uniteWith(oFL31)
            oFL31.erase()
            oFL3.uniteWith(oFL32)
            oFL32.erase()
        (oFL3.rotateY(90.0).translate(((L3 - vC[55]) - vC[66], 0.0, 0.0))).rotateZ(vC[20])
    if vC[73]:
        oFL4 = CYLINDER(s, R=vC[61] / 2.0, H=vC[69], O=R08)
        if vC[69] < vC[68]:
            sL = (vC[68] - vC[69]) / 2.0
            oFL41 = ((CONE(s, R1=vC[61] / 2.0, R2=R04, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL4.translate((0.0, 0.0, sL))
            oFL42 = (CONE(s, R1=vC[61] / 2.0, R2=R04, H=sL)).translate((0.0, 0.0, vC[68] - sL))
            oFL4.uniteWith(oFL41)
            oFL41.erase()
            oFL4.uniteWith(oFL42)
            oFL42.erase()
        (oFL4.rotateY(90.0).translate(((L4 - vC[56]) - vC[68], 0.0, 0.0))).rotateZ(vC[57])
    oG110 = None
    oG210 = None
    oG310 = None
    oG410 = None
    oG510 = None
    oG610 = None
    if vC[74]:
        oG110 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[86], IP2=vC[87], D11=vC[58], D12=vC[59], DF=vC[85], HF=vC[94], WF=vC[84], TF=vC[116], gType=1, xClose=xClose)
    if vC[75]:
        oG210 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[86], IP2=vC[88], D11=vC[58], D12=vC[60], DF=vC[85], HF=vC[95], WF=vC[84], TF=vC[116], gType=2, xClose=xClose)
    if vC[76]:
        oG310 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[87], IP2=vC[88], D11=vC[59], D12=vC[60], DF=vC[85], HF=vC[96], WF=vC[84], TF=vC[116], gType=3, dDown=vC[74] if vC[74] else (vC[75] if vC[75] else vC[79]), xClose=xClose)
    if vC[77]:
        oG410 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[86], IP2=vC[89], D11=vC[58], D12=vC[61], DF=vC[85], HF=vC[97], WF=vC[84], TF=vC[116], gType=4, xClose=xClose)
    if vC[78]:
        oG510 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[87], IP2=vC[89], D11=vC[59], D12=vC[61], DF=vC[85], HF=vC[98], WF=vC[84], TF=vC[116], gType=5, dDown=vC[74] if vC[74] else (vC[76] if vC[76] else (vC[77] if vC[77] else vC[79])), xClose=xClose)
    if vC[79]:
        oG610 = CPV4I000000_Sub003(s, A=vC[20], IP1=vC[88], IP2=vC[89], D11=vC[60], D12=vC[61], DF=vC[85], HF=vC[99], WF=vC[84], TF=vC[116], gType=6, xClose=xClose)
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    oC1.uniteWith(oC5)
    oC5.erase()
    if oFL1:
        oC1.uniteWith(oFL1)
        oFL1.erase()
    if oFL2:
        oC1.uniteWith(oFL2)
        oFL2.erase()
    if oFL3:
        oC1.uniteWith(oFL3)
        oFL3.erase()
    if oFL4:
        oC1.uniteWith(oFL4)
        oFL4.erase()
    if oG110:
        oC1.uniteWith(oG110)
        oG110.erase()
    if oG210:
        oC1.uniteWith(oG210)
        oG210.erase()
    if oG310:
        oC1.uniteWith(oG310)
        oG310.erase()
    if oG410:
        oC1.uniteWith(oG410)
        oG410.erase()
    if oG510:
        oC1.uniteWith(oG510)
        oG510.erase()
    if oG610:
        oC1.uniteWith(oG610)
        oG610.erase()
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
        oC7 = CPV4I000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], OF=vC[35], A=vC[20])
        oC1.subtractFrom(oC7)
        oC7.erase()
    s.setPoint(vC[21], vC[22], vC[104])
    s.setPoint(vC[23], vC[24], vC[105])
    s.setPoint(vC[25], vC[26], vC[106])
    s.setPoint(vC[27], vC[28], vC[107])
