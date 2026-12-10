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


@activate(Group="Support", TooltipShort="CPBE", TooltipLong="CPBE", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L11=LENGTH, TooltipShort="L11")
@param(L2=LENGTH, TooltipShort="L2")
@param(L12=LENGTH, TooltipShort="L12")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPBE(s, D=114.3, D2=0.0, L1=180.0, L11=0.0, L2=0.0, L12=0.0, OF=-1.0, ID='CPBE', **kw):
    vC = CPBE_calc(s, D=D, D2=D2, L1=L1, L11=L11, L2=L2, L12=L12, OF=OF)
    o1 = CPBE_sub(s, D=vC[0], D2=vC[1], L1=vC[2], L11=vC[3], L2=vC[4], L12=vC[5])
    cR = (vC[0] / 2.0) + vC[13]
    cH = vC[0] + (vC[13] * 2.0)
    oC1 = CYLINDER(s, R=cR, H=cH, O=0.0).translate((0.0, 0.0, -(cH / 2.0)))
    oC2 = (CORNERBOX(s, L=vC[7], W=(vC[8] + vC[13]) + (vC[0] / 2.0), H=cH)).translate((0.0, (-(vC[0] / 2.0)) - vC[13], -cH / 2.0))
    oC3 = (CORNERBOX(s, L=(vC[7] + vC[13]) + (vC[0] / 2.0), W=vC[8], H=cH)).translate(((-(vC[0] / 2.0)) - vC[13], 0.0, -cH / 2.0))
    if areEqual(vC[7], vC[8]):
        sR = (vC[7] - (vC[0] / 2.0)) - vC[13]
        oC4 = CYLINDER(s, R=sR, H=cH, O=0.0).translate((vC[7], vC[8], -(cH / 2.0)))
    else:
        if vC[7] > vC[8]:
            sR = (vC[8] - (vC[0] / 2.0)) - vC[13]
            oC4 = CYLINDER(s, R=sR, H=cH, O=0.0).translate((vC[8], vC[8], -(cH / 2.0)))
            oC5 = (CORNERBOX(s, L=(vC[7] - (vC[0] / 2.0)) - sR, W=sR, H=cH)).translate((vC[8], vC[8] - sR, -cH / 2.0))
        else:
            sR = (vC[7] - (vC[0] / 2.0)) - vC[13]
            oC4 = CYLINDER(s, R=sR, H=cH, O=0.0).translate((vC[7], vC[7], -(cH / 2.0)))
            oC5 = (CORNERBOX(s, L=sR, W=(vC[8] - (vC[0] / 2.0)) - sR, H=cH)).translate((vC[7] - sR, vC[7], -cH / 2.0))
        oC4.uniteWith(oC5)
        oC5.erase()
    oC1.uniteWith(oC2)
    oC2.erase()
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.subtractFrom(oC4)
    oC4.erase()
    o1.uniteWith(oC1)
    oC1.erase()
    if vC[12] > 0.0:
        s1 = CPBE_sub(s, D=vC[14], D2=vC[15], L1=vC[2], L11=vC[3], L2=vC[4], L12=vC[5])
        o1.subtractFrom(s1)
        s1.erase()
    s.setPoint(vC[34], vC[35], vC[23])
    s.setPoint(vC[36], vC[37], vC[32])


def CPBE_sub(s, D=114.3, D2=0.0, L1=180.0, L11=0.0, L2=0.0, L12=0.0, **kw):
    vC = CPBE_calc(s, D=D, D2=D2, L1=L1, L11=L11, L2=L2, L12=L12)
    if areEqual(vC[0], vC[1]):
        oL1 = (CYLINDER(s, R=vC[0] / 2.0, H=vC[2], O=0.0)).rotateY(90.0)
        oL2 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[4], O=0.0)).rotateY(90.0)).rotateZ(vC[6])
    else:
        oL1 = ((CYLINDER(s, R=vC[0] / 2.0, H=vC[3], O=0.0)).rotateY(90.0)).translate((vC[7], 0.0, 0.0))
        oL2 = (((CYLINDER(s, R=vC[1] / 2.0, H=vC[5], O=0.0)).rotateY(90.0)).rotateZ(vC[6])).translate((0.0, vC[8], 0.0))
        oL3 = ((CONE(s, R1=vC[0] / 2.0, R2=vC[11], H=vC[7], O=0.0)).rotateY(-90.0)).translate((vC[7], 0.0, 0.0))
        oL1.uniteWith(oL3)
        oL3.erase()
        oL4 = ((CONE(s, R1=vC[11], R2=vC[1] / 2.0, H=vC[8], O=0.0)).rotateY(90.0)).rotateZ(vC[6])
        oL2.uniteWith(oL4)
        oL4.erase()
    oL5 = SPHERE(s, R=vC[11])
    oL1.uniteWith(oL5)
    oL5.erase()
    oL1.uniteWith(oL2)
    oL2.erase()
    return oL1


