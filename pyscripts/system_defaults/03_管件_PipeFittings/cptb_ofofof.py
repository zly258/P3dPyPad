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
from varmain.teesub.cptbsub.cptb import *


@activate(Group="Support", TooltipShort="CPTB_OFOFOF", TooltipLong="CPTB_OFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L12=LENGTH, TooltipShort="L12")
@param(L22=LENGTH, TooltipShort="L22")
@param(L32=LENGTH, TooltipShort="L32")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTB_OFOFOF(s, D1=114.3, D2=114.3, D3=114.3, L1=105.0, L2=105.0, L3=105.0, L12=35.0, L22=35.0, L32=35.0, I1=20.0, I2=20.0, I3=20.0, A=90.0, OF=-1.0, ID='CPTB_OFOFOF', **kw):
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = L1
    if L22 == 0.0:
        L22 = L12
    if L32 == 0.0:
        L32 = L12
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    tL1 = L1 - (L12 - I1)
    tL2 = L2 - (L22 - I2)
    tL3 = L3 - (L32 - I3)
    if OF == 0.0:
        OF = -1
    o0 = CPTB(s, D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=tL3, I1=0.0, I2=0.0, I3=L32 - I3, A=A, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    oL1 = CON_OF(s, D1=D1, D2=0.0, L=L12, OF=OF)
    pP1 = mTransform().rotateZ(pD1.theta()) * (mPoint(L1 - (L12 - I1), 0, 0))
    oL1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    oL2 = CON_OF(s, D1=D2, D2=0.0, L=L22, OF=OF)
    pP2 = mTransform().rotateZ(pD2.theta()) * (mPoint(L2 - (L22 - I2), 0, 0))
    oL2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    oL3 = CON_OF(s, D1=D3, D2=0.0, L=L32, OF=OF)
    pP3 = mTransform().rotateZ(pD3.theta()) * (mPoint(L3 - (L32 - I3), 0, 0))
    oL3.rotateZ(asDegrees(pD3.theta())).translate(pP3)
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    oTMP.uniteWith(oL1)
    oL1.erase()
    oTMP.uniteWith(oL2)
    oL2.erase()
    oTMP.uniteWith(oL3)
    oL3.erase()
    if (not PnP3dACPAdapterIgnoreWallThickness):
        if OF > 0.0 or (OF == -1):
            if I1 > 0:
                o1x = ((CYLINDER(s, R=D1 / 2.0, H=L12, O=0.0)).rotateY(-90)).translate((-tL1, 0, 0))
                oTMP.subtractFrom(o1x)
                o1x.erase()
            if I2 > 0:
                o2x = ((CYLINDER(s, R=D2 / 2.0, H=L12, O=0.0)).rotateY(90)).translate((tL2, 0, 0))
                oTMP.subtractFrom(o2x)
                o2x.erase()
                return
                return
    return
    return
