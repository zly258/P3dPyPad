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


@activate(Group="Support", TooltipShort="CPBS_N_F_", TooltipLong="CPBS_N_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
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
def CPBS_N_F_(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, S=4, L31=0.0, D31=0.0, O31=0, L32=44.0, B32=20.0, D32=200.0, D42=165.0, W2=0.0, O32=0, ID='CPBS_N_F_', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if L31 == 0.0 or (L31 == -1):
        L31 = sF
    if L31 == -2:
        noLeft = 1
        L31 = None
    if L32 == 0.0:
        if L31:
            L32 = L31
        else:
            L32 = sF
    else:
        if L32 == -1:
            L32 = sF
    if L32 and L32 == -2:
        noRight = 1
        L32 = None
    if D31 <= 0.0:
        D31 = D + (sF * 2.0)
    if D32 <= 0.0:
        if D32 == -1:
            D32 = D + (sF * 2.0)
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
    Pts = CPB_CalcPts(o0, A, None, None)
    xL31 = Pts[0]
    yL31 = 0.0
    xL32 = Pts[1]
    yL32 = L32
    zL32 = 0.0
    if L31 and O31 == 0:
        xL31 = Pts[0] + L31
    else:
        if L31:
            yL31 = -L31
    if L32 and O32 == 0:
        xL32 = Pts[1] + L32
    else:
        if L32:
            yL32 = 0.0
            zL32 = -L32
    Pts = CPB_CalcPts(o0, A, None, xL32)
    sD = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True) * 0.0001
    o1 = ((CYLINDER(s, R=D / 2.0, H=sD, O=(D - sD) / 2.0)).rotateY(-90)).translate(o0.pointAt(0))
    o1.uniteWith(o0)
    o0.erase()
    o0 = o1
    if (not OF == 0.0):
        O = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF)
        o3 = ARC3DS2(s, D=O, D2=O2, R=R, A=A, S=S)
        o0.subtractFrom(o3)
        o3.erase()
        DI = O
    else:
        DI = D
        O2 = D2
    if noLeft == 0:
        oF1 = CPFLR(s, L=L31, D1=D31, D2=DI).translate((yL31, 0.0, 0.0)).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        o0.uniteWith(oF1)
        oF1.erase()
    if noRight == 0:
        if O32 == 0:
            DO = D2
        else:
            DO = O2
        oF2 = CPFWO(s, L=L32, B=B32, D1=D32, D2=DO, D3=D42, W=W2).rotateX(90.0).rotateZ(180.0).translate((yL32, 0.0, 0.0)).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        if O32 == 0:
            oC2 = ((((CYLINDER(s, R=D2 / 2.0, H=L32, O=O2 / 2.0)).rotateY(90)).translate((zL32, 0.0, 0.0))).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            oC2.uniteWith(oF2)
            oF2.erase()
            oF2 = oC2
        o0.uniteWith(oF2)
        oF2.erase()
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
