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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *


@activate(Group="Support", TooltipShort="CPMDD", TooltipLong="CPMDD", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H1=LENGTH, TooltipShort="H1")
@param(R2=LENGTH, TooltipShort="R2")
@param(E=LENGTH, TooltipShort="E")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDD(s, D=114.3, L=500.0, H1=0.0, R2=150.0, E=0.0, OF=-1.0, ID='CPMDD', **kw):
    if H1 <= 0.0:
        H1 = L / 2.0
    H2 = L - H1
    if R2 <= 0.0:
        R2 = D * 1.5
    if E <= 0.0:
        E = D * 1.25
    pR = R2 / 2.0
    bA = 60.0
    rA1 = 90.0 - (asDegrees(asin(E / R2)))
    o1 = CPMDD_Sub(s, D=D, R2=R2, E=E)
    o1L = o1.pointAt(1).x() - o1.pointAt(0).x()
    pH1 = H1 - (o1L / 2.0)
    o0 = (CYLINDER(s, R=D / 2.0, H=pH1, O=0.0)).rotateY(90.0)
    o1.translate((pH1, 0.0, 0.0))
    pH2 = H2 - (o1L / 2.0)
    o2 = ((CYLINDER(s, R=D / 2.0, H=pH2, O=0.0)).rotateY(90.0)).translate((L - pH2, 0.0, E))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    OF = getThickness(D=D, OF=OF)
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        s1 = CPMDD_Sub(s, D=O1, R2=R2, E=E)
        s0 = (CYLINDER(s, R=O1 / 2.0, H=pH1, O=0.0)).rotateY(90.0)
        s1.translate((pH1, 0.0, 0.0))
        s2 = ((CYLINDER(s, R=O1 / 2.0, H=pH2, O=0.0)).rotateY(90.0)).translate((L - pH2, 0.0, E))
        s0.uniteWith(s1)
        s1.erase()
        s0.uniteWith(s2)
        s2.erase()
        o0.subtractFrom(s0)
        s0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, E), (1.0, 0.0, 0.0), 0.0)


def CPMDD_Sub(s, D=114.3, R2=0.0, E=0.0, ID='CPMDD_Sub', **kw):
    if R2 <= 0.0:
        R2 = D * 1.5
    if E <= 0.0:
        E = D * 1.25
    pR = R2 / 2.0
    bA = 60.0
    rA1 = 90.0 - (asDegrees(asin(E / R2)))
    o1 = ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=bA)
    o1.translate((-o1.pointAt(0).x(), 0.0, 0.0)).rotateY(180.0).rotateX(rA1)
    p21 = mTransform().translate((-o1.pointAt(0).x(), 0.0, 0.0)).rotateY(asRadiants(180.0)).rotateX(asRadiants(rA1)) * o1.pointAt(1)
    o2 = ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=bA)
    o2.translate((-o2.pointAt(0).x(), 0.0, 0.0)).rotateX(180.0).rotateX(rA1)
    p22 = mTransform().translate((-o2.pointAt(0).x(), 0.0, 0.0)).rotateX(asRadiants(180.0)).rotateX(asRadiants(rA1)) * o2.pointAt(1)
    o2.translate(p21 - p22)
    p23 = (mTransform().translate((-o2.pointAt(0).x(), 0.0, 0.0)).rotateX(asRadiants(180.0)).rotateX(asRadiants(rA1)).translate(p21 - p22)) * o2.pointAt(0)
    o3 = (((ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=180.0)).rotateX(180.0)).rotateY(180.0)).translate((pR, 0.0, 0.0))
    rA2 = asDegrees(asin(((E / 2.0) - p23.z()) / R2))
    o3.rotateX(-rA2).translate(p23)
    p24 = mTransform().rotateX(asRadiants(180.0)).rotateY(asRadiants(180.0)).translate((pR, 0.0, 0.0)).rotateX(-asRadiants(rA2)).translate(p23) * o3.pointAt(1)
    o4 = (((ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=180.0)).translate((-pR, 0.0, 0.0))).rotateX(rA2)).translate(p24)
    p25 = mTransform().translate((-pR, 0.0, 0.0)).rotateX(asRadiants(rA2)).translate(p24) * o4.pointAt(1)
    o5 = ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=bA)
    o5.translate((-o5.pointAt(0).x(), 0.0, 0.0)).rotateZ(180.0).rotateX(-rA1).translate(p25)
    p25 = mTransform().translate((-o5.pointAt(0).x(), 0.0, 0.0)).rotateZ(asRadiants(180.0)).rotateX(-asRadiants(rA1)).translate(p25) * o5.pointAt(1)
    o6 = ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=bA)
    o6.translate((-o6.pointAt(0).x(), 0.0, 0.0)).rotateY(180.0).rotateZ(-bA).rotateX(-rA1).translate(p25)
    p26 = mTransform().translate((-o2.pointAt(0).x(), 0.0, 0.0)).rotateY(asRadiants(180.0)).rotateZ(-asRadiants(bA)).rotateX(-asRadiants(rA1)).translate(p25) * o6.pointAt(1)
    o1.uniteWith(o2)
    o2.erase()
    o1.uniteWith(o3)
    o3.erase()
    o1.uniteWith(o4)
    o4.erase()
    o1.uniteWith(o5)
    o5.erase()
    o1.uniteWith(o6)
    o6.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((p26.x(), p26.y(), p26.z()), (1.0, 0.0, 0.0), 0.0)
