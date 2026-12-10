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
from varmain.divsub.cste_t import *


@activate(Group="Support", TooltipShort="CPTSD", TooltipLong="CPTSD", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(A=ANGLE, TooltipShort="A")
@param(DFH=LENGTH, TooltipShort="DFH")
@param(DFD=LENGTH, TooltipShort="DFD")
@param(DFT=INT, TooltipShort="DFT")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTSD(s, D1=114.3, D2=114.3, D3=114.3, L1=105.0, L2=105.0, L3=95.0, A=90.0, DFH=0.0, DFD=0.0, DFT=0, OF=-1.0, ID='CPTSD', **kw):
    try:
        I1 = float(kw['I1'])
    except KeyError:
        I1 = 0.0
    try:
        I2 = float(kw['I2'])
    except KeyError:
        I2 = 0.0
    try:
        I3 = float(kw['I3'])
    except KeyError:
        I3 = 0.0
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = L1
    if A == 0.0:
        A = 90.0
    R1 = D1 / 2.0
    R2 = D2 / 2.0
    R3 = D3 / 2.0
    Drill = 1
    if OF > 0.0:
        O1 = (D1 / 2.0) - OF
        if O1 <= 0.0:
            O1 = CON_OF_DIV(D1) / 2.0
        O2 = (D2 / 2.0) - OF
        if O2 <= 0.0:
            O2 = CON_OF_DIV(D2) / 2.0
        O3 = (D3 / 2.0) - OF
        if O3 <= 0.0:
            O3 = CON_OF_DIV(D3) / 2.0
    else:
        if OF == -1:
            O1 = CON_OF_DIV(D1) / 2.0
            O2 = CON_OF_DIV(D2) / 2.0
            O3 = CON_OF_DIV(D3) / 2.0
        else:
            O1 = 0.0
            O2 = 0.0
            O3 = 0.0
            Drill = None
    if D1 == D2:
        o0 = ((CYLINDER(s, R=R1, H=L1 + L2, O=0.0)).rotateY(270)).translate((L2, 0, 0))
        if Drill:
            o3 = ((CYLINDER(s, R=O1, H=L1 + L2, O=0.0)).rotateY(270)).translate((L2, 0, 0))
    else:
        o0 = ((CONE(s, R1=R1, R2=R2, H=L1 + L2, E=0.0)).rotateY(90)).translate((-L1, 0, 0))
        if Drill:
            o3 = ((CONE(s, R1=O1, R2=O2, H=L1 + L2, E=0.0)).rotateY(90)).translate((-L1, 0, 0))
    A = A - 90.0
    if D3 <= D1 and D3 <= D2:
        o1 = CYLINDER(s, R=R3, H=L3, O=0.0).rotateX(270).rotateZ(A)
        if Drill:
            o4 = CYLINDER(s, R=O3, H=L3, O=0.0).rotateX(270).rotateZ(A)
    else:
        if D1 > D2:
            L4 = D2
        else:
            L4 = D1
        L4 = L4 / 2.0
        o1 = (((CYLINDER(s, R=D3 / 2.0, H=L3 - L4, O=0.0)).rotateX(270)).translate((0, L4, 0))).rotateZ(A)
        o2 = ((CONE(s, R1=L4, R2=D3 / 2.0, H=L4, E=0.0)).rotateX(-90)).rotateZ(A)
        o1.uniteWith(o2)
        o2.erase()
        if Drill:
            if D1 > D2:
                O4 = O2
            else:
                O4 = O1
            o4 = (((CYLINDER(s, R=O3, H=L3 - L4, O=0.0)).rotateX(270)).translate((0, L4, 0))).rotateZ(A)
            o5 = CONE(s, R1=O4, R2=O3, H=L4, E=0.0).rotateX(-90).rotateZ(A)
            o4.uniteWith(o5)
            o5.erase()
    if DFH <= 0.0:
        DFH = D1 + D2
    if DFD <= 0.0:
        DFD = D1
    if ((D1 / 2.0) - (D2 / 2.0)) == 0.0:
        xR = D1 / 2.0
    else:
        xD4 = (D1 / 2.0) - (D2 / 2.0)
        obL = sqrt(pow(xD4, 2) + (pow(L1 + L2, 2.0)))
        xL1 = pow(xD4, 2.0) / obL
        xL2 = obL - xL1
        xR = (D2 / 2.0) + (L2 * (tan(atan((sqrt(xL2 * xL1)) / xL2))))
    sH = DFH - xR
    sT = DFD * 0.1
    stH = xR
    if DFD <= (xR * 2.0):
        stH = DFD / 2.0
    oD2 = None
    if DFT == 0 or (DFT == 1):
        stT2 = sT / 2.0
        oD1 = (CSTE_T(s, H=stH + stT2, W=stH * 2.0, L=DFH, T=sT)).translate((0, (stH / 2.0) - (stT2 / 2.0), -DFH))
        oD3 = ((CSTE_T(s, H=stH + stT2, W=stH * 2.0, L=DFH, T=sT)).translate((0, (stH / 2.0) - (stT2 / 2.0), -DFH))).rotateZ(180.0)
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
        oD1 = (CYLINDER(s, R=sT / 2.0, H=DFH)).rotateX(180.0)
        oD2 = ((CYLINDER(s, R=DFD / 2.0, H=sT)).rotateX(180.0)).translate((0, 0, -(DFH - sT)))
    else:
        if DFT == 3:
            oD1 = (CYLINDER(s, R=sT / 2.0, H=DFH)).rotateX(180.0)
            oD2 = BOX(s, L=DFD, W=DFD, H=sT).rotateX(-90).rotateY(-90).translate((0.0, 0.0, -(DFH - (sT / 2.0))))
        else:
            if DFT == 4:
                oD1 = (CONE(s, R1=DFD / 2.0, R2=0.0, H=sH)).translate((0, 0, -sH - xR))
            else:
                if DFT == 5:
                    oD1 = PYRAMID(s, L=DFD, W=DFD, H=sH).translate((0, 0, -sH - xR))
    if oD2:
        oD1.uniteWith(oD2)
        oD2.erase()
    oD1.rotateX(-90.0)
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(oD1)
    oD1.erase()
    if Drill:
        o3.uniteWith(o4)
        o4.erase()
        o0.subtractFrom(o3)
        o3.erase()
    pP3 = mTransform().rotateZ(asRadiants(A)) * (mPoint(0, L3 + I3, 0))
    pD3 = mTransform().rotateZ(asRadiants(A)) * mVector(0, 1, 0)
    s.setPoint((-L1 - I1, 0, 0), (-1, 0, 0))
    s.setPoint((L2 + I2, 0, 0), (1, 0, 0))
    s.setPoint(pP3, pD3)
