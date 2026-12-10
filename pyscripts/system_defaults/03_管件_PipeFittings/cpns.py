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
from varmain.weldentsub.cpnssub.cpns_util import *


@activate(Group="Support", TooltipShort="CPNS", TooltipLong="CPNS", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(W=LENGTH, TooltipShort="W")
@param(A=ANGLE, TooltipShort="A")
@param(D2=LENGTH, TooltipShort="D2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNS(s, D=114.3, L=100.0, W=164.0, A=0.0, D2=0.0, OF=-1.0, ID='CPNS', **kw):
    vC = CPNS_util(D=D, D2=D2, W=W, A=A, OF=OF, L=L)
    R = vC[0] / 2.0
    R2 = vC[1] / 2.0
    o1 = CYLINDER(s, R=R, H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
    o6 = CYLINDER(s, R=R, H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
    o1.uniteWith(o6)
    o6.erase()
    sMove = 0.0
    if vC[19]:
        if vC[2] == 90.0:
            o2 = CYLINDER(s, R1=R, R2=vC[22], H=vC[23], O=0.0).rotateY(90).rotateZ(90).translate((0.0, -vC[8], 0.0))
            o8 = (((CYLINDER(s, R1=R, R2=vC[20] / 2.0, H=R2 + vC[4], O=0.0)).rotateY(90)).rotateZ(90)).translate((0.0, -vC[8], 0.0))
            o2.uniteWith(o8)
            o8.erase()
            o1.uniteWith(o2)
            o2.erase()
            o4 = (((TORUS(s, R1=vC[22] - vC[4], R2=vC[21] - vC[4])).translate((0.0, 0, vC[21]))).rotateY(90)).rotateZ(90)
            o1.subtractFrom(o4)
            o4.erase()
        else:
            sMove = (vC[20] / 2.0) - vC[7]
            if sMove < 0.0:
                sMove = abs(sMove)
                o2 = (((CYLINDER(s, R1=R, R2=vC[20] / 2.0, H=vC[23], O=0.0)).rotateY(90)).rotateZ(90)).translate((0.0, -vC[8], 0.0))
                o2.translate((0.0, 0.0, 0.0))
            else:
                sMove = 0.0
                o2 = (((CYLINDER(s, R1=R, R2=(vC[20] / 2.0) - vC[7], H=vC[23], O=0.0)).rotateY(90)).rotateZ(90)).translate((0.0, -vC[8], 0.0))
                o10 = (BOX(s, L=vC[23], W=vC[0], H=(vC[20] / 2.0) - vC[7])).translate((((vC[20] / 2.0) - vC[7]) / 2.0, (vC[23] / 2.0) - vC[8], 0.0))
                o2.subtractFrom(o10)
                o10.erase()
                o11 = (((CYLINDER(s, R1=R, R2=(vC[20] / 2.0) + vC[7], H=vC[23], O=0.0)).rotateY(90)).rotateZ(90)).translate((0.0, -vC[8], 0.0))
                o12 = (BOX(s, L=vC[23], W=vC[0], H=(vC[20] / 2.0) + vC[7])).translate(((-((vC[20] / 2.0) + vC[7])) / 2.0, (vC[23] / 2.0) - vC[8], 0.0))
                o11.subtractFrom(o12)
                o12.erase()
                o2.uniteWith(o11)
                o11.erase()
                o2.translate((-vC[7], 0.0, 0.0))
            o4 = CYLINDER(s, R1=R2, R2=vC[23], H=vC[20], O=0.0).rotateY(270).translate((vC[20] / 2.0, -vC[8], 0.0))
            o2.intersectWith(o4)
            o4.erase()
            o1.uniteWith(o2)
            o2.erase()
    if vC[5]:
        o4 = CYLINDER(s, R=vC[11], H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
        o7 = CYLINDER(s, R=vC[11], H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
        o4.uniteWith(o7)
        o7.erase()
        o1.subtractFrom(o4)
        o4.erase()
    o5 = ((CYLINDER(s, R=R2, H=vC[20] + (sMove * 2.0), O=0.0)).rotateY(270)).translate((vC[20] / 2.0, -vC[8], 0))
    o9 = (BOX(s, L=R2, W=vC[1], H=vC[20] + (sMove * 2.0))).translate((-sMove, -(R2 + (R2 / 2.0)), 0))
    o5.uniteWith(o9)
    o9.erase()
    o1.subtractFrom(o5)
    o5.erase()
    o1.translate((vC[7], vC[8], 0.0))
    s.setPoint((0, 0, 0), (0, -1, 0))
    s.setPoint(vC[9], vC[12])
