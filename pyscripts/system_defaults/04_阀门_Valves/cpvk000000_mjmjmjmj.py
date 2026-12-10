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


@activate(Group="Support", TooltipShort="CPVK000000_MJMJMJMJ", TooltipLong="CPVK000000_MJMJMJMJ", LengthUnit="mm", Ports=1)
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
@param(L5=LENGTH, TooltipShort="L5")
@param(L6=LENGTH, TooltipShort="L6")
@param(L7=LENGTH, TooltipShort="L7")
@param(L8=LENGTH, TooltipShort="L8")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPVK000000_MJMJMJMJ(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, H5=0.0, H6=0.0, H7=0.0, D5=200.0, A1=0.0, A2=0.0, A3=0.0, OF=-1.0, B1=0.0, B2=0.0, B3=0.0, B4=0.0, L5=30.0, L6=0.0, L7=0.0, L8=0.0, I1=20.0, I2=0.0, I3=0.0, I4=0.0, ID='CPVK000000_MJMJMJMJ', **kw):
    vC = CPVK000CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, D5=D5, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, H5=H5, H6=H6, H7=H7, A1=A1, A2=A2, A3=A3, OF=OF, L5=L5, L6=L6, L7=L7, L8=L8, I1=I1, I2=I2, I3=I3, I4=I4)
    oV = CPVK000000(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[16], L2=vC[17], L3=vC[18], L4=vC[19], H1=vC[8], H2=vC[9], H3=vC[10], H4=vC[11], D5=vC[30], H5=vC[31], H6=vC[63], H7=vC[64], B1=vC[57], B2=vC[58], B3=vC[59], B4=vC[60], W1=vC[69], W2=vC[70], W3=vC[71], W4=vC[72], A1=vC[29], A2=vC[65], A3=vC[66], OF=vC[36])
    s.setPoint(vC[21], vC[22], vC[73])
    s.setPoint(vC[23], vC[24], vC[74])
    s.setPoint(vC[25], vC[26], vC[75])
    s.setPoint(vC[27], vC[28], vC[76])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[32] == 0:
        oL4 = CON_MJ(s, D1=vC[0], D2=0.0, L=vC[12]).rotateY(180).translate((-vC[16], 0, 0))
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[33] == 0:
        oL5 = CON_MJ(s, D1=vC[1], D2=0.0, L=vC[13]).translate((vC[17], -vC[31], 0)).rotateY(vC[20])
        oTMP.uniteWith(oL5)
        oL5.erase()
    if vC[34] == 0:
        oL6 = CON_MJ(s, D1=vC[2], D2=0.0, L=vC[14]).translate((vC[18], -vC[67], 0)).rotateY(vC[61])
        oTMP.uniteWith(oL6)
        oL6.erase()
    if vC[35] == 0:
        oL7 = CON_MJ(s, D1=vC[3], D2=0.0, L=vC[15]).translate((vC[19], -vC[68], 0)).rotateY(vC[62])
        oTMP.uniteWith(oL7)
        oL7.erase()
    if vC[36] > 0.0:
        oC5 = CPVK000000_Drill(s, **{'D1': vC[0], 'D2': vC[1], 'D3': vC[2], 'D4': vC[3], 'L1': vC[4], 'L2': vC[5], 'L3': vC[6], 'L4': vC[7], 'H5': vC[31], 'H6': vC[63], 'H7': vC[64], 'OF': vC[36], 'A1': vC[29], 'A2': vC[65], 'A3': vC[66]})
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
