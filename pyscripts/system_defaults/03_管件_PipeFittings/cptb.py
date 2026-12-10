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
from varmain.arcsub.cpbpsub.cpbp import *


@activate(Group="Support", TooltipShort="CPTB", TooltipLong="CPTB", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTB(s, D1=114.3, D2=0.0, D3=0.0, L1=105.0, L2=0.0, L3=0.0, A=90.0, OF=-1.0, ID='CPTB', **kw):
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
    OF = getThickness(D=D1, OF=OF, Ever=1)
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D1
    if L2 <= 0.0:
        L2 = L1
    if L3 <= 0.0:
        L3 = L1
    if A == 0.0:
        A = 90.0
    R1 = D1 / 2.0
    R2 = D2 / 2.0
    R3 = D3 / 2.0
    if L3 > L1:
        L4 = L1
        L5 = R1 - R3
    else:
        if D3 <= D1:
            L4 = (L3 - R1) + R3
            L5 = L3 - L4
        else:
            L4 = L3
            L5 = 0.0
    if A == 0.0:
        A = 90.0
    if L4 > L1:
        L4 = L1
    if L4 > (L3 - L5):
        L4 = L3 - L5
    if R1 > R2:
        o0 = ((CONE(s, R1=R1, R2=R2, H=L1 + L2, E=0.0)).rotateY(90)).translate((-L1, 0, 0))
    else:
        o0 = ((CYLINDER(s, R=R1, H=L1 + L2, O=0.0)).rotateY(90)).translate((-L1, 0, 0))
    o1 = CPBP(s, D=D3, R=L4, L1=L1, L2=L3 - L5, A=A, OF=0.0)
    pD3 = o1.directionAt(1)
    pP3 = o1.pointAt(1)
    t1 = mTransform().rotateY(asRadiants(180)).translate((0, L5, 0))
    o1.setTransformationMatrix(t1)
    o0.uniteWith(o1)
    o1.erase()
    Drill = True
    if OF > 0.0:
        hR1 = R1 - OF
        if hR1 <= 0.0:
            hR1 = CON_OF_DIV(R1)
        hR2 = R2 - OF
        if hR2 <= 0.0:
            hR2 = CON_OF_DIV(R2)
        hR3 = R3 - OF
        if hR3 <= 0.0:
            hR3 = CON_OF_DIV(R3)
    else:
        if OF == -1:
            hR1 = CON_OF_DIV(R1)
            hR2 = CON_OF_DIV(R2)
            hR3 = CON_OF_DIV(R3)
        else:
            Drill = False
    if Drill:
        O = getInsideDiameter(D=D3, OF=OF)
        o4 = CPBP(s, D=O, R=L4, L1=L1, L2=L3 - L5, A=A, OF=0.0)
        t4 = mTransform().rotateY(asRadiants(180)).translate((0, L5, 0))
        o4.setTransformationMatrix(t4)
        if R1 > R2:
            o3 = ((CONE(s, R1=hR1, R2=hR2, H=L1 + L2, E=0.0)).rotateY(90)).translate((-L1, 0, 0))
        else:
            o3 = ((CYLINDER(s, R=hR1, H=L1 + L2, O=0.0)).rotateY(90)).translate((-L1, 0, 0))
        o3.uniteWith(o4)
        o4.erase()
        o0.subtractFrom(o3)
        o3.erase()
    pP3 = mTransform().rotateZ(asRadiants(A)) * (mPoint(L3 + I3, 0, 0))
    pD3 = mTransform().rotateZ(asRadiants(A)) * mVector(1, 0, 0)
    s.setPoint((-L1 - I1, 0, 0), (-1, 0, 0))
    s.setPoint((L2 + I2, 0, 0), (1, 0, 0))
    s.setPoint(pP3, pD3)
