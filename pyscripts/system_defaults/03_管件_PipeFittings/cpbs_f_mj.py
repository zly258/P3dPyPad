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
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPBS_F_MJ", TooltipLong="CPBS_F_MJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(S=INT, TooltipShort="S")
@param(L31=LENGTH, TooltipShort="L31")
@param(B31=LENGTH, TooltipShort="B31")
@param(D31=LENGTH, TooltipShort="D31")
@param(D41=LENGTH, TooltipShort="D41")
@param(W1=LENGTH, TooltipShort="W1")
@param(O31=INT, TooltipShort="O31")
@param(L2=LENGTH, TooltipShort="L2")
@param(I=LENGTH, TooltipShort="I")
@param(ID=STRING, TooltipShort="组件标识")
def CPBS_F_MJ(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, S=4, L31=44.0, B31=20.0, D31=220.0, D41=165.0, W1=0.0, O31=0, L2=195.0, I=20.0, ID='CPBS_F_MJ', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if L31 == -2:
        noLeft = 1
        L31 = 0.0
    if W1 == -1:
        W1 = D + (OF * 2.0)
    else:
        if W1 <= 0.0:
            W1 = D31
    if L2 == 0.0:
        L2 = L1
    if L2 and L2 == -2:
        noRight = 1
        L2 = None
    if S == 0:
        S = 4
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3DS2(s, D=D, D2=D2, R=R, A=A, S=S)
    Pts = CPB_CalcPts(o0, A, None, None)
    xL31 = Pts[0]
    yL31 = L31
    zL31 = 0.0
    if L31 and O31 == 0:
        xL31 = Pts[0] + L31
    else:
        if L31:
            yL31 = 0.0
            zL31 = -L31
    OF = getThickness(D=D, OF=OF, Ever=1)
    if (not OF == 0.0):
        DI = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF)
    else:
        DI = D
        O2 = D2
    Pts = CPB_CalcPts(oA=o0, A=A, L1=xL31, L2=L2, I1=0.0, I2=I)
    sD = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=True) * 0.0001
    o1 = ((CYLINDER(s, R=D / 2.0, H=sD, O=(D - sD) / 2.0)).rotateY(-90)).translate(o0.pointAt(0))
    o1.uniteWith(o0)
    o0.erase()
    o0 = o1
    if (not OF == 0.0):
        O = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF)
        o1 = ARC3DS2(s, D=O, D2=O2, R=R, A=A, S=S)
        o0.subtractFrom(o1)
        o1.erase()
    if noLeft == 0:
        if O31 == 0:
            DO = D
        else:
            DO = DI
        oF1 = CPFWO(s, L=L31, B=B31, D1=D31, D2=DO, D3=D41, W=W1).rotateX(90.0).rotateZ(180.0).translate((yL31, 0.0, 0.0)).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        if O31 == 0:
            oC1 = ((((CYLINDER(s, R=D / 2.0, H=L31, O=DI / 2.0)).rotateY(90)).translate((zL31, 0.0, 0.0))).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            oC1.uniteWith(oF1)
            oF1.erase()
            oF1 = oC1
        o0.uniteWith(oF1)
        oF1.erase()
    if noRight == 0:
        oL2 = CON_MJ(s, D1=D2, D2=0.0, L=Pts[1], OF=OF).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        o0.uniteWith(oL2)
        oL2.erase()
    if (not OF == 0.0):
        o3 = ARC3DS2(s, D=DI, D2=O2, R=R, A=A, S=S)
        o0.subtractFrom(o3)
        o3.erase()
    if W1 >= D31:
        wA1 = 0.0
    else:
        wA1 = 90.0
    s.setPoint(Pts[4], Pts[6], wA1)
    s.setPoint(Pts[5], Pts[7], 0.0)
