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
from varmain.filtersub.cpsysub.cpsy001sub.cpsy001 import *
from varmain.filtersub.cpsysub.cpsy_util import *


@activate(Group="Support", TooltipShort="CPSY001_N_N_", TooltipLong="CPSY001_N_N_", LengthUnit="mm", Ports=1)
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
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(ID=STRING, TooltipShort="组件标识")
def CPSY001_N_N_(s, D1=114.3, D2=0.0, L=450.0, LS=0.0, DS=0.0, H=250.0, D4=0.0, H4=0.0, OF=-1.0, A=0.0, N=1, P=1, PD=0.0, PL=0.0, PI=0.0, H1=0.0, B1=0.0, H2=0.0, B2=0.0, D31=-1.0, D32=0.0, L31=-1.0, L32=0.0, ID='CPSY001_N_N_', **kw):
    vC = CPSYCORRV(D1=D1, D2=D2, L=L, LS=LS, DS=DS, H=H, D4=D4, H4=H4, A=A, OF=OF, N=N, P=P, PD=PD, PL=PL, PI=PI, H1=H1, B1=B1, H2=H2, B2=B2, L31=L31, L32=L32, D31=D31, D32=D32, L1=None, I1=None, L2=None, I2=None, CPSTYPE=1)
    oV = (CPSY001(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[3], DS=vC[4], H=H, D4=vC[34], H4=vC[33], OF=vC[17], A=vC[30], N=N, H1=vC[5], H2=vC[6], B1=vC[28], B2=vC[29], P=P, PD=PD, PL=vC[40], PI=PI)).translate((vC[24], 0, 0))
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if P > 0:
        s.setPoint(oV.pointAt(2), oV.directionAt(2))
    oTMP = ((CYLINDER(s, R=vC[0] / 2.0, H=0.001, O=(vC[0] - 0.01) / 2.0)).rotateY(90.0)).translate((vC[26] + vC[28], 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        R1 = vC[0] / 2.0
        oL1 = (CYLINDER(s, R=vC[22] / 2.0, H=vC[20], O=R1)).rotateY(90.0)
        if vC[17] > 0.0:
            R3 = R1 - vC[17]
            oP1 = CYLINDER(s, R=R1, H=vC[24], O=R3).rotateY(90.0)
            oL1.uniteWith(oP1)
            oP1.erase()
        oTMP.uniteWith(oL1)
        oL1.erase()
    if vC[16] == 0:
        R2 = vC[1] / 2.0
        oL2 = ((CYLINDER(s, R=vC[23] / 2.0, H=vC[21], O=R2)).rotateY(-90.0)).translate((vC[2], 0, 0))
        if vC[17] > 0.0:
            R4 = R2 - vC[17]
            oP2 = CYLINDER(s, R=R2, H=vC[25], O=R4).rotateY(-90.0).translate((vC[2], 0, 0))
            oL2.uniteWith(oP2)
            oP2.erase()
        oTMP.uniteWith(oL2)
        oL2.erase()
        return
