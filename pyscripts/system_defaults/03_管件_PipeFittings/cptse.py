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
from varmain.reducersub.cpjresub.cpjre import *


@activate(Group="Support", TooltipShort="CPTSE", TooltipLong="CPTSE", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(E=LENGTH, TooltipShort="E")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTSE(s, D1=114.3, D2=0.0, D3=60.3, L1=105.0, L2=0.0, L3=95.0, E=0.0, A=90.0, OF=-1.0, ID='CPTSE', **kw):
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
    if E <= 0.0:
        if ((D1 / 2.0) - (D3 / 2.0)) == 0.0:
            E = (D1 / 2.0) - (D3 / 2.0)
        else:
            xD4 = (D1 / 2.0) - (D2 / 2.0)
            obL = sqrt(pow(xD4, 2) + (pow(L1 + L2, 2.0)))
            xL1 = pow(xD4, 2.0) / obL
            xL2 = obL - xL1
            xR = (D2 / 2.0) + (L2 * (tan(atan((sqrt(xL2 * xL1)) / xL2))))
            E = xR - (D3 / 2.0)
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
        o1 = CYLINDER(s, R=R3, H=L3, O=0.0).rotateX(270).rotateZ(A).translate((0.0, 0.0, -E))
        if Drill:
            o4 = CYLINDER(s, R=O3, H=L3, O=0.0).rotateX(270).rotateZ(A).translate((0.0, 0.0, -E))
    else:
        if D1 > D2:
            L4 = D2
        else:
            L4 = D1
        L4 = L4 / 2.0
        o1 = None
        if (L3 - L4) > 0:
            o1 = ((((CYLINDER(s, R=D3 / 2.0, H=L3 - L4, O=0.0)).rotateX(270)).translate((0, L4, 0))).rotateZ(A)).translate((0.0, 0.0, -E))
        o2 = (((CPJRE(s, D2=L4 * 2.0, D1=D3, L=L4, E=abs(E), OF=0.0)).translate((-L4, 0.0, 0.0))).rotateZ(-90 + A)).translate((0.0, 0.0, -E))
        if o1:
            o1.uniteWith(o2)
            o2.erase()
        else:
            o1 = o2
        if Drill:
            if D1 > D2:
                O4 = O2
            else:
                O4 = O1
            o4 = None
            if (L3 - L4) > 0:
                o4 = ((((CYLINDER(s, R=O3, H=L3 - L4, O=0.0)).rotateX(270)).translate((0, L4, 0))).rotateZ(A)).translate((0.0, 0.0, -E))
            o5 = (((CPJRE(s, D2=O4 * 2.0, D1=O3 * 2.0, L=L4, E=abs(E), OF=0.0)).translate((-L4, 0.0, 0.0))).rotateZ(-90 + A)).translate((0.0, 0.0, -E))
            if o4:
                o4.uniteWith(o5)
                o5.erase()
            else:
                o4 = o5
    o0.uniteWith(o1)
    o1.erase()
    if Drill:
        o3.uniteWith(o4)
        o4.erase()
        o0.subtractFrom(o3)
        o3.erase()
    pP3 = mTransform().rotateZ(asRadiants(A)) * (mPoint(0, L3 + I3, -E))
    pD3 = mTransform().rotateZ(asRadiants(A)) * mVector(0, 1, 0)
    s.setPoint((-L1 - I1, 0, 0), (-1, 0, 0))
    s.setPoint((L2 + I2, 0, 0), (1, 0, 0))
    s.setPoint(pP3, pD3)