def CPBE_calc(s, D=114.3, D2=0.0, L1=180.0, L11=0.0, L2=0.0, L12=0.0, OF=0.0, L31=None, B31=None, D31=None, D41=None, W1=None, O31=None, L32=None, B32=None, D32=None, D42=None, W2=None, O32=None, L21=None, I1=None, L22=None, I2=None, **kw):
    retVal = []
    A = 90.0
    if D2 <= 0.0:
        D2 = D
    if L11 <= 0.0:
        L11 = L1 - D
    if L2 <= 0.0:
        L2 = L1
    if L12 <= 0.0:
        L12 = L11
    sL1 = L1 - L11
    sL2 = L2 - L12
    if areEqual(D, D2):
        cR = D / 2.0
    else:
        cR = (D + D2) / 4.0
    OF = getThickness(D=D, OF=OF)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    oD = D - (OF * 2.0)
    oD2 = D2 - (OF * 2.0)
    wA1 = 0.0
    xL31 = 0.0
    yL31 = 0.0
    noLeft = False
    if L31 != None and B31 != None and D31 != None and D41 != None and W1 != None and O31 != None:
        if L31 == -2 or (B31 == -2):
            noLeft = True
            L31 = 0.0
        if W1 == -1:
            W1 = D + (OF * 2.0)
        else:
            if W1 <= 0.0:
                W1 = D31
        if L31 and O31 == 0:
            xL31 = L31
        if W1 < D31:
            wA1 = 90.0
    else:
        if L31 != None and D31 != None and O31 != None:
            if L31 == 0.0 or (L31 == -1):
                L31 = sF
            if L31 == -2:
                noLeft = True
                L31 = None
            if D31 <= 0.0:
                D31 = D + (sF * 2.0)
            if L31 and O31 == 0:
                xL31 = L31
        else:
            if L21 != None and I1 != None:
                if L21 == -2:
                    noLeft = True
                    L21 = None
                    I1 = 0.0
                else:
                    xL31 = -L21
                    yL31 = L21 - I1
            else:
                if L21 != None:
                    if L21 == -2:
                        noLeft = True
                        L21 = None
                    else:
                        xL31 = -L21
                        yL31 = L21
                else:
                    if I1 != None:
                        if I1 == -2:
                            noLeft = True
                            I1 = None
                        else:
                            xL31 = 0.0
                            yL31 = -I1
                            oD = D
                            D = D + (OF * 2.0)
    wA2 = 0.0
    xL32 = 0.0
    yL32 = 0.0
    noRight = False
    if L32 != None and B32 != None and D32 != None and D42 != None and W2 != None and O32 != None:
        if L32 == 0.0 and L31 != None:
            L32 = L31
        if B32 <= 0.0:
            if (not areEqual(B32, -2.0)):
                if B31 != None:
                    B32 = B31
        if L32:
            if (not L32 == -2):
                pass
        if B32 and B32 == -2:
            noRight = True
            L32 = 0.0
        if D32 <= 0.0 and D31 != None:
            D32 = D31
        if D42 <= 0.0 and D41 != None:
            D42 = D41
        if W2 == -1:
            W2 = D2 + (OF * 2.0)
        else:
            if W2 <= 0.0:
                W2 = D32
        if L32 and O32 == 0:
            xL32 = L32
        if W2 < D32:
            wA2 = 90.0
    else:
        if L32 != None and D32 != None and O32 != None:
            if L32 == 0.0 or (L32 == -1):
                L32 = sF
            if L32 == -2:
                noRight = True
                L32 = None
            if D32 <= 0.0:
                D32 = D2 + (sF * 2.0)
            if L32 and O32 == 0:
                xL32 = L32
        else:
            if L22 != None and I2 != None:
                if L22 == 0.0:
                    L22 = L21
                if L22 and L22 == -2:
                    noRight = True
                    L22 = None
                if L22:
                    xL32 = -L22
                    yL32 = L22 - I2
            else:
                if L22 != None:
                    if L22 == 0.0:
                        L22 = L21
                    if L22 and L22 == -2:
                        noRight = True
                        L22 = None
                    if L22:
                        xL32 = -L22
                        yL32 = L22
                else:
                    if I2 != None:
                        if I2 == 0.0:
                            I2 = L21
                        if I2 and I2 == -2:
                            noRight = True
                            I2 = None
                        if I2:
                            xL32 = 0.0
                            yL32 = -I2
                            oD2 = D2
                            D2 = D2 + (OF * 2.0)
    pP1 = mPoint((L1 + xL31) + yL31, 0.0, 0.0)
    pP2 = mPoint(0.0, (L2 + xL32) + yL32, 0.0)
    pD1 = mVector(1.0, 0.0, 0.0)
    pD2 = mVector(0.0, 1.0, 0.0)
    retVal.append(D)
    retVal.append(D2)
    retVal.append(L1)
    retVal.append(L11)
    retVal.append(L2)
    retVal.append(L12)
    retVal.append(A)
    retVal.append(sL1)
    retVal.append(sL2)
    retVal.append(D / 2.0)
    retVal.append(D2 / 2.0)
    retVal.append(cR)
    retVal.append(OF)
    retVal.append(sF)
    retVal.append(oD)
    retVal.append(oD2)
    retVal.append(noLeft)
    retVal.append(L31)
    retVal.append(B31)
    retVal.append(D31)
    retVal.append(D41)
    retVal.append(W1)
    retVal.append(O31)
    retVal.append(wA1)
    retVal.append(xL31)
    retVal.append(noRight)
    retVal.append(L32)
    retVal.append(B32)
    retVal.append(D32)
    retVal.append(D42)
    retVal.append(W2)
    retVal.append(O32)
    retVal.append(wA2)
    retVal.append(xL32)
    retVal.append(pP1)
    retVal.append(pD1)
    retVal.append(pP2)
    retVal.append(pD2)
    retVal.append(L21)
    retVal.append(I1)
    retVal.append(L22)
    retVal.append(I2)
    return retVal
