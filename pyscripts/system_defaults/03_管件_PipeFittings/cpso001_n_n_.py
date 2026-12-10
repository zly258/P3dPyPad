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
from varmain.filtersub.cpsosub.cpso_util import *
from varmain.filtersub.cpsosub.cpso001sub.cpso001 import *


@activate(Group="Support", TooltipShort="CPSO001_N_N_", TooltipLong="CPSO001_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(D3=LENGTH, TooltipShort="D3")
@param(H3=LENGTH, TooltipShort="H3")
@param(D4=LENGTH, TooltipShort="D4")
@param(H4=LENGTH, TooltipShort="H4")
@param(H5=LENGTH, TooltipShort="H5")
@param(D6=LENGTH, TooltipShort="D6")
@param(H6=LENGTH, TooltipShort="H6")
@param(I6=LENGTH, TooltipShort="I6")
@param(HO1=LENGTH, TooltipShort="HO1")
@param(HO2=LENGTH, TooltipShort="HO2")
@param(OF=LENGTH, TooltipShort="OF")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(D31=LENGTH, TooltipShort="D31")
@param(L31=LENGTH, TooltipShort="L31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L32=LENGTH, TooltipShort="L32")
@param(ID=STRING, TooltipShort="组件标识")
def CPSO001_N_N_(s, D1=114.3, D2=0.0, L=450.0, LS=0.0, D3=0.0, H3=500.0, D4=0.0, H4=0.0, H5=100.0, D6=50.0, H6=75.0, I6=30.0, HO1=0.0, HO2=0.0, OF=-1.0, H1=0.0, H2=0.0, B1=0.0, B2=0.0, D31=-1.0, L31=-1.0, D32=0.0, L32=0.0, ID='CPSO001_N_N_', **kw):
    vC = CPSOCORRV(D1=D1, D2=D2, L=L, LS=LS, D3=D3, H3=H3, D4=D4, H4=H4, H5=H5, D6=D6, H6=H6, I6=I6, HO1=HO1, HO2=HO2, OF=OF, H1=H1, H2=H2, B1=B1, B2=B2, L31=L31, D31=D31, L32=L32, D32=D32, I1=None, I2=None, CPSTYPE=1)
    oV = (CPSO001(s, D1=vC[0], D2=vC[1], L=vC[9] + vC[10], LS=vC[9], H1=vC[5], H2=vC[6], D3=vC[28], H3=H3, B1=B1, B2=B2, D4=D4, H4=H4, H5=H5, D6=D6, H6=H6, I6=I6, HO1=HO1, HO2=HO2, OF=vC[17])).translate((vC[24], 0, 0))
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if vC[45]:
        s.setPoint(vC[43], vC[44])
    oTMP = ((CYLINDER(s, R=vC[0] / 2.0, H=0.001, O=(vC[0] - 0.01) / 2.0)).rotateY(90.0)).translate((vC[26] + vC[32], 0, 0))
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
        oL2 = ((CYLINDER(s, R=vC[23] / 2.0, H=vC[21], O=R2)).rotateY(-90.0)).translate((vC[2], 0, vC[31]))
        if vC[17] > 0.0:
            R4 = R2 - vC[17]
            oP2 = CYLINDER(s, R=R2, H=vC[25], O=R4).rotateY(-90.0).translate((vC[2], 0, vC[31]))
            oL2.uniteWith(oP2)
            oP2.erase()
        oTMP.uniteWith(oL2)
        oL2.erase()
        return
