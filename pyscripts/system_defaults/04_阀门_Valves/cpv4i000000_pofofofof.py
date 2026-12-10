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
from varmain.valvsub.cpv4i000sub.cpv4i000000sub.cpv4i000000 import *
from varmain.valvsub.cpv4i000sub.cpv4i000_util import *


@activate(Group="Support", TooltipShort="CPV4I000000_POFOFOFOF", TooltipLong="CPV4I000000_POFOFOFOF", LengthUnit="mm", Ports=1)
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
@param(D11=LENGTH, TooltipShort="D11")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(D14=LENGTH, TooltipShort="D14")
@param(L11=LENGTH, TooltipShort="L11")
@param(L12=LENGTH, TooltipShort="L12")
@param(L13=LENGTH, TooltipShort="L13")
@param(L14=LENGTH, TooltipShort="L14")
@param(OF=LENGTH, TooltipShort="OF")
@param(A=ANGLE, TooltipShort="A")
@param(xClose=LENGTH, TooltipShort="xClose")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(DR1=INT, TooltipShort="DR1")
@param(DR2=INT, TooltipShort="DR2")
@param(DR3=INT, TooltipShort="DR3")
@param(DR4=INT, TooltipShort="DR4")
@param(ID=STRING, TooltipShort="组件标识")
def CPV4I000000_POFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, D11=0.0, D12=0.0, D13=0.0, D14=0.0, L11=0.0, L12=0.0, L13=0.0, L14=0.0, OF=-1.0, A=0.0, xClose=0.0, B1=0.0, B2=0.0, B3=0.0, B4=0.0, I1=20.0, I2=0.0, I3=0.0, I4=0.0, DR1=-4, DR2=0, DR3=-1, DR4=-2, ID='CPV4I000000_POFOFOFOF', **kw):
    vC = CPV4I000CORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, H1=H1, H2=H2, H3=H3, H4=H4, D11=D11, D12=D12, D13=D13, D14=D14, L11=L11, L12=L12, L13=L13, L14=L14, DR1=DR1, DR2=DR2, DR3=DR3, DR4=DR4, B1=B1, B2=B2, B3=B3, B4=B4, W1=W1, W2=W2, W3=W3, W4=W4, OF=OF, A=A, L5=None, L6=None, L7=None, L8=None, I1=I1, I2=I2, I3=I3, I4=I4)
    oV = CPV4I000000(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], H1=vC[8], H2=vC[9], H3=vC[10], H4=vC[11], D11=vC[58], D12=vC[59], D13=vC[60], D14=vC[61], L11=vC[62], L12=vC[64], L13=vC[66], L14=vC[68], DR1=vC[90], DR2=vC[91], DR3=vC[92], DR4=vC[93], B1=vC[53], B2=vC[54], B3=vC[55], B4=vC[56], W1=vC[100], W2=vC[101], W3=vC[102], W4=vC[103], A=vC[29], OF=vC[35])
    s.setPoint(vC[21], vC[22], vC[104])
    s.setPoint(vC[23], vC[24], vC[105])
    s.setPoint(vC[25], vC[26], vC[106])
    s.setPoint(vC[27], vC[28], vC[107])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[31] == 0:
        oL3 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[36], O=0.0)).rotateY(90.0)).translate((-vC[16], 0, 0))
        oTMP.uniteWith(oL3)
        oL3.erase()
        if vC[35] > 0.0:
            hDeep = vC[35] + vC[36]
            rDeep = getInsideDiameter(D=vC[0], OF=vC[35], Ever=1) / 2.0
            if hDeep < vC[53]:
                hDeep = vC[53]
            sL3 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(90.0).translate((-vC[16], 0, 0))
            oTMP.subtractFrom(sL3)
            sL3.erase()
    if vC[32] == 0:
        oL4 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[37], O=0.0)).rotateY(-90.0)).translate((vC[17], 0, 0))
        oTMP.uniteWith(oL4)
        oL4.erase()
        if vC[35] > 0.0:
            hDeep = vC[35] + vC[37]
            rDeep = getInsideDiameter(D=vC[1], OF=vC[35], Ever=1) / 2.0
            if hDeep < vC[54]:
                hDeep = vC[54]
            sL4 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[17], 0, 0))
            oTMP.subtractFrom(sL4)
            sL4.erase()
    if vC[33] == 0:
        oL5 = (((CYLINDER(s, R=vC[2] / 2.0, H=vC[38], O=0.0)).rotateY(-90.0)).translate((vC[18], 0, 0))).rotateZ(vC[20])
        oTMP.uniteWith(oL5)
        oL5.erase()
        if vC[35] > 0.0:
            hDeep = vC[35] + vC[38]
            rDeep = getInsideDiameter(D=vC[2], OF=vC[35], Ever=1) / 2.0
            if hDeep < vC[55]:
                hDeep = vC[55]
            sL5 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[18], 0, 0)).rotateZ(vC[20])
            oTMP.subtractFrom(sL5)
            sL5.erase()
    if vC[34] == 0:
        oL6 = (((CYLINDER(s, R=vC[3] / 2.0, H=vC[39], O=0.0)).rotateY(-90.0)).translate((vC[19], 0, 0))).rotateZ(vC[57])
        oTMP.uniteWith(oL6)
        oL6.erase()
        if vC[35] > 0.0:
            hDeep = vC[35] + vC[39]
            rDeep = getInsideDiameter(D=vC[3], OF=vC[35], Ever=1) / 2.0
            if hDeep < vC[56]:
                hDeep = vC[56]
            sL6 = CYLINDER(s, R=rDeep, H=hDeep, O=0.0).rotateY(-90.0).translate((vC[19], 0, 0)).rotateZ(vC[57])
            oTMP.subtractFrom(sL6)
            sL6.erase()
    if vC[35] > 0.0:
        oC5 = CPV4I000000_Drill(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[4], L2=vC[5], L3=vC[6], L4=vC[7], OF=vC[35], A=vC[20])
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
