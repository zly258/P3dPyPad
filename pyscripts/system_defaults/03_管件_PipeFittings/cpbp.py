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


@activate(Group="Support", TooltipShort="CPBP", TooltipLong="CPBP", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(ID=STRING, TooltipShort="组件标识")
def CPBP(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L1=200.0, L2=300.0, ID='CPBP', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if L2 == 0.0:
        L2 = L1
    if L1 == -2 or areEqual(R, L1):
        noLeft = 1
        L1 = None
    if L2:
        if (not L2 == -2):
            pass
    if areEqual(R, L2):
        noRight = 1
        L2 = None
    if A < 180.0:
        sLen = ((R * (sqrt(2.0 * (1 - cos(asRadiants(A)))))) * (sin(asRadiants(A / 2.0)))) / (sin(asRadiants(180.0 - A)))
    else:
        sLen = R
    if L1 and L1 > 0.0 and sLen > L1:
        R = L1
    if L2 and L2 > 0.0 and sLen > L2:
        R = L2
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, L1, L2, 0.0, 0.0)
    OF = getThickness(D=D, OF=OF)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if (not OF == 0.0):
        O1 = getInsideDiameter(D=D, OF=OF) / 2.0
        O2 = getInsideDiameter(D=D2, OF=OF) / 2.0
        o1 = ARC3D2(s, D=O1, D2=O2, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    else:
        O1 = 0.0
        O2 = 0.0
    if noLeft == 0:
        if (not areEqual(0.0, Pts[0])):
            oL1 = (((CYLINDER(s, R=D / 2.0, H=Pts[0], O=O1)).rotateY(90.0)).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            o0.uniteWith(oL1)
            oL1.erase()
    if noRight == 0:
        if (not areEqual(0.0, Pts[1])):
            oL2 = (((CYLINDER(s, R=D2 / 2.0, H=Pts[1], O=O2)).rotateY(90.0)).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            o0.uniteWith(oL2)
            oL2.erase()
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], 0.0)
