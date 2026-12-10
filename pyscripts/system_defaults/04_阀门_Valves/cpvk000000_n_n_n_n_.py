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
from varmain.valvsub.cpvk000sub.cpvk000000sub.cpvk000000 import *
from varmain.valvsub.cpvk000sub.cpvk000_util import *


@activate(Group="Support", TooltipShort="CPVK000000_N_N_N_N_", TooltipLong="CPVK000000_N_N_N_N_", LengthUnit="mm", Ports=1)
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
@param(H5=LENGTH, TooltipShort="H5")
@param(H6=LENGTH, TooltipShort="H6")
@param(H7=LENGTH, TooltipShort="H7")
@param(D5=LENGTH, TooltipShort="D5")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(A3=ANGLE, TooltipShort="A3")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(D33=LENGTH, TooltipShort="D33")
@param(D34=LENGTH, TooltipShort="D34")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(L33=LENGTH, TooltipShort="L33")
@param(L34=LENGTH, TooltipShort="L34")
@param(ID=STRING, TooltipShort="组件标识")
def CPVK000000_N_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, H5=0.0, H6=0.0, H7=0.0, D5=200.0, A1=0.0, A2=0.0, A3=0.0, OF=-1.0, B1=0.0, B2=0.0, B3=0.0, B4=0.0, D31=-1.0, D32=0.0, D33=0.0, D34=0.0, L31=-1.0, L32=0.0, L33=0.0, L34=0.0, ID='CPVK000000_N_N_N_N_', **kw):
    vC = CPVK000CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, D5=D5, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, H5=H5, H6=H6, H7=H7, A1=A1, A2=A2, A3=A3, OF=OF, L31=L31, L32=L32, L33=L33, L34=L34, D31=D31, D32=D31, D33=D33, D34=D34, I1=None, I2=None, I3=None, I4=None)
    oV = CPVK000000(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[16], L2=vC[17], L3=vC[18], L4=vC[19], H1=vC[8], H2=vC[9], H3=vC[10], H4=vC[11], D5=vC[30], H5=vC[31], H6=vC[63], H7=vC[64], B1=vC[57], B2=vC[58], B3=vC[59], B4=vC[60], W1=vC[69], W2=vC[70], W3=vC[71], W4=vC[72], A1=vC[29], A2=vC[65], A3=vC[66], OF=vC[36])
    s.setPoint(vC[21], vC[22], vC[73])
    s.setPoint(vC[23], vC[24], vC[74])
    s.setPoint(vC[25], vC[26], vC[75])
    s.setPoint(vC[27], vC[28], vC[76])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[32] == 0:
        o01 = (vC[0] / 2.0) - getThickness(D=vC[0], OF=vC[36], Ever=0)
        oP3 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[49], O=o01)).rotateY(90.0)).translate((-vC[4], 0, 0))
        oL3 = ((CYLINDER(s, R=vC[45] / 2.0, H=vC[41], O=o01)).rotateY(90.0)).translate((-vC[4], 0, 0))
        oL3.uniteWith(oP3)
        oP3.erase()
        oTMP.uniteWith(oL3)
        oL3.erase()
    if vC[33] == 0:
        o02 = (vC[1] / 2.0) - getThickness(D=vC[1], OF=vC[36], Ever=0)
        oP4 = (((CYLINDER(s, R=vC[1] / 2.0, H=vC[50], O=o02)).rotateY(-90.0)).translate((vC[5], -vC[31], 0))).rotateY(vC[20])
        oL4 = (((CYLINDER(s, R=vC[46] / 2.0, H=vC[42], O=o02)).rotateY(-90.0)).translate((vC[5], -vC[31], 0))).rotateY(vC[20])
        oL4.uniteWith(oP4)
        oP4.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[34] == 0:
        o03 = (vC[2] / 2.0) - getThickness(D=vC[2], OF=vC[36], Ever=0)
        oP5 = (((CYLINDER(s, R=vC[2] / 2.0, H=vC[51], O=o03)).rotateY(-90)).translate((vC[6], -vC[67], 0))).rotateY(vC[61])
        oL5 = (((CYLINDER(s, R=vC[47] / 2.0, H=vC[43], O=o03)).rotateY(-90)).translate((vC[6], -vC[67], 0))).rotateY(vC[61])
        oL5.uniteWith(oP5)
        oP5.erase()
        oTMP.uniteWith(oL5)
        oL5.erase()
    if vC[35] == 0:
        o04 = (vC[3] / 2.0) - getThickness(D=vC[3], OF=vC[36], Ever=0)
        oP5 = (((CYLINDER(s, R=vC[3] / 2.0, H=vC[52], O=o04)).rotateY(-90)).translate((vC[7], -vC[68], 0))).rotateY(vC[62])
        oL5 = (((CYLINDER(s, R=vC[48] / 2.0, H=vC[43], O=o04)).rotateY(-90)).translate((vC[7], -vC[68], 0))).rotateY(vC[62])
        oL5.uniteWith(oP5)
        oP5.erase()
        oTMP.uniteWith(oL5)
        oL5.erase()
    if vC[42] > 0.0:
        oC5 = CPVK000000_Drill(s, **{'D1': vC[0], 'D2': vC[1], 'D3': vC[2], 'D4': vC[3], 'L1': vC[4], 'L2': vC[5], 'L3': vC[6], 'L4': vC[7], 'H5': vC[31], 'H6': vC[63], 'H7': vC[64], 'OF': vC[36], 'A1': vC[29], 'A2': vC[65], 'A3': vC[66]})
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
