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


@activate(Group="Support", TooltipShort="CPB_OFOF", TooltipLong="CPB_OFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(R=LENGTH, TooltipShort="R")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L1=LENGTH, TooltipShort="L1")
@param(I1=LENGTH, TooltipShort="I1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPB_OFOF(s, D=114.3, D2=0.0, R=175.0, A=90.0, OF=-1.0, L1=195.0, I1=20.0, L2=195.0, I2=20.0, ID='CPB_OFOF', **kw):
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
    xL1 = 0.0
    if D > D2:
        xL1 = L1 - (R * (tan(asRadiants(A / 2.0))))
    if R <= (D / 2.0):
        R = (D / 2.0) + 0.0001
    o0 = ARC3D2(s, D=D / 2.0, D2=D2 / 2.0, R=R, A=A)
    Pts = CPB_CalcPts(o0, A, L1, L2, I1, I2)
    OF = getThickness(D=D, OF=OF, Ever=1)
    arc3d2TMP = ((CYLINDER(s, R=(D * 0.01) / 2.0, H=R * 0.01)).rotateY(-90)).translate(Pts[8])
    oX = o0
    o0 = arc3d2TMP
    if noLeft == 0:
        if xL1 > 0.0:
            oL1 = CON_OF(s, D1=D, D2=0.0, L=xL1, OF=OF).rotateZ(asDegrees(Pts[2])).translate(Pts[8]).translate((-(xL1 - Pts[0]), 0.0, 0.0))
        else:
            oL1 = CON_OF(s, D1=D, D2=0.0, L=Pts[0], OF=OF).rotateZ(asDegrees(Pts[2])).translate(Pts[8])
        o0.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        oL2 = CON_OF(s, D1=D2, D2=0.0, L=Pts[1], OF=OF).rotateZ(asDegrees(Pts[3])).translate(Pts[9])
        o0.uniteWith(oL2)
        oL2.erase()
    o0.uniteWith(oX)
    oX.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        o1 = ARC3D2(s, D=O1 / 2.0, D2=O2 / 2.0, R=R, A=A)
        o0.subtractFrom(o1)
        o1.erase()
    s.setPoint(Pts[4], Pts[6], 0.0)
    s.setPoint(Pts[5], Pts[7], 0.0)
