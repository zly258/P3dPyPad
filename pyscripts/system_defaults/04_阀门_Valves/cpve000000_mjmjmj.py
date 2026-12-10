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
from varmain.valvsub.cpve000sub.cpve000000sub.cpve000000 import *
from varmain.valvsub.cpve000sub.cpve000_util import *


@activate(Group="Support", TooltipShort="CPVE000000_MJMJMJ", TooltipLong="CPVE000000_MJMJMJ", LengthUnit="mm", Ports=1)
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
@param(L4=LENGTH, TooltipShort="L4")
@param(L5=LENGTH, TooltipShort="L5")
@param(L6=LENGTH, TooltipShort="L6")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(ID=STRING, TooltipShort="组件标识")
def CPVE000000_MJMJMJ(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, D4=180.0, H4=0.0, H5=0.0, A1=0.0, A2=0.0, OF=-1.0, L4=30.0, L5=0.0, L6=0.0, I1=20.0, I2=0.0, I3=0.0, B1=0.0, B2=0.0, B3=0.0, ID='CPVE000000_MJMJMJ', **kw):
    vC = CPVE000CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, D4=D4, H4=H4, H5=H5, A1=A1, A2=A2, OF=OF, L4=L4, L5=L5, L6=L6, I1=I1, I2=I2, I3=I3)
    oV = CPVE000000(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[12], L2=vC[13], L3=vC[14], H1=vC[6], H2=vC[7], H3=vC[8], D4=vC[23], H4=vC[24], H5=vC[49], B1=vC[45], B2=vC[46], B3=vC[47], W1=vC[52], W2=vC[53], W3=vC[54], A1=vC[22], A2=vC[50], OF=vC[28])
    s.setPoint(vC[16], vC[17], vC[55])
    s.setPoint(vC[18], vC[19], vC[56])
    s.setPoint(vC[20], vC[21], vC[57])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[25] == 0:
        oL4 = CON_MJ(s, D1=vC[0], D2=0.0, L=vC[9]).rotateY(180).translate((-vC[12], 0, 0))
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[26] == 0:
        oL5 = CON_MJ(s, D1=vC[1], D2=0.0, L=vC[10]).translate((vC[13], -vC[24], 0)).rotateY(vC[15])
        oTMP.uniteWith(oL5)
        oL5.erase()
    if vC[27] == 0:
        oL6 = CON_MJ(s, D1=vC[2], D2=0.0, L=vC[11]).translate((vC[14], -vC[51], 0)).rotateY(vC[48])
        oTMP.uniteWith(oL6)
        oL6.erase()
    if vC[28] > 0.0:
        oC5 = CPVE000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], H4=vC[24], H5=vC[49], OF=vC[28], A1=vC[22], A2=vC[50])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
