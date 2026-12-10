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
from varmain.valvsub.cpv4005sub.cpv4005000sub.cpv4005000 import *
from varmain.valvsub.cpv4005sub.cpv4005_util import *


@activate(Group="Support", TooltipShort="CPV4005000_POFOFOFOF", TooltipLong="CPV4005000_POFOFOFOF", LengthUnit="mm", Ports=1)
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
@param(HB=LENGTH, TooltipShort="HB")
@param(WB=LENGTH, TooltipShort="WB")
@param(LB=LENGTH, TooltipShort="LB")
@param(LO3=LENGTH, TooltipShort="LO3")
@param(LO4=LENGTH, TooltipShort="LO4")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPV4005000_POFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, HB=220.0, WB=240.0, LB=260.0, LO3=0.0, LO4=0.0, OF=-1.0, B1=0.0, B2=0.0, B3=0.0, B4=0.0, I1=20.0, I2=0.0, I3=0.0, I4=0.0, ID='CPV4005000_POFOFOFOF', **kw):
    vC = CPV4005CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, HB=HB, WB=WB, LB=LB, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, LO3=LO3, LO4=LO4, OF=OF, L5=None, L6=None, L7=None, L8=None, I1=I1, I2=I2, I3=I3, I4=I4)
    oV = CPV4005000(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[16], L2=vC[17], L3=vC[18], L4=vC[19], H1=vC[8], H2=vC[9], H3=vC[10], H4=vC[11], HB=vC[30], WB=vC[52], LB=vC[58], B1=vC[53], B2=vC[54], B3=vC[55], B4=vC[56], W1=vC[61], W2=vC[62], W3=vC[63], W4=vC[64], LO3=vC[59], LO4=vC[60], A=vC[29], OF=vC[35])
    s.setPoint(vC[21], vC[22], vC[65])
    s.setPoint(vC[23], vC[24], vC[66])
    s.setPoint(vC[25], vC[26], vC[67])
    s.setPoint(vC[27], vC[28], vC[68])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if (not vC[31]):
        hDeep = vC[35] + vC[36]
        rDeep = getInsideDiameter(D=vC[0], OF=vC[35], Ever=1) / 2.0
        if hDeep < vC[53]:
            hDeep = vC[53]
        oL3 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(90.0).translate((-vC[16], 0, 0))
        oTMP.subtractFrom(oL3)
        oL3.erase()
    if (not vC[32]):
        hDeep = vC[35] + vC[37]
        rDeep = getInsideDiameter(D=vC[1], OF=vC[35], Ever=1) / 2.0
        if hDeep < vC[54]:
            hDeep = vC[54]
        oL4 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[17], 0, 0))
        oTMP.subtractFrom(oL4)
        oL4.erase()
    if (not vC[33]):
        hDeep = vC[35] + vC[38]
        rDeep = getInsideDiameter(D=vC[2], OF=vC[35], Ever=1) / 2.0
        if hDeep < vC[55]:
            hDeep = vC[55]
        oL5 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[18], 0, 0)).rotateZ(vC[20]).translate((-vC[59], 0.0, 0.0))
        oTMP.subtractFrom(oL5)
        oL5.erase()
    if (not vC[34]):
        hDeep = vC[35] + vC[39]
        rDeep = getInsideDiameter(D=vC[3], OF=vC[35], Ever=1) / 2.0
        if hDeep < vC[56]:
            hDeep = vC[56]
        oL6 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[19], 0, 0)).rotateZ(vC[57]).translate((vC[60], 0.0, 0.0))
        oTMP.subtractFrom(oL6)
        oL6.erase()
    if vC[35] > 0.0:
        oC5 = CPV4005000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], OF=vC[35], LO3=vC[59], LO4=vC[60], A=vC[20])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
