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


@activate(Group="Support", TooltipShort="CPBT_N_F_", TooltipLong="CPBT_N_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(S=INT, TooltipShort="S")
@param(L31=LENGTH, TooltipShort="L31")
@param(D31=LENGTH, TooltipShort="D31")
@param(O31=INT, TooltipShort="O31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B32=LENGTH, TooltipShort="B32")
@param(D32=LENGTH, TooltipShort="D32")
@param(D42=LENGTH, TooltipShort="D42")
@param(W2=LENGTH, TooltipShort="W2")
@param(O32=INT, TooltipShort="O32")
@param(ID=STRING, TooltipShort="组件标识")
def CPBT_N_F_(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L1=200.0, L2=300.0, S=4, L31=0.0, D31=0.0, O31=0, L32=44.0, B32=20.0, D32=200.0, D42=165.0, W2=0.0, O32=0, ID='CPBT_N_F_', **kw):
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
    if L2:
        if (not L2 == -2):
            pass
    if (not L2):
        noRight = 1
        noRightCon = 1
        L2 = None
    if (not L2):
        L32 = -2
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
    if noRight == 0 and L32 and L32 == -2:
        noRightCon = 1
        L32 = 0.0
    if D31 <= 0.0:
        D31 = D + (sF * 2.0)
    if D32 <= 0.0:
        if D32 == -1:
            D32 = D2 + (sF * 2.0)
        else:
            D32 = D31
    if S == 0:
        S = 4
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    if W2 == -1:
        W2 = D2 + (OF * 2.0)
    else:
        if W2 <= 0.0:
            W2 = D32
    o0 = ARC3DS2(s, D=D, D2=D2, R=R, A=A, S=S)
    Pts = CPB_CalcPts(o0, A, L1, L2, 0.0, 0.0)
    xL31 = L1
    yL31 = Pts[0]
    xL32 = L2
    yL32 = Pts[1]
    if L31 and O31 == 0:
        xL31 = xL31 + L31
    else:
        if L31:
            yL31 = yL31 - L31
    if L32 and O32 == 0:
        xL32 = xL32 + L32
    else:
        if L32:
            yL32 = yL32 - L32
    if (not OF == 0.0):
        DI = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF)
        O = DI
    else:
        O = 0.0
        DI = D
        O2 = D2
    Pts = CPB_CalcPts(o0, A, xL31, xL32)
    sD = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True) * 0.0001
    o1 = ((CYLINDER(s, R=D / 2.0, H=sD, O=(D - sD) / 2.0)).rotateY(-90)).translate(o0.pointAt(0))
    o1.uniteWith(o0)
    o0.erase()
    o0 = o1
    if noLeft == 0:
        if Pts[0] > 0.0:
            oL1 = (((CYLINDER(s, R=D / 2.0, H=Pts[0], O=DI / 2.0)).rotateY(90.0)).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            o0.uniteWith(oL1)
            oL1.erase()
        if noLeftCon == 0:
            oL3 = CPFLR(s, L=L31, D1=D31, D2=DI).translate((yL31, 0.0, 0.0)).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
            o0.uniteWith(oL3)
            oL3.erase()
    if noRight == 0:
        if noRightCon == 0:
            if O32 == 0:
                DO = D2
            else:
                DO = O2
            oF2 = CPFWO(s, L=L32, B=B32, D1=D32, D2=DO, D3=D42, W=W2).rotateX(90.0).rotateZ(180.0).translate((Pts[1], 0.0, 0.0)).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        if Pts[1] > 0.0:
            oL2 = (((CYLINDER(s, R=D2 / 2.0, H=Pts[1], O=O2 / 2.0)).rotateY(90.0)).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            if noRightCon == 0:
                oL2.uniteWith(oF2)
                oF2.erase()
            o0.uniteWith(oL2)
            oL2.erase()
    if (not OF == 0.0):
        o3 = ARC3DS2(s, D=DI, D2=O2, R=R, A=A, S=S)
        o0.subtractFrom(o3)
        o3.erase()
    if W2 >= D32:
        wA2 = 0.0
    else:
        wA2 = 90.0
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], wA2)
