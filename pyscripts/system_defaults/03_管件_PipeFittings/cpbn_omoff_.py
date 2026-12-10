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


@activate(Group="Support", TooltipShort="CPBN_OMOFF_", TooltipLong="CPBN_OMOFF_", LengthUnit="mm", Ports=1)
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
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I=LENGTH, TooltipShort="I")
@param(ID=STRING, TooltipShort="组件标识")
def CPBN_OMOFF_(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, ND=76.1, NL=0.0, NOF=-1.0, NL1=45.0, NB=18.0, ND1=185.0, ND2=90.0, NW=0.0, NO=0, L1=195.0, L2=195.0, I=20.0, ID='CPBN_OMOFF_', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    NOF = getThickness(D=ND, OF=NOF, Ever=1)
    if PnP3dACPAdapterIgnoreWallThickness:
        NOF = 0.0
    if L1 == -2:
        noLeft = 1
        L1 = None
    if L2 == 0.0:
        L2 = L1
    if L2 and L2 == -2:
        noRight = 1
        L2 = None
        I = 0.0
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    if NW == -1:
        NW = ND + (NOF * 2.0)
    else:
        if NW <= 0.0:
            NW = ND1
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(oA=o0, A=A, L1=L1, L2=L2, I1=0.0, I2=I, D=D, NL=NL)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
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
    O1 = 0.0
    O2 = 0.0
    OF = getThickness(D=D, OF=OF, Ever=1)
    if OF == 0.0:
        if (not NOF == 0.0):
            pass
    O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
    O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
    o2 = ARC3D2(s, D=O1 / 2.0, D2=O2 / 2.0, R=R, A=A)
    arc3d2TMP = ((CYLINDER(s, R=(O1 * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o2)
    o2.erase()
    o2 = arc3d2TMP
    o2 = None
    if ND > 0.0:
        if (not NOF == 0.0):
            NO = getInsideDiameter(D=ND, OF=NOF, Ever=1)
            if ND > D:
                o3 = ((CONE(s, R1=NO / 2.0, R2=O / 2.0, H=Pts[12], E=0.0)).rotateY(90)).translate((Pts[4].x() - Pts[12], Pts[4].y(), Pts[4].z()))
            else:
                o3 = ((CYLINDER(s, R=NO / 2.0, H=Pts[12], O=0.0)).rotateY(-90.0)).translate(Pts[4])
            o2.uniteWith(o3)
            o3.erase()
    if (not OF == 0.0):
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        o1 = ARC3D2(s, D=O1 / 2.0, D2=O2 / 2.0, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    if noLeft == 0:
        oL1 = CON_OM(s, D1=D, D2=0.0, L=Pts[0], OF=OF).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        o0.uniteWith(oL1)
        oL1.erase()
        if OF > 0.0:
            if (not O1):
                O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
            o4 = ((CYLINDER(s, R=O1 / 2.0, H=Pts[0], O=0.0)).rotateY(90.0)).translate(Pts[8])
            if o2:
                o2.uniteWith(o4)
                o4.erase()
            else:
                o2 = o4
    if noRight == 0:
        oL2 = CON_OF(s, D1=D2, D2=0.0, L=Pts[1], OF=OF).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        o0.uniteWith(oL2)
        oL2.erase()
    if oNx1:
        if o2:
            o2.uniteWith(oNx1)
            oNx1.erase()
        else:
            o2 = oNx1
    if o2:
        o0.subtractFrom(o2)
        o2.erase()
    if NW >= ND1:
        wA3 = 0.0
    else:
        wA3 = 90.0
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], 0.0)
    s.setPoint(Pts[13], Pts[14], wA3)
