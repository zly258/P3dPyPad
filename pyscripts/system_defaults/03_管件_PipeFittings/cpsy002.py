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
from varmain.filtersub.cpsysub.cpsy_util import *


@activate(Group="Support", TooltipShort="CPSY002", TooltipLong="CPSY002", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(DS=LENGTH, TooltipShort="DS")
@param(H=LENGTH, TooltipShort="H")
@param(OF=LENGTH, TooltipShort="OF")
@param(D4=LENGTH, TooltipShort="D4")
@param(H4=LENGTH, TooltipShort="H4")
@param(P=INT, TooltipShort="P")
@param(sL=LENGTH, TooltipShort="sL")
@param(N=LENGTH, TooltipShort="N")
@param(PD=LENGTH, TooltipShort="PD")
@param(PL=LENGTH, TooltipShort="PL")
@param(PI=LENGTH, TooltipShort="PI")
@param(H1=LENGTH, TooltipShort="H1")
@param(B1=LENGTH, TooltipShort="B1")
@param(H2=LENGTH, TooltipShort="H2")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPSY002(s, D1=114.3, D2=0.0, L=450.0, DS=0.0, H=250.0, OF=-1.0, D4=0.0, H4=0.0, P=1, sL=0.0, N=1, PD=0.0, PL=0.0, PI=0.0, H1=220.0, B1=22.0, H2=0.0, B2=0.0, ID='CPSY002', **kw):
    OF = getThickness(D=D1, OF=OF)
    vC = CPSYCORRV(D1=D1, D2=D2, L=L, DS=DS, H=H, D4=D4, H4=H4, OF=OF, N=N, P=P, PD=PD, PL=PL, PI=PI, H1=H1, B1=B1, H2=H2, B2=B2, L1=0.0, L2=0.0, I1=None, I2=None, CPSTYPE=2)
    if vC[28] > 0.0:
        D1 = vC[0] + (vC[17] * 2.0)
    if vC[29] > 0.0:
        D2 = vC[1] + (vC[17] * 2.0)
    vC = CPSYCORRV(D1=D1, D2=D2, L=L, DS=DS, H=H, D4=D4, H4=H4, OF=OF, N=N, P=P, PD=PD, PL=vC[48], PI=PI, H1=H1, B1=B1, H2=H2, B2=B2, L1=0.0, L2=0.0, I1=None, I2=None, CPSTYPE=2)
    R3 = vC[0] / 2.0
    R4 = R3 - vC[17]
    if R4 >= R3:
        R4 = 0.0
    R5 = vC[1] / 2.0
    R6 = R5 - vC[17]
    if R6 >= R5:
        R6 = 0.0
    L = vC[2]
    if vC[28] > 0.0:
        L = L - vC[28]
        oF1 = (CYLINDER(s, R=vC[5] / 2.0, H=vC[28], O=0.0)).rotateY(90)
        if vC[17] > 0.0:
            oF1s = CYLINDER(s, R=R4, H=vC[28], O=0.0).rotateY(90)
    else:
        oF1 = None
        oF1s = None
    if vC[29] > 0.0:
        L = L - vC[29]
        oF2 = ((CYLINDER(s, R=vC[6] / 2.0, H=vC[29], O=R6)).rotateY(90)).translate((L + vC[28], 0, 0))
        if vC[17] > 0.0:
            oF2s = CYLINDER(s, R=R6, H=vC[29], O=0.0).rotateY(90).translate((L + vC[28], 0, 0))
    else:
        oF2 = None
        oF2s = None
    oL = L
    oC2 = (((CYLINDER(s, R=vC[4] / 2.0, H=vC[31], O=0.0)).translate((0, 0, vC[3]))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC1 = ARC3D(s, D=R3, R=vC[34], A=vC[30]).rotateX(90.0).rotateZ(180.0).translate((vC[36], 0, 0))
    oC3 = None
    if vC[17] > 0.0:
        oC3 = ARC3D(s, D=R4, R=vC[34], A=vC[30]).rotateX(90.0).rotateZ(180.0).translate((vC[36], 0, 0))
        oC6 = (((CYLINDER(s, R=R4, H=((vC[38] + (R6 * 2.0)) + R5) - R6, O=0.0)).translate((0, 0, vC[3]))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC7 = ((((CYLINDER(s, R=R5, H=vC[4] / 2.0, O=0.0)).rotateY(90.0)).translate((0, 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    if oC3:
        oC8 = ((((CYLINDER(s, R=R6, H=vC[4] / 2.0, O=0.0)).rotateY(90.0)).translate((0, 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC4 = ((ARC3D(s, D=R5, R=vC[35], A=vC[33]).rotateX(90.0).rotateZ(180.0).translate((vC[37] + (vC[4] / 2.0), 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    if oC3:
        oC5 = ((ARC3D(s, D=R6, R=vC[35], A=vC[33]).rotateX(90.0).rotateZ(180.0).translate((vC[37] + (vC[4] / 2.0), 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC9 = None
    if vC[39] < L:
        oC9 = ((CYLINDER(s, R=R5, H=L - vC[39], O=R6)).rotateY(90.0)).translate((vC[39], 0, 0))
    oCA = None
    if vC[40] > 0.0:
        oCA = CYLINDER(s, R=vC[35], H=vC[40], O=0.0).rotateY(90.0).translate((vC[2], 0, 0))
        oCB = CYLINDER(s, R=vC[34], H=vC[40], O=0.0).rotateY(-90.0)
    oCC = None
    oCD = None
    if vC[47] == 0:
        oCC = ((CYLINDER(s, R=PD / 2.0, H=abs(vC[48]), O=0.0)).rotateY(-(90.0 - vC[30]))).translate(vC[41])
    else:
        if vC[47] == 1:
            if PI > 0:
                oCD = CON_OF(s, D1=PD, D2=0.0, L=abs(vC[48]), OF=vC[17]).rotateY(vC[30]).translate(vC[41]).rotateX(180)
            else:
                oCD = CON_OM(s, D1=PD, D2=0.0, L=abs(vC[48]), OF=vC[17]).rotateY(vC[30]).translate(vC[41]).rotateX(180)
    oC1.uniteWith(oC2)
    oC2.erase()
    oC4.uniteWith(oC7)
    oC7.erase()
    oC1.uniteWith(oC4)
    oC4.erase()
    if oC9:
        oC1.uniteWith(oC9)
        oC9.erase()
    if sL > 0.0:
        oC1.translate((sL, 0, 0))
        oC0 = CYLINDER(s, R=R3, H=sL, O=R4).rotateY(90.0).translate((vC[28], 0, 0))
        oC1.translate((sL, 0, 0))
        oC1.uniteWith(oC0)
        oC0.erase()
    if oF1:
        oC1.translate((vC[28], 0, 0))
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if oCA:
        oCA.uniteWith(oCB)
        oCB.erase()
        oC1.subtractFrom(oCA)
        oCA.erase()
    if oC3 and oF2s:
        oC3.uniteWith(oC6)
        oC6.erase()
        oC5.uniteWith(oC8)
        oC8.erase()
        oC3.uniteWith(oC5)
        oC5.erase()
        if sL > 0.0:
            oC3.translate((sL, 0, 0))
        if oF1s:
            oC3.translate((vC[28], 0, 0))
            oC3.uniteWith(oF1s)
            oF1s.erase()
        oC3.uniteWith(oF2s)
        oF2s.erase()
    if oCD:
        oC1.uniteWith(oCD)
        oCD.erase()
    if oC3:
        oC1.subtractFrom(oC3)
        oC3.erase()
    oC1.rotateX(180.0)
    if vC[45] == 0:
        oCE = (((((CYLINDER(s, R=vC[44] / 2.0, H=vC[43], O=0.0)).rotateY(180.0)).rotateY(90.0 - vC[30])).rotateX(180.0)).translate(vC[41])).translate((sL + vC[28], 0.0, 0.0))
        oC1.uniteWith(oCE)
        oCE.erase()
    if oCC:
        oC1.subtractFrom(oCC)
        oCC.erase()
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if P > 0:
        s.setPoint(mPoint((vC[46].x() + sL) + vC[28], vC[46].y(), vC[46].z()), vC[42])
        return
