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
from varmain.divsub.cste_t import *


@activate(Group="Support", TooltipShort="CPBD_POFOF", TooltipLong="CPBD_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(DFH=LENGTH, TooltipShort="DFH")
@param(DFD=LENGTH, TooltipShort="DFD")
@param(DFT=INT, TooltipShort="DFT")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPBD_POFOF(s, D=114.3, D2=0.0, R=175.0, A=90.0, DFH=0.0, DFD=0.0, DFT=0, OF=-1.0, L1=195.0, I1=20.0, L2=195.0, I2=20.0, ID='CPBD_POFOF', **kw):
    noLeft = 0
    noRight = 0
    if D2 <= 0.0:
        D2 = D
    if L1 == -2:
        noLeft = 1
        L1 = None
        I1 = 0.0
    if L2 == 0.0:
        L2 = L1
    if L2 and L2 == -2:
        noRight = 1
        L2 = None
    if L2:
        if I2 <= 0.0:
            I2 = I1
    else:
        I2 = 0.0
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    OF = getThickness(D=D, OF=OF, Ever=1)
    o0 = ARC3D2(s, D=(D / 2.0) + OF, D2=(D2 / 2.0) + OF, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, L1, L2, I1, I2)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if noLeft == 0:
        oL1 = (((CYLINDER(s, R=(D / 2.0) + OF, O=D / 2.0, H=Pts[0])).rotateY(90)).rotateZ(asDegrees(Pts[2]))).translate(Pts[8])
        o0.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = (((CYLINDER(s, R=(D2 / 2.0) + OF, O=D2 / 2.0, H=Pts[0])).rotateY(90)).rotateZ(asDegrees(Pts[3]))).translate(Pts[9])
        o0.uniteWith(oL2)
        oL2.erase()
    if DFH <= 0.0:
        DFH = D + D2
    if DFD <= 0.0:
        DFD = D
    if D2 <= D:
        xR = D2 / 2.0
    else:
        xR = D / 2.0
    sPY = (sqrt((pow(R + xR, 2.0)) - (pow(R * (tan(asRadiants(A) / 2.0)), 2.0)))) - R
    sH = DFH - sPY
    sT = DFD * 0.1
    stH = xR
    if DFD <= (xR * 2.0):
        stH = DFD / 2.0
    oD2 = None
    if DFT == 0 or (DFT == 1):
        stT2 = sT / 2.0
        stH = sqrt(pow(stH, 2.0) - (pow(sT / 2.0, 2.0)))
        sPX = (sqrt((pow(R + xR, 2.0)) - (pow((R * (tan(asRadiants(A) / 2.0))) + stH, 2.0)))) - R
        oD1 = (CSTE_T(s, H=stH + stT2, W=stH * 2.0, L=DFH - sPX, T=sT)).translate((0, (stH / 2.0) - (stT2 / 2.0), -DFH))
        oD3 = ((CSTE_T(s, H=(stH + stT2) + sPX, W=stH * 2.0, L=DFH - sPX, T=sT)).translate((0, (stH / 2.0) - (stT2 / 2.0), -DFH))).rotateZ(180.0)
        if DFT == 0:
            oD2 = ((CYLINDER(s, R=DFD / 2.0, H=sT)).rotateX(180.0)).translate((0, 0, -(DFH - sT)))
        else:
            if DFT == 1:
                oD2 = BOX(s, L=DFD, W=DFD, H=sT).rotateX(-90).rotateY(-90).translate((0.0, 0.0, -(DFH - (sT / 2.0))))
        oD2.uniteWith(oD1)
        oD1.erase()
        oD1 = oD2
        oD2 = oD3
    if DFT == 2:
        oD1 = (CYLINDER(s, R=sT / 2.0, H=sH + (sT / 2.0))).translate((0.0, 0.0, ((sT / 2.0) - sH) - sPY))
        oD2 = ((CYLINDER(s, R=DFD / 2.0, H=sT)).rotateX(180.0)).translate((0, 0, -(DFH - sT)))
    else:
        if DFT == 3:
            oD1 = (CYLINDER(s, R=sT / 2.0, H=sH + (sT / 2.0))).translate((0.0, 0.0, ((sT / 2.0) - sH) - sPY))
            oD2 = BOX(s, L=DFD, W=DFD, H=sT).rotateX(-90).rotateY(-90).translate((0.0, 0.0, -(DFH - (sT / 2.0))))
        else:
            if DFT == 4:
                oD1 = (CONE(s, R1=DFD / 2.0, R2=0.0, H=sH)).translate((0, 0, -sH - sPY))
            else:
                if DFT == 5:
                    oD1 = PYRAMID(s, L=DFD, W=DFD, H=sH).translate((0, 0, -sH - sPY))
    if oD2:
        oD1.uniteWith(oD2)
        oD2.erase()
    oD1.rotateX(-90.0)
    o0.uniteWith(oD1)
    oD1.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        o1 = ARC3D2(s, D=(O1 / 2.0) + OF, D2=(O2 / 2.0) + OF, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], 0.0)
