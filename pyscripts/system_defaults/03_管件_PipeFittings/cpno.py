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
from varmain.weldentsub.cpnosub.cpno_util import *
from varmain.arcsub.cpb_util import *


@activate(Group="Support", TooltipShort="CPNO", TooltipLong="CPNO", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L=LENGTH, TooltipShort="L")
@param(D2=LENGTH, TooltipShort="D2")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNO(s, D=114.3, R=300.0, L=100.0, D2=0.0, A=90.0, OF=-1.0, ID='CPNO', **kw):
    vC = CPNO_util(D=D, D2=D2, OF=OF, L=L, R=R, A=A)
    R1 = vC[0] / 2.0
    R2 = vC[1] / 2.0
    o1 = ARC3D(s, D=R1, R=vC[6], A=vC[2])
    p2 = o1.pointAt(1)
    yMove = R2 - R1
    extLen = vC[7] - vC[6]
    if vC[2] == 90.0:
        xMove = 0.0 - p2.x()
        if extLen < 0.0:
            yMove = vC[7] - p2.y()
    else:
        xL = L
        xMove = (0.0 - p2.x()) - (xL * cos(asRadiants(vC[2])))
        if extLen < 0.0:
            yMove = (vC[7] - p2.y()) - (xL - (xL * sin(asRadiants(vC[2]))))
    t1 = mTransform().translate((xMove, yMove, 0.0))
    o1.setTransformationMatrix(t1)
    pA1o = mPoint(0, 0, 0)
    pD1 = mVector(0, -1, 0)
    pA2o = t1 * o1.pointAt(1)
    pD2 = o1.directionAt(1)
    if vC[6] < vC[7]:
        o2 = CYLINDER(s, R=R1, H=extLen, O=0.0).rotateX(270.0)
        o2.rotateZ(90.0 - A)
        o2.translate(pA2o)
        o1.uniteWith(o2)
        o2.erase()
    if vC[5]:
        d1 = ARC3D(s, D=R1 - vC[4], R=vC[6], A=vC[2])
        d1.setTransformationMatrix(t1)
        if vC[6] < vC[7]:
            d2 = (CYLINDER(s, R=R1 - vC[4], H=extLen, O=0.0)).rotateX(270.0)
            d2.rotateZ(90.0 - A)
            d2.translate(pA2o)
            d1.uniteWith(d2)
            d2.erase()
        o1.subtractFrom(d1)
        d1.erase()
    o3 = ((CYLINDER(s, R=R2, H=vC[6] * 2.0, O=0.0)).rotateY(270)).translate((vC[6], 0, 0))
    if vC[7] < vC[6]:
        o4 = (BOX(s, H=vC[6] * 2.0, W=vC[0] * 2.0, L=vC[6])).translate((vC[6] / 2.0, -(vC[6] / 2.0), 0.0))
        o3.uniteWith(o4)
        o4.erase()
    o1.subtractFrom(o3)
    o3.erase()
    A2 = pD2.theta()
    pA2 = mPoint(-(L * cos(asRadiants(vC[2]))), (L * sin(asRadiants(vC[2]))) + (vC[1] / 2.0), 0.0)
    s.setPoint(pA1o, pD1)
    s.setPoint(pA2, pD2)
