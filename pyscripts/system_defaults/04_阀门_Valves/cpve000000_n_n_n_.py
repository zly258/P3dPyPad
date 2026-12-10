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


@activate(Group="Support", TooltipShort="CPVE000000_N_N_N_", TooltipLong="CPVE000000_N_N_N_", LengthUnit="mm", Ports=1)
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
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(D33=LENGTH, TooltipShort="D33")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(L33=LENGTH, TooltipShort="L33")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(ID=STRING, TooltipShort="组件标识")
def CPVE000000_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, D4=180.0, H4=0.0, H5=0.0, A1=0.0, A2=0.0, OF=-1.0, D31=-1.0, D32=0.0, D33=0.0, L31=-1.0, L32=0.0, L33=0.0, B1=0.0, B2=0.0, B3=0.0, ID='CPVE000000_N_N_N_', **kw):
    vC = CPVE000CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, D4=D4, H4=H4, H5=H5, A1=A1, A2=A2, OF=OF, L31=L31, L32=L32, L33=L33, D31=D31, D32=D31, D33=D33, I1=None, I2=None, I3=None)
    oV = CPVE000000(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[12], L2=vC[13], L3=vC[14], H1=vC[6], H2=vC[7], H3=vC[8], D4=vC[23], H4=vC[24], H5=vC[49], B1=vC[45], B2=vC[46], B3=vC[47], W1=vC[52], W2=vC[53], W3=vC[54], A1=vC[22], A2=vC[50], OF=vC[28])
    s.setPoint(vC[16], vC[17], vC[55])
    s.setPoint(vC[18], vC[19], vC[56])
    s.setPoint(vC[20], vC[21], vC[57])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[25] == 0:
        o01 = (vC[0] / 2.0) - getThickness(D=vC[0], OF=vC[28], Ever=0)
        oP3 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[38], O=o01)).rotateY(90.0)).translate((-vC[3], 0, 0))
        oL3 = ((CYLINDER(s, R=vC[35] / 2.0, H=vC[32], O=o01)).rotateY(90.0)).translate((-vC[3], 0, 0))
        oL3.uniteWith(oP3)
        oP3.erase()
        oTMP.uniteWith(oL3)
        oL3.erase()
    if vC[26] == 0:
        o02 = (vC[1] / 2.0) - getThickness(D=vC[1], OF=vC[28], Ever=0)
        oP4 = (((CYLINDER(s, R=vC[1] / 2.0, H=vC[39], O=o02)).rotateY(-90.0)).translate((vC[4], -vC[24], 0))).rotateY(vC[15])
        oL4 = (((CYLINDER(s, R=vC[36] / 2.0, H=vC[33], O=o02)).rotateY(-90.0)).translate((vC[4], -vC[24], 0))).rotateY(vC[15])
        oL4.uniteWith(oP4)
        oP4.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[27] == 0:
        o03 = (vC[2] / 2.0) - getThickness(D=vC[2], OF=vC[28], Ever=0)
        oP5 = (((CYLINDER(s, R=vC[2] / 2.0, H=vC[40], O=o03)).rotateY(-90)).translate((vC[5], -vC[51], 0))).rotateY(vC[48])
        oL5 = (((CYLINDER(s, R=vC[37] / 2.0, H=vC[34], O=o03)).rotateY(-90)).translate((vC[5], -vC[51], 0))).rotateY(vC[48])
        oL5.uniteWith(oP5)
        oP5.erase()
        oTMP.uniteWith(oL5)
        oL5.erase()
    if vC[33] > 0.0:
        oC5 = CPVE000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], H4=vC[24], H5=vC[49], OF=vC[33], A1=vC[22], A2=vC[50])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
