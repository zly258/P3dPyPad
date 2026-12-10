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
from varmain.arcsub.cpb_util import *


@activate(Group="Support", TooltipShort="CPJC", TooltipLong="CPJC", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJC(s, D1=114.3, D2=0.0, L1=0.0, L2=0.0, OF=-1.0, I1=0.0, I2=0.0, ID='CPJC', **kw):
    if D2 <= 0.0:
        D2 = D1
    o0 = CPJC_Sub(s, D1=D1, D2=D2, L1=L1, L2=L2, I1=I1, I2=I2)
    pD0 = o0.directionAt(0)
    pD1 = o0.directionAt(1)
    pT0 = o0.pointAt(0)
    pT1 = o0.pointAt(1)
    arc3d2TMP = ((CYLINDER(s, R=(D1 * 0.01) / 2.0, H=D1 * 0.01)).rotateY(-90.0)).translate(pT0)
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if (not OF == 0.0):
        OF = getThickness(D=D1, OF=OF)
        o1 = CPJC_Sub(s, D1=D1, D2=D2, L1=L1, L2=L2, OF=OF, I1=I1, I2=I2)
        o0.subtractFrom(o1)
        o1.erase()
    s.setPoint(pT0, pD0)
    s.setPoint(pT1, pD1)


def CPJC_Sub(s, D1=114.3, D2=0.0, L1=0.0, L2=0.0, OF=0.0, I1=0.0, I2=0.0, ID='CPJC_Sub', **kw):
    if D2 <= 0.0:
        D2 = D1
    A1 = 60.0
    Lx = sin(asRadiants(A1)) * (D1 + D2)
    if L1 <= 0.0:
        L1 = Lx
    if L2 <= 0.0:
        L2 = L1
    if L1 <= L2:
        L0 = L1
    else:
        L0 = L2
    if Lx < L0:
        L0 = Lx
    R1 = D1 / 2.0
    R2 = (D1 + D2) / 2.0
    OF = getThickness(D=D1, OF=OF)
    A1 = None
    LO = L0
    mult = 1.1
    multD = 0.9
    xD = D1
    if A1 == None:
        try:
            R3 = R1 * mult
            A1 = asDegrees(asin((LO * 2.0) / ((R2 + R3) * 2.0)))
        except ValueError:
            try:
                R3 = R2
                A1 = asDegrees(asin((LO * 2.0) / ((R2 + R3) * 2.0)))
            except ValueError:
                A1 = None
                mult = mult + 0.1
        H0 = R3 - ((R3 + R2) * cos(asRadiants(A1)))
        if H0 > 0.0:
            mult = 1.1
            xD = xD * multD
            R2 = (D2 + xD) / 2.0
            A1 = None
            multD = multD - 0.1
        while True:
            try:
                R3 = R1 * mult
                A1 = asDegrees(asin((LO * 2.0) / ((R2 + R3) * 2.0)))
            except ValueError:
                try:
                    R3 = R2
                    A1 = asDegrees(asin((LO * 2.0) / ((R2 + R3) * 2.0)))
                except ValueError:
                    A1 = None
                    mult = mult + 0.1
            H0 = R3 - ((R3 + R2) * cos(asRadiants(A1)))
            if H0 > 0.0:
                mult = 1.1
                xD = xD * multD
                R2 = (D2 + xD) / 2.0
                A1 = None
                multD = multD - 0.1
            if not (A1 == None):
                break
    A2 = 180.0 - ((90.0 - A1) * 2.0)
    if OF:
        R4 = R1 - OF
        R5 = (D2 / 2.0) + OF
    else:
        R4 = R1
        R5 = D2 / 2.0
    o0 = ARC3D2_(s, D=R4, D2=R4, R=R3, A=A1).rotateY(180.0).rotateX(90.0)
    o1 = ((ARC3D2_(s, D=R4, D2=R4, R=R2, A=A2).rotateZ(-(180.0 - A1))).rotateX(90.0)).rotateZ(180.0)
    o2 = None
    o3 = ARC3D2_(s, D=R4, D2=R4, R=R3, A=A1).rotateX(90.0)
    Pts0 = CPB_CalcPts(oA=o0, A=A1, L1=None, L2=None)
    p0 = Pts0[5]
    Pts1 = CPB_CalcPts(oA=o1, A=A2, L1=None, L2=None)
    p1 = Pts1[4]
    tX = abs(p0.x()) + abs(p1.x())
    tZ = abs(p0.z()) + abs(p1.z())
    o0.translate((-tX, 0.0, 0.0))
    o1.translate((0.0, 0.0, tZ))
    o3.translate((tX, 0.0, 0.0))
    o4 = None
    o5 = None
    if LO < L1:
        o4 = ((CYLINDER(s, R=R4, H=L1 - LO)).rotateY(-90.0)).translate((-LO, 0.0, 0.0))
    if LO < L2:
        o5 = ((CYLINDER(s, R=R4, H=L2 - LO)).rotateY(90.0)).translate((LO, 0.0, 0.0))
    arc3d2TMP = (((CYLINDER(s, R=(R4 * 0.01) / 2.0, H=R4 * 0.01)).rotateY(-90.0)).translate(Pts0[8])).translate((-tX, 0.0, 0.0))
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    o0.uniteWith(o1)
    o1.erase()
    if o2:
        o0.uniteWith(o2)
        o2.erase()
    o0.uniteWith(o3)
    o3.erase()
    if o4:
        o0.uniteWith(o4)
        o4.erase()
    if o5:
        o0.uniteWith(o5)
        o5.erase()
    L3 = R4 * 2.0
    L4 = L3 * 2.0
    L5 = LO * 2.0
    R6 = ((pow(LO, 2) + pow(R4, 2)) - pow(R5, 2)) / (((2 * R5) + R4) + (D1 / 2.0))
    xH = R5 * (sin(acos(LO / (R6 + R5))))
    o6 = CYLINDER(s, R=R6, H=L4).rotateX(90.0).translate((-LO, L3, R6 - R4))
    o7 = CYLINDER(s, R=R6, H=L4).rotateX(90.0).translate((LO, L3, R6 - R4))
    o8 = CYLINDER(s, R=R5, H=L4).rotateX(90.0).translate((0.0, L3, 0.0))
    o9 = (BOX(s, L=L4, W=R4 + xH, H=L5)).translate((0.0, 0.0, (-(R4 / 2.0)) + (xH / 2.0)))
    o8.uniteWith(o9)
    o9.erase()
    o8.subtractFrom(o6)
    o6.erase()
    o8.subtractFrom(o7)
    o7.erase()
    o0.subtractFrom(o8)
    o8.erase()
    s.setPoint((-L1 - I1, 0, 0), (-1, 0, 0))
    s.setPoint((L2 + I2, 0, 0), (1, 0, 0))
