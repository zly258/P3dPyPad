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


@activate(Group="Support", TooltipShort="CPSY001", TooltipLong="CPSY001", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(DS=LENGTH, TooltipShort="DS")
@param(H=LENGTH, TooltipShort="H")
@param(D4=LENGTH, TooltipShort="D4")
@param(H4=LENGTH, TooltipShort="H4")
@param(OF=LENGTH, TooltipShort="OF")
@param(A=ANGLE, TooltipShort="A")
@param(N=LENGTH, TooltipShort="N")
@param(P=INT, TooltipShort="P")
@param(PD=LENGTH, TooltipShort="PD")
@param(PL=LENGTH, TooltipShort="PL")
@param(PI=LENGTH, TooltipShort="PI")
@param(H1=LENGTH, TooltipShort="H1")
@param(B1=LENGTH, TooltipShort="B1")
@param(H2=LENGTH, TooltipShort="H2")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPSY001(s, D1=114.3, D2=0.0, L=450.0, LS=0.0, DS=0.0, H=250.0, D4=0.0, H4=0.0, OF=-1.0, A=0.0, N=1, P=1, PD=0.0, PL=0.0, PI=0.0, H1=220.0, B1=22.0, H2=0.0, B2=0.0, ID='CPSY001', **kw):
    vC = CPSYCORRV(D1=D1, D2=D2, L=L, LS=LS, DS=DS, H=H, D4=D4, H4=H4, A=A, OF=OF, N=N, P=P, PD=PD, PL=PL, PI=PI, H1=H1, B1=B1, H2=H2, B2=B2, L1=0.0, L2=0.0, I1=None, I2=None, CPSTYPE=1)
    R1 = vC[0] / 2.0
    R2 = vC[1] / 2.0
    if vC[28] > 0.0:
        oF1 = (CYLINDER(s, R=vC[5] / 2.0, H=vC[28], O=R1)).rotateY(90)
        R3 = R1 + vC[17]
        R4 = R1
    else:
        oF1 = None
        R3 = R1
        R4 = R1 - vC[17]
    if vC[29] > 0.0:
        oF2 = (((CYLINDER(s, R=vC[6] / 2.0, H=vC[29], O=R2)).rotateY(90.0)).translate((vC[2] - vC[28], 0, 0))).rotateX(180)
        R5 = R2 + vC[17]
        R6 = R2
    else:
        oF2 = None
        R5 = R2
        R6 = R2 - vC[17]
    oC3 = None
    if vC[0] == vC[1]:
        oC1 = CYLINDER(s, R=R3, H=vC[2], O=0.0).rotateY(90).translate((0, 0, 0))
        if vC[17] > 0.0:
            oC3 = CYLINDER(s, R=R4, H=vC[2], O=0.0).rotateY(90).translate((0, 0, 0))
    else:
        oC1 = CONE(s, R1=R3, R2=R5, H=vC[2]).rotateY(90).translate((0, 0, 0))
        if vC[17] > 0.0:
            oC3 = CONE(s, R1=R4, R2=R6, H=vC[2]).rotateY(90).translate((0, 0, 0))
    oC2 = (((CYLINDER(s, R=vC[4] / 2.0, H=vC[31], O=0.0)).rotateY(90.0 - vC[30])).translate((vC[3] + vC[28], 0, 0))).rotateX(180.0)
    if vC[37] < 1:
        oC4 = ((CYLINDER(s, R=vC[34] / 2.0, H=vC[33], O=0.0)).rotateY(-(90.0 - vC[30]))).translate(vC[35])
    else:
        oC4 = None
    oC5 = None
    oC6 = None
    if vC[39] == 0:
        oC5 = ((CYLINDER(s, R=PD / 2.0, H=abs(vC[40]), O=0.0)).rotateY(-(90.0 - vC[30]))).translate(vC[35])
    else:
        if vC[39] == 1:
            if PI > 0:
                oC6 = CON_OF(s, D1=PD, D2=0.0, L=abs(vC[40]), OF=vC[17]).rotateY(vC[30]).translate(vC[35])
            else:
                oC6 = CON_OM(s, D1=PD, D2=0.0, L=abs(vC[40]), OF=vC[17]).rotateY(vC[30]).translate(vC[35])
    oC1.uniteWith(oC2)
    oC2.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if oC4:
        oC1.uniteWith(oC4)
        oC4.erase()
    if oC3:
        oC1.subtractFrom(oC3)
        oC3.erase()
    if oC5:
        oC1.subtractFrom(oC5)
        oC5.erase()
    if oC6:
        oC1.uniteWith(oC6)
        oC6.erase()
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if P > 0:
        s.setPoint(vC[38], vC[36])
        return
