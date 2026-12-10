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
from varmain.valvsub.cpv3003sub.cpv3003000sub.cpv3003000 import *
from varmain.valvsub.cpv3003sub.cpv3003_util import *


@activate(Group="Support", TooltipShort="CPV3003000_POFOFOF", TooltipLong="CPV3003000_POFOFOF", LengthUnit="mm", Ports=1)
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
@param(HB=LENGTH, TooltipShort="HB")
@param(WB=LENGTH, TooltipShort="WB")
@param(LB=LENGTH, TooltipShort="LB")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(P=LENGTH, TooltipShort="P")
@param(ID=STRING, TooltipShort="组件标识")
def CPV3003000_POFOFOF(s, D1=114.3, D2=0.0, D3=0.0, L1=175.0, L2=0.0, L3=0.0, H1=220.0, H2=0.0, H3=0.0, W1=0.0, W2=0.0, W3=0.0, HB=220.0, WB=240.0, LB=260.0, A=0.0, OF=-1.0, I1=20.0, I2=0.0, I3=0.0, B1=0.0, B2=0.0, B3=0.0, P=0.0, ID='CPV3003000_POFOFOF', **kw):
    vC = CPV3003CORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H1=H1, H2=H2, H3=H3, B1=B1, B2=B2, B3=B3, W1=W1, W2=W2, W3=W3, HB=HB, WB=WB, LB=LB, A=A, OF=OF, L4=None, L5=None, L6=None, I1=I1, I2=I2, I3=I3)
    oV = CPV3003000(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[12], L2=vC[13], L3=vC[14], H1=vC[6], H2=vC[7], H3=vC[8], HB=vC[19], WB=vC[36], LB=vC[37], B1=vC[41], B2=vC[42], B3=vC[43], W1=vC[44], W2=vC[45], W3=vC[46], A=vC[18], OF=vC[23])
    s.setPoint((-vC[3], 0.0, 0.0), (-1.0, 0.0, 0.0), vC[47])
    s.setPoint((vC[4], 0.0, 0.0), (1.0, 0.0, 0.0), vC[48])
    s.setPoint(vC[16], vC[17], vC[49])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if (not vC[20]):
        hDeep = vC[23] + vC[24]
        rDeep = getInsideDiameter(D=vC[0], OF=vC[23], Ever=1) / 2.0
        if hDeep < vC[41]:
            hDeep = vC[41]
        oL3 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(90.0).translate((-vC[12], 0, 0))
        oTMP.subtractFrom(oL3)
        oL3.erase()
    if (not vC[21]):
        hDeep = vC[23] + vC[25]
        rDeep = getInsideDiameter(D=vC[1], OF=vC[23], Ever=1) / 2.0
        if hDeep < vC[42]:
            hDeep = vC[42]
        oL4 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[13], 0, 0))
        oTMP.subtractFrom(oL4)
        oL4.erase()
    if (not vC[22]):
        hDeep = vC[23] + vC[26]
        rDeep = getInsideDiameter(D=vC[2], OF=vC[23], Ever=1) / 2.0
        if hDeep < vC[43]:
            hDeep = vC[43]
        oL5 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[14], 0, 0)).rotateZ(vC[15])
        oTMP.subtractFrom(oL5)
        oL5.erase()
    if vC[23] > 0.0:
        oC5 = CPV3003000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], OF=vC[23], A=vC[15])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
