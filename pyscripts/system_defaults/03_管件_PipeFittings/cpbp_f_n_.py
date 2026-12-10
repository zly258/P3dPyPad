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
from varmain.flangesub.cpflr import *
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPBP_F_N_", TooltipLong="CPBP_F_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L31=LENGTH, TooltipShort="L31")
@param(B31=LENGTH, TooltipShort="B31")
@param(D31=LENGTH, TooltipShort="D31")
@param(D41=LENGTH, TooltipShort="D41")
@param(W1=LENGTH, TooltipShort="W1")
@param(O31=INT, TooltipShort="O31")
@param(L32=LENGTH, TooltipShort="L32")
@param(D32=LENGTH, TooltipShort="D32")
@param(O32=INT, TooltipShort="O32")
@param(ID=STRING, TooltipShort="组件标识")
def CPBP_F_N_(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L1=200.0, L2=300.0, L31=44.0, B31=20.0, D31=220.0, D41=165.0, W1=0.0, O31=0, L32=0.0, D32=0.0, O32=0, ID='CPBP_F_N_', **kw):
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
        L31 = -2
    if noLeft == 0 and L31 == -2:
        noLeftCon = 1
        L31 = 0.0
    if W1 == -1:
        W1 = D + (OF * 2.0)
    else:
        if W1 <= 0.0:
            W1 = D31
    if L2 and L2 == -2:
        noRight = 1
        noRightCon = 1
        L2 = None
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if noLeft == 0:
        if L31 == 0.0 or (L31 == -1):
            L31 = sF
        if L31 == -2:
            noLeftCon = 1
            L31 = None
    else:
        L31 = None
        noLeftCon = 1
    if noRight == 0:
        if L32 == 0.0:
            L32 = sF
        else:
            if L32 == -1:
                L32 = sF
        if L32 and L32 == -2:
            noRightCon = 1
            L32 = None
    else:
        L32 = None
        noRightCon = 1
    if D31 <= 0.0:
        D31 = D + (sF * 2.0)
    if D32 <= 0.0:
        D32 = D2 + (sF * 2.0)
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, L1, L2, 0.0, 0.0)
    xL31 = L1
    xL32 = L2
    if xL31 and L31 and O31 == 0:
        xL31 = xL31 + L31
    xL32 = L2
    yL32 = Pts[1]
    if L32 and O32 == 0:
        xL32 = xL32 + L32
    else:
        if L32:
            yL32 = yL32 - L32
    O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
    Pts = CPB_CalcPts(o0, A, xL31, xL32)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if (not OF == 0.0):
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        o3 = ARC3D2(s, D=O1 / 2.0, D2=O2 / 2.0, R=R, A=A)
        o0.subtractFrom(o3)
        o3.erase()
        DI1 = O1
        DI2 = O2
    else:
        DI1 = D
        DI2 = D2
    if noLeft == 0:
        if noLeftCon == 0:
            if O31 == 0:
                DO = D
            else:
                DO = DI1
            oF1 = CPFWO(s, L=L31, B=B31, D1=D31, D2=DO, D3=D41, W=W1).rotateX(90.0).rotateZ(180.0).translate((Pts[0], 0.0, 0.0)).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        if Pts[0] > 0.0:
            oL1 = (((CYLINDER(s, R=D / 2.0, H=Pts[0], O=O1 / 2.0)).rotateY(90.0)).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            if noLeftCon == 0:
                oL1.uniteWith(oF1)
                oF1.erase()
            o0.uniteWith(oL1)
            oL1.erase()
    if noRight == 0:
        if Pts[1] > 0.0:
            oL2 = (((CYLINDER(s, R=D2 / 2.0, H=Pts[1], O=DI2 / 2.0)).rotateY(90.0)).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            o0.uniteWith(oL2)
            oL2.erase()
        if noRightCon == 0:
            oL4 = CPFLR(s, L=L32, D1=D32, D2=DI2).translate((yL32, 0.0, 0.0)).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
            o0.uniteWith(oL4)
            oL4.erase()
    if (not OF == 0.0):
        o3 = ARC3D2(s, D=DI1 / 2.0, D2=DI2 / 2.0, R=R, A=A)
        o0.subtractFrom(o3)
        o3.erase()
    if W1 >= D31:
        wA1 = 0.0
    else:
        wA1 = 90.0
    s.setPoint(Pts[4], Pts[6], wA1)
    s.setPoint(Pts[5], Pts[7], 0.0)
