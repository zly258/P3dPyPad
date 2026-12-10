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
from varmain.valvsub.cpv3i000sub.cpv3i000_util import *


@activate(Group="Support", TooltipShort="CPV3I000000", TooltipLong="CPV3I000000", LengthUnit="mm", Ports=1)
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
@param(D11=LENGTH, TooltipShort="D11")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(L11=LENGTH, TooltipShort="L11")
@param(L12=LENGTH, TooltipShort="L12")
@param(L13=LENGTH, TooltipShort="L13")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(DR1=INT, TooltipShort="DR1")
@param(DR2=INT, TooltipShort="DR2")
@param(DR3=INT, TooltipShort="DR3")
@param(ID=STRING, TooltipShort="组件标识")
def CPV3I000000(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, D11=0.0, D12=0.0, D13=0.0, L11=0.0, L12=0.0, L13=0.0, A=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, DR1=0, DR2=0, DR3=0, ID='CPV3I000000', **kw):
    vC = CPV3I000CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, D11=D11, D12=D12, D13=D13, L11=L11, L12=L12, L13=L13, DR1=DR1, DR2=DR2, DR3=DR3, A=A, OF=OF, L4=0.0, L5=0.0, L6=0.0, I1=0.0, I2=0.0, I3=0.0)
    R01 = vC[0] / 2.0
    R04 = R01 - getThickness(D=vC[0], OF=vC[23], Ever=1)
    R07 = vC[71] / 2.0
    R02 = vC[1] / 2.0
    R05 = R02 - getThickness(D=vC[1], OF=vC[23], Ever=1)
    R08 = vC[73] / 2.0
    R03 = vC[2] / 2.0
    R06 = R03 - getThickness(D=vC[2], OF=vC[23], Ever=1)
    R09 = vC[75] / 2.0
    L1 = vC[3]
    L2 = vC[4]
    L3 = vC[5]
    oC1 = CYLINDER(s, R=R01, H=L1, O=0.0).rotateY(90.0).translate((-L1, 0.0, 0.0))
    oC2 = CYLINDER(s, R=R02, H=L2, O=0.0).rotateY(-90.0).translate((L2, 0.0, 0.0))
    oC3 = CYLINDER(s, R=R03, H=L3, O=0.0).rotateY(-90.0).translate((L3, 0.0, 0.0)).rotateZ(vC[15])
    oC4 = SPHERE(s, R=vC[19] / 2.0)
    oF1 = None
    oF2 = None
    oF3 = None
    if vC[62] > 0.0:
        oF1 = (((CPFLO(s, L=vC[62], D1=vC[71], D2=R04 * 2.0, W=vC[72])).rotateX(vC[68])).rotateZ(180.0)).translate((-(L1 - vC[62]), 0.0, 0.0))
    if vC[63] > 0.0:
        oF2 = ((CPFLO(s, L=vC[63], D1=vC[73], D2=R05 * 2.0, W=vC[74])).rotateX(vC[69])).translate((L2 - vC[63], 0.0, 0.0))
    if vC[64] > 0.0:
        oF3 = (((CPFLO(s, L=vC[64], D1=vC[75], D2=R06 * 2.0, W=vC[76])).rotateX(vC[70])).translate((L3 - vC[64], 0.0, 0.0))).rotateZ(vC[15])
    oFL1 = None
    oFL2 = None
    oFL3 = None
    if vC[45]:
        oFL1 = CYLINDER(s, R=vC[36] / 2.0, H=vC[40], O=R04)
        if vC[40] < vC[39]:
            sL = (vC[39] - vC[40]) / 2.0
            oFL11 = ((CONE(s, R1=vC[36] / 2.0, R2=R01, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL1.translate((0.0, 0.0, sL))
            oFL12 = (CONE(s, R1=vC[36] / 2.0, R2=R01, H=sL)).translate((0.0, 0.0, vC[39] - sL))
            oFL1.uniteWith(oFL11)
            oFL11.erase()
            oFL1.uniteWith(oFL12)
            oFL12.erase()
        oFL1.rotateY(-90.0).translate((-((L1 - vC[62]) - vC[39]), 0.0, 0.0))
    if vC[46]:
        oFL2 = CYLINDER(s, R=vC[37] / 2.0, H=vC[42], O=R05)
        if vC[42] < vC[41]:
            sL = (vC[41] - vC[42]) / 2.0
            oFL21 = ((CONE(s, R1=vC[37] / 2.0, R2=R02, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL2.translate((0.0, 0.0, sL))
            oFL22 = (CONE(s, R1=vC[37] / 2.0, R2=R02, H=sL)).translate((0.0, 0.0, vC[41] - sL))
            oFL2.uniteWith(oFL21)
            oFL21.erase()
            oFL2.uniteWith(oFL22)
            oFL22.erase()
        oFL2.rotateY(90.0).translate(((L2 - vC[63]) - vC[41], 0.0, 0.0))
    if vC[47]:
        oFL3 = CYLINDER(s, R=vC[38] / 2.0, H=vC[44], O=R06)
        if vC[44] < vC[43]:
            sL = (vC[43] - vC[44]) / 2.0
            oFL31 = ((CONE(s, R1=vC[38] / 2.0, R2=R03, H=sL)).rotateY(180.0)).translate((0.0, 0.0, sL))
            oFL3.translate((0.0, 0.0, sL))
            oFL32 = (CONE(s, R1=vC[38] / 2.0, R2=R03, H=sL)).translate((0.0, 0.0, vC[43] - sL))
            oFL3.uniteWith(oFL31)
            oFL31.erase()
            oFL3.uniteWith(oFL32)
            oFL32.erase()
        (oFL3.rotateY(90.0).translate(((L3 - vC[64]) - vC[43], 0.0, 0.0))).rotateZ(vC[15])
    oG110 = None
    oG210 = None
    oG310 = None
    if vC[48]:
        if vC[36] >= vC[37]:
            xL0 = vC[36] / 2.0
        else:
            xL0 = vC[37] / 2.0
        xL1 = sin(asRadiants(45.0)) * xL0
        xL2 = (abs(vC[56].x()) + abs(vC[57].x())) - (xL1 * 2.0)
        oG110 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[51], O=0.0)).translate(vC[56])
        oG111 = CPV3I000000_Sub001(s, W=vC[54], L=xL0, H=vC[77]).rotateZ(135.0).translate(vC[56]).translate((0.0, 0.0, vC[51]))
        oG120 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[51], O=0.0)).translate(vC[57])
        oG121 = (((CPV3I000000_Sub001(s, W=vC[54], L=vC[37] / 2.0, H=vC[77])).rotateZ(135.0)).translate(vC[57])).translate((0.0, 0.0, vC[51]))
        oG131 = CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(0.0).translate(vC[56]).translate((-xL1, xL1, vC[51] + vC[77]))
        if xL2 > 0.0:
            oG132 = (((CYLINDER(s, R=vC[55] / 2.0, H=xL2, O=0.0)).rotateY(90.0)).translate(vC[56])).translate((0.0, xL1, vC[51] + (vC[77] * 1.5)))
        else:
            oG132 = None
        oG133 = CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(180.0).translate(vC[57]).translate((-xL1, xL1, vC[51] + vC[77]))
        oG110.uniteWith(oG111)
        oG111.erase()
        oG110.uniteWith(oG120)
        oG120.erase()
        oG110.uniteWith(oG121)
        oG121.erase()
        oG110.uniteWith(oG131)
        oG131.erase()
        if oG132:
            oG110.uniteWith(oG132)
            oG132.erase()
        oG110.uniteWith(oG133)
        oG133.erase()
    if vC[49]:
        if vC[15] >= 270 or (vC[15] <= 90.0):
            xxA = abs(vC[56].x()) + abs(vC[58].x())
        xxA = abs(vC[56].x()) - abs(vC[58].x())
        xxB = abs(vC[58].y())
        xxV = mVector(xxA, xxB, 0.0)
        if vC[36] >= vC[38]:
            xL0 = vC[36] / 2.0
        else:
            xL0 = vC[38] / 2.0
        xL1 = sin(asRadiants(45.0)) * xL0
        if vC[15] < 180.0:
            xA1 = 90.0 + asDegrees(xxV.theta())
        else:
            xA1 = 90.0 - asDegrees(xxV.theta())
        xL2 = xxV.length()
        xL2 = xL2 - (xL1 * 2.0)
        if vC[15] < 180:
            zRot = 270.0
            xL3 = -xL0
        else:
            zRot = 90.0
            xL3 = xL0
        oG210 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[52], O=0.0)).translate(vC[56])
        oG211 = CPV3I000000_Sub001(s, W=vC[54], L=xL0, H=vC[77]).rotateZ(zRot).translate(vC[56]).translate((0.0, 0.0, vC[52]))
        oG220 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[52], O=0.0)).translate(vC[58])
        oG221 = (((CPV3I000000_Sub001(s, W=vC[54], L=vC[38] / 2.0, H=vC[77])).rotateZ(zRot)).translate(vC[58])).translate((0.0, 0.0, vC[52]))
        oG231 = ((CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(270.0 + xA1)).translate(vC[56])).translate((0.0, xL3, vC[52] + vC[77]))
        if xL2 > 0.0:
            oG232 = (((((CYLINDER(s, R=vC[55] / 2.0, H=xL2, O=0.0)).rotateY(90.0)).translate((xL1, 0.0, 0.0))).rotateZ(270.0 + xA1)).translate(vC[56])).translate((0.0, xL3, vC[52] + (vC[77] * 1.5)))
        else:
            oG232 = None
        oG233 = ((CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(90.0 + xA1)).translate(vC[58])).translate((0.0, xL3, vC[52] + vC[77]))
        oG210.uniteWith(oG211)
        oG211.erase()
        oG210.uniteWith(oG220)
        oG220.erase()
        oG210.uniteWith(oG221)
        oG221.erase()
        oG210.uniteWith(oG231)
        oG231.erase()
        if oG232:
            oG210.uniteWith(oG232)
            oG232.erase()
        oG210.uniteWith(oG233)
        oG233.erase()
    if vC[50]:
        if vC[15] >= 270 or (vC[15] <= 90.0):
            xxA = abs(vC[57].x()) - abs(vC[58].x())
        xxA = abs(vC[57].x()) + abs(vC[58].x())
        xxB = abs(vC[58].y())
        xxV = mVector(xxA, xxB, 0.0)
        if vC[37] >= vC[38]:
            xL0 = vC[37] / 2.0
        else:
            xL0 = vC[38] / 2.0
        xL1 = sin(asRadiants(45.0)) * xL0
        if vC[15] < 180.0:
            xA1 = 90.0 + asDegrees(xxV.theta())
        else:
            xA1 = 90.0 - asDegrees(xxV.theta())
        xL2 = xxV.length()
        if vC[15] < 180:
            zRot = 270.0
            xL3 = -xL0
        else:
            zRot = 90.0
            xL3 = xL0
        xL2 = xL2 - (xL1 * 2.0)
        oG310 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[53], O=0.0)).translate(vC[57])
        oG311 = CPV3I000000_Sub001(s, W=vC[54], L=xL0, H=vC[77]).rotateZ(zRot).translate(vC[57]).translate((0.0, 0.0, vC[53]))
        oG320 = (CYLINDER(s, R=vC[55] / 2.0, H=vC[53], O=0.0)).translate(vC[58])
        oG321 = (((CPV3I000000_Sub001(s, W=vC[54], L=vC[38] / 2.0, H=vC[77])).rotateZ(zRot)).translate(vC[58])).translate((0.0, 0.0, vC[53]))
        oG331 = ((CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(270.0 - xA1)).translate(vC[57])).translate((0.0, xL3, vC[53] + vC[77]))
        if xL2 > 0.0:
            oG332 = (((((CYLINDER(s, R=vC[55] / 2.0, H=xL2, O=0.0)).rotateY(-90.0)).translate((-xL1, 0.0, 0.0))).rotateZ(90.0 - xA1)).translate(vC[57])).translate((0.0, xL3, vC[53] + (vC[77] * 1.5)))
        else:
            oG332 = None
        oG333 = ((CPV3I000000_Sub002(s, W=vC[54], L=xL1, H=vC[77], D=vC[55]).rotateZ(90.0 - xA1)).translate(vC[58])).translate((0.0, xL3, vC[53] + vC[77]))
        oG310.uniteWith(oG311)
        oG311.erase()
        oG310.uniteWith(oG320)
        oG320.erase()
        oG310.uniteWith(oG321)
        oG321.erase()
        oG310.uniteWith(oG331)
        oG331.erase()
        if oG332:
            oG310.uniteWith(oG332)
            oG332.erase()
        oG310.uniteWith(oG333)
        oG333.erase()
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    if oFL1:
        oC1.uniteWith(oFL1)
        oFL1.erase()
    if oFL2:
        oC1.uniteWith(oFL2)
        oFL2.erase()
    if oFL3:
        oC1.uniteWith(oFL3)
        oFL3.erase()
    if oG110:
        oC1.uniteWith(oG110)
        oG110.erase()
    if oG210:
        oC1.uniteWith(oG210)
        oG210.erase()
    if oG310:
        oC1.uniteWith(oG310)
        oG310.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if oF3:
        oC1.uniteWith(oF3)
        oF3.erase()
    if vC[23] > 0.0:
        oC5 = CPV3I000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], OF=vC[23], A=vC[15])
        oC1.subtractFrom(oC5)
        oC5.erase()
    s.setPoint((-vC[3], 0.0, 0.0), (-1.0, 0.0, 0.0), vC[68])
    s.setPoint((vC[4], 0.0, 0.0), (1.0, 0.0, 0.0), vC[69])
    s.setPoint(vC[16], vC[17], vC[70])
