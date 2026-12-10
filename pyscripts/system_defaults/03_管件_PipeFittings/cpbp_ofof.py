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


@activate(Group="Support", TooltipShort="CPBP_OFOF", TooltipLong="CPBP_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L21=LENGTH, TooltipShort="L21")
@param(I1=LENGTH, TooltipShort="I1")
@param(L22=LENGTH, TooltipShort="L22")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPBP_OFOF(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L1=200.0, L2=300.0, L21=30.0, I1=20.0, L22=35.0, I2=25.0, ID='CPBP_OFOF', **kw):
    noLeft = 0
    noRight = 0
    noLeftCon = 0
    noRightCon = 0
    if D2 <= 0.0:
        D2 = D
    if L1 == -2:
        noLeft = 1
        noLeftCon = 1
        L1 = None
        I1 = 0.0
    if L2 == 0.0:
        L2 = L1
    if L2 and L2 == -2:
        noRight = 1
        noRightCon = 1
        L2 = None
        I2 = 0.0
    if noLeft == 0 and L21 == -2:
        noLeftCon = 1
        L21 = None
        I1 = 0.0
    if noRight == 0:
        if L22 == 0.0:
            L22 = L21
        if L22 and L22 == -2:
            noRightCon = 1
            L22 = None
            I2 = 0.0
        else:
            if I2 <= 0.0:
                I2 = I1
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, L1, L2, I1, I2, L21, L22)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    OF = getThickness(D=D, OF=OF, Ever=1)
    O1 = 0.0
    O2 = 0.0
    if (not OF == 0.0):
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1) / 2.0
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1) / 2.0
        o1 = ARC3D2(s, D=O1, D2=O2, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    if noLeft == 0:
        if Pts[0] > 0.0:
            oL1 = (((CYLINDER(s, R=D / 2.0, H=Pts[0], O=O1)).rotateY(90.0)).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            o0.uniteWith(oL1)
            oL1.erase()
        if noLeftCon == 0:
            oL3 = CON_OF(s, D1=D, D2=0.0, L=L21, OF=OF).rotateZ(asDegrees(Pts[2])).translate(Pts[10])
            o0.uniteWith(oL3)
            oL3.erase()
    if noRight == 0:
        if Pts[1] > 0.0:
            oL2 = (((CYLINDER(s, R=D2 / 2.0, H=Pts[1], O=O2)).rotateY(90.0)).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            o0.uniteWith(oL2)
            oL2.erase()
        if noRightCon == 0:
            oL4 = CON_OF(s, D1=D2, D2=0.0, L=L22, OF=OF).rotateZ(asDegrees(Pts[3])).translate(Pts[11])
            o0.uniteWith(oL4)
            oL4.erase()
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], 0.0)
