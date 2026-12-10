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
from varmain.filtersub.cpsasub.cpsa_util import *
from varmain.filtersub.cpsasub.cpsa001sub.cpsa001 import *


@activate(Group="Support", TooltipShort="CPSA001_POFOF", TooltipLong="CPSA001_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(LS=LENGTH, TooltipShort="LS")
@param(LP=LENGTH, TooltipShort="LP")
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
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPSA001_POFOF(s, D1=114.3, D2=0.0, LS=200.0, LP=0.0, D3=0.0, H3=500.0, D4=0.0, H4=0.0, H5=100.0, D6=50.0, H6=75.0, I6=30.0, HO1=0.0, HO2=0.0, A=0.0, OF=-1.0, H1=0.0, H2=0.0, B1=0.0, B2=0.0, I1=20.0, I2=0.0, ID='CPSA001_POFOF', **kw):
    vC = CPSACORRV(D1=D1, D2=D2, LS=LS, LP=LP, D3=D3, H3=H3, D4=D4, H4=H4, H5=H5, D6=D6, H6=H6, I6=I6, HO1=HO1, HO2=HO2, A=A, OF=OF, H1=H1, H2=H2, B1=B1, B2=B2, L1=None, L2=None, I1=I1, I2=I2, CPSTYPE=1)
    oV = (CPSA001(s, D1=vC[0] + (vC[17] * 2.0), D2=vC[1] + (vC[17] * 2.0), LS=vC[9], LP=vC[10], H1=vC[5], H2=vC[6], D3=vC[28], H3=H3, B1=B1, B2=B2, D4=D4, H4=H4, H5=H5, D6=D6, H6=H6, I6=I6, HO1=HO1, HO2=HO2, A=vC[41], OF=vC[17])).translate((-vC[26], 0, 0))
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if vC[45]:
        s.setPoint(vC[43], vC[44])
    oTMP = ((CYLINDER(s, R=(vC[0] + 0.01) / 2.0, H=0.001, O=vC[0] / 2.0)).rotateY(90.0)).translate((-vC[26] + vC[32], 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
