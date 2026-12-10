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


@activate(Group="Support", TooltipShort="CPBN_F_F_F_", TooltipLong="CPBN_F_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ND=LENGTH, TooltipShort="ND")
@param(NL=LENGTH, TooltipShort="NL")
@param(NOF=LENGTH, TooltipShort="NOF")
@param(NL1=LENGTH, TooltipShort="NL1")
@param(NB=LENGTH, TooltipShort="NB")
@param(ND1=LENGTH, TooltipShort="ND1")
@param(ND2=LENGTH, TooltipShort="ND2")
@param(NW=LENGTH, TooltipShort="NW")
@param(NO=INT, TooltipShort="NO")
@param(L31=LENGTH, TooltipShort="L31")
@param(B31=LENGTH, TooltipShort="B31")
@param(D31=LENGTH, TooltipShort="D31")
@param(D41=LENGTH, TooltipShort="D41")
@param(W1=LENGTH, TooltipShort="W1")
@param(O31=INT, TooltipShort="O31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B32=LENGTH, TooltipShort="B32")
@param(D32=LENGTH, TooltipShort="D32")
@param(D42=LENGTH, TooltipShort="D42")
@param(W2=LENGTH, TooltipShort="W2")
@param(O32=INT, TooltipShort="O32")
@param(ID=STRING, TooltipShort="组件标识")
def CPBN_F_F_F_(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, ND=76.1, NL=0.0, NOF=-1.0, NL1=45.0, NB=18.0, ND1=185.0, ND2=90.0, NW=0.0, NO=0, L31=44.0, B31=22.0, D31=220.0, D41=165.0, W1=0.0, O31=0, L32=44.0, B32=22.0, D32=200.0, D42=165.0, W2=0.0, O32=0, ID='CPBN_F_F_F_', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    NOF = getThickness(D=ND, OF=NOF, Ever=1)
    if PnP3dACPAdapterIgnoreWallThickness:
        NOF = 0.0
    OF = getThickness(D=D, OF=OF, Ever=1)
    if L31 == -2:
        noLeft = 1
        L31 = 0.0
    if L32 == 0.0:
        L32 = L31
    if L32 and L32 == -2:
        noRight = 1
        L32 = 0.0
    if D32 <= 0.0:
        D32 = D31
    if D42 <= 0.0:
        D42 = D41
    if B32 <= 0.0:
        B32 = B31
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    if W1 == -1:
        W1 = D + (OF * 2.0)
    else:
        if W1 <= 0.0:
            W1 = D31
    if W2 == -1:
        W2 = D2 + (OF * 2.0)
    else:
        if W2 <= 0.0:
            W2 = D32
    if NW == -1:
        NW = ND + (NOF * 2.0)
    else:
        if NW <= 0.0:
            NW = ND1
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(oA=o0, A=A, L1=None, L2=None, D=D, NL=NL)
    OF = getThickness(D=D, OF=OF, Ever=1)
    xL31 = Pts[0]
    yL31 = L31
    zL31 = 0.0
    xL32 = Pts[1]
    yL32 = L32
    zL32 = 0.0
    if L31 and O31 == 0:
        xL31 = Pts[0] + L31
    else:
        if L31:
            yL31 = 0.0
            zL31 = -L31
    if L32 and O32 == 0:
        xL32 = Pts[1] + L32
    else:
        if L32:
            yL32 = 0.0
            zL32 = -L32
    if (not OF == 0.0):
        DI1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
    else:
        DI1 = D
        DI2 = D2
    Pts = CPB_CalcPts(oA=o0, A=A, L1=xL31, L2=xL32, D=D, NL=NL)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    ox1 = None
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
        ox1 = ((CYLINDER(s, R=DI1 / 2.0, H=L31, O=0.0)).rotateY(-90)).translate((Pts[4].x(), 0.0, 0.0))
    if noRight == 0:
        if O32 == 0:
            DO = D2
        else:
            DO = DI2
        oF2 = CPFWO(s, L=L32, B=B32, D1=D32, D2=DO, D3=D42, W=W2).rotateX(90.0).rotateZ(180.0).translate((yL32, 0.0, 0.0)).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        if O32 == 0:
            oC2 = ((((CYLINDER(s, R=D2 / 2.0, H=L32, O=DI2 / 2.0)).rotateY(90)).translate((zL32, 0.0, 0.0))).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
            oC2.uniteWith(oF2)
            oF2.erase()
            oF2 = oC2
        o0.uniteWith(oF2)
        oF2.erase()
    oNx1 = None
    if ND > 0.0:
        if ND > D:
            o1 = ((CONE(s, R1=ND / 2.0, R2=D / 2.0, H=Pts[12], E=0.0)).rotateY(90)).translate((Pts[4].x() - Pts[12], Pts[4].y(), Pts[4].z()))
        else:
            o1 = ((CYLINDER(s, R=ND / 2.0, H=Pts[12], O=0.0)).rotateY(-90.0)).translate(Pts[4])
        o0.uniteWith(o1)
        o1.erase()
        noOutletET = 0
        if NL1 == -2:
            noOutletET = 1
            NL1 = 0.0
        if NW == -1:
            NW = ND + (NOF * 2.0)
        else:
            if NW <= 0.0:
                NW = ND1
        xNL31 = Pts[13].x()
        if NL1 and NO == 0:
            xNL31 = xNL31 - NL1
            Pts[13] = mPoint(xNL31, Pts[13].y(), Pts[13].z())
        if (not NOF == 0.0):
            NDI1 = getInsideDiameter(D=ND, OF=NOF, Ever=1)
        else:
            NDI1 = ND
        if noOutletET == 0:
            if NO == 0:
                NDO = ND
            else:
                NDO = NDI1
            oNF1 = CPFWO(s, L=NL1, B=NB, D1=ND1, D2=NDO, D3=ND2, W=NW).rotateX(90.0).translate((xNL31, 0.0, 0.0))
            if NO == 0:
                oNC1 = ((CYLINDER(s, R=ND / 2.0, H=NL1, O=NDI1 / 2.0)).rotateY(90)).translate((xNL31, 0.0, 0.0))
                oNC1.uniteWith(oNF1)
                oNF1.erase()
                oNF1 = oNC1
            else:
                oNx1 = ((CYLINDER(s, R=NDI1 / 2.0, H=NL1, O=0.0)).rotateY(90)).translate((xNL31, 0.0, 0.0))
            o0.uniteWith(oNF1)
            oNF1.erase()
    if OF == 0.0:
        if (not NOF == 0.0):
            pass
    o2 = ARC3D2(s, D=DI1 / 2.0, D2=DI2 / 2.0, R=R, A=A)
    arc3d2TMP = ((CYLINDER(s, R=(DO * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o2)
    o2.erase()
    o2 = arc3d2TMP
    o2 = None
    if ox1:
        if o2:
            o2.uniteWith(ox1)
            ox1.erase()
        else:
            o2 = ox1
    if oNx1:
        if o2:
            o2.uniteWith(oNx1)
            oNx1.erase()
        else:
            o2 = oNx1
    if o2 and ND > 0.0:
        if (not NOF == 0.0):
            NO = getInsideDiameter(D=ND, OF=NOF, Ever=1)
            if ND > D:
                o3 = ((CONE(s, R1=NO / 2.0, R2=DI1 / 2.0, H=Pts[12], E=0.0)).rotateY(90)).translate((Pts[4].x() - Pts[12], Pts[4].y(), Pts[4].z()))
            else:
                o3 = ((CYLINDER(s, R=NO / 2.0, H=Pts[12], O=0.0)).rotateY(-90.0)).translate(Pts[4])
            o2.uniteWith(o3)
            o3.erase()
    if o2:
        o0.subtractFrom(o2)
        o2.erase()
    if W1 >= D31:
        wA1 = 0.0
    else:
        wA1 = 90.0
    if W2 >= D32:
        wA2 = 0.0
    else:
        wA2 = 90.0
    if NW >= ND1:
        wA3 = 0.0
    else:
        wA3 = 90.0
    s.setPoint(Pts[4], Pts[6], wA1)
    s.setPoint(Pts[5], Pts[7], wA2)
    s.setPoint(Pts[13], Pts[14], wA3)
