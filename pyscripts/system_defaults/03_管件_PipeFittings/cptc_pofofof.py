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
from varmain.teesub.cptcsub.cptc import *


@activate(Group="Support", TooltipShort="CPTC_POFOFOF", TooltipLong="CPTC_POFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTC_POFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=105.0, L2=0.0, L3=0.0, L4=0.0, I1=20.0, I2=20.0, I3=20.0, A=90.0, OF=-1.0, ID='CPTC_POFOFOF', **kw):
    OF = getThickness(D=D1, OF=OF, Ever=1)
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if D4 == 0.0:
        D4 = D1
    Lx = 2.0 * (sin(asRadiants(60.0)) * (D3 + D4))
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = Lx
    if L4 <= 0.0:
        L4 = L3 / 2.0
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    D1 = D1 + (getThickness(D1, OF=OF, Ever=1) * 2.0)
    D2 = D2 + (getThickness(D2, OF=OF, Ever=1) * 2.0)
    D3 = D3 + (getThickness(D3, OF=OF, Ever=1) * 2.0)
    o0 = CPTC(s, D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, I1=0.0, I2=0.0, I3=0.0, A=A, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    o1 = (CYLINDER(s, R=D1 / 2.0, H=I1, O=(D1 / 2.0) - OF)).rotateY(90)
    pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(L1, 0, 0)
    o1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    o2 = (CYLINDER(s, R=D2 / 2.0, H=I2, O=(D2 / 2.0) - OF)).rotateY(90)
    pP2 = mTransform().rotateZ(pD2.theta()) * mPoint(L2, 0, 0)
    o2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    o3 = (CYLINDER(s, R=D3 / 2.0, H=I3, O=(D3 / 2.0) - OF)).rotateY(90)
    pP3 = mTransform().rotateZ(pD3.theta()) * mPoint(L3, 0, 0)
    o3.rotateZ(asDegrees(pD3.theta())).translate(pP3)
    pD1 = o0.directionAt(0)
    pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(L1, 0, 0)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    oTMP.uniteWith(o1)
    o1.erase()
    oTMP.uniteWith(o2)
    o2.erase()
    oTMP.uniteWith(o3)
    o3.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
