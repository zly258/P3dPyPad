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


@activate(Group="Support", TooltipShort="CPB_F_OF", TooltipLong="CPB_F_OF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L31=LENGTH, TooltipShort="L31")
@param(B31=LENGTH, TooltipShort="B31")
@param(D31=LENGTH, TooltipShort="D31")
@param(D41=LENGTH, TooltipShort="D41")
@param(W1=LENGTH, TooltipShort="W1")
@param(O31=INT, TooltipShort="O31")
@param(L2=LENGTH, TooltipShort="L2")
@param(I=LENGTH, TooltipShort="I")
@param(ID=STRING, TooltipShort="组件标识")
def CPB_F_OF(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L31=44.0, B31=20.0, D31=220.0, D41=165.0, W1=0.0, O31=0, L2=195.0, I=20.0, ID='CPB_F_OF', **kw):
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
    if L2 and L2 == -2:
        noRight = 1
        L2 = None
        I = 0.0
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, None, L2, 0.0, I)
    OF = getThickness(D=D, OF=OF, Ever=1)
    xL31 = Pts[0]
    yL31 = L31
    zL31 = 0.0
    if L31 and O31 == 0:
        xL31 = Pts[0] + L31
    else:
        if L31:
            yL31 = 0.0
            zL31 = -L31
    if OF > 0.0:
        DI1 = getInsideDiameter(D=D, OF=OF, Ever=1)
    else:
        DI1 = D
    Pts = CPB_CalcPts(o0, A, xL31, L2, 0.0, I)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if noLeft == 0:
        if O31 == 0:
            DO = D
        else:
            DO = DI1
        oF1 = CPFWO(s, L=L31, B=B31, D1=D31, D2=DO, D3=D41, W=W1).rotateX(90.0).rotateZ(180.0).translate((yL31, 0.0, 0.0)).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        if O31 == 0:
            oC1 = ((((CYLINDER(s, R=D / 2.0, H=L31, O=DI1 / 2.0)).rotateY(90)).translate((zL31, 0.0, 0.0))).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
            oC1.uniteWith(oF1)
            oF1.erase()
            oF1 = oC1
        o0.uniteWith(oF1)
        oF1.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D2, D2=0.0, L=Pts[1], OF=OF).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        o0.uniteWith(oL2)
        oL2.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        o1 = ARC3D2(s, D=O1 / 2.0, D2=O2 / 2.0, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    if W1 >= D31:
        wA1 = 0.0
    else:
        wA1 = 90.0
    s.setPoint(Pts[4], Pts[6], wA1)
    s.setPoint(Pts[5], Pts[7], 0.0)
