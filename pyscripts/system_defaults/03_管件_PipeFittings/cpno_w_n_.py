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
from varmain.flangesub.cpflr import *
from varmain.weldentsub.cpnosub.cpno import *
from varmain.weldentsub.cpnosub.cpno_util import *


@activate(Group="Support", TooltipShort="CPNO_W_N_", TooltipLong="CPNO_W_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L=LENGTH, TooltipShort="L")
@param(D2=LENGTH, TooltipShort="D2")
@param(A=ANGLE, TooltipShort="A")
@param(L1=LENGTH, TooltipShort="L1")
@param(D1=LENGTH, TooltipShort="D1")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNO_W_N_(s, D=114.3, R=300.0, L=100.0, D2=0.0, A=90.0, L1=-1, D1=-1, OF=-1.0, ID='CPNO_W_N_', **kw):
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    vC = CPNO_util(D=D, D2=D2, OF=OF, L=L, R=R, L1=0.0, I=0.0, A=A)
    R2 = vC[0] / 2.0
    if L1 == 0.0 or (L1 == -1):
        L1 = sF
    if D1 <= 0.0:
        D1 = vC[0] + (sF * 2.0)
    xL = L - L1
    xC = CPNO_util(D=vC[0], D2=vC[1], OF=vC[4], L=xL, R=vC[6], A=vC[2])
    R = xC[0] / 2.0
    R2 = xC[1] / 2.0
    o1 = ARC3D(s, D=R, R=xC[6], A=xC[2])
    p2 = o1.pointAt(1)
    if xC[2] == 90.0:
        xMove = 0.0 - p2.x()
        yMove = xC[7] - p2.y()
    else:
        xMove = (0.0 - p2.x()) - (xL * cos(asRadiants(xC[2])))
        yMove = (xC[7] - p2.y()) - (xL - (xL * sin(asRadiants(xC[2]))))
    t1 = mTransform().translate((xMove, yMove, 0.0))
    o1.setTransformationMatrix(t1)
    pA1o = mPoint(0, 0, 0)
    pD1 = mVector(0, -1, 0)
    pA2o = t1 * o1.pointAt(1)
    pD2 = o1.directionAt(1)
    if xC[5]:
        d1 = ARC3D(s, D=R - xC[4], R=xC[6], A=xC[2])
        d1.setTransformationMatrix(t1)
        o1.subtractFrom(d1)
        d1.erase()
    o3 = ((CYLINDER(s, R=R2, H=xC[6] * 2.0, O=0.0)).rotateY(270)).translate((xC[6], 0, 0))
    if xC[7] < xC[6]:
        o2 = (BOX(s, H=xC[6] * 2.0, W=xC[0] * 2.0, L=xC[6])).translate((xC[6] / 2.0, -(xC[6] / 2.0), 0.0))
        o3.uniteWith(o2)
        o2.erase()
    o1.subtractFrom(o3)
    o3.erase()
    A2 = pD2.theta()
    o2 = CPFLR(s, L=L1, D1=D1).rotateZ(180.0).translate((L1, 0.0, 0.0)).rotateZ(asDegrees(A2)).translate(pA2o)
    pA2 = mPoint(-(L * cos(asRadiants(vC[2]))), (L * sin(asRadiants(vC[2]))) + (vC[1] / 2.0), 0.0)
    if vC[2] == 90.0:
        o1.uniteWith(o2)
        o2.erase()
    s.setPoint(pA1o, pD1)
    s.setPoint(pA2, pD2)
