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


@activate(Group="Support", TooltipShort="CPJO", TooltipLong="CPJO", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(H=LENGTH, TooltipShort="H")
@param(A=ANGLE, TooltipShort="A")
@param(R1=LENGTH, TooltipShort="R1")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJO(s, D1=114.3, D2=0.0, L=500.0, L1=100.0, H=230.0, A=0.0, R1=0.0, R2=0.0, OF=-1.0, ID='CPJO', **kw):
    try:
        m1 = float(kw['m1'])
    except KeyError:
        m1 = 0.0
    try:
        m2 = float(kw['m2'])
    except KeyError:
        m2 = 0.0
    try:
        POF = False
        if kw['POF'] == 1:
            POF = True
    except KeyError:
        POF = False
    OF = getThickness(D=D1, OF=OF, Ever=POF)
    if D2 <= 0.0:
        D2 = D1
    if POF:
        if m1 < 0.0:
            D1 = D1 + (OF * 2.0)
        if m2 < 0.0:
            D2 = D2 + (OF * 2.0)
    if A <= 0.0:
        A = 45.0
    if R1 <= 0.0:
        R1 = D1 / 2.0
        R1 = R1 + (R1 * 0.0001)
    else:
        if R1 <= (D1 / 2.0):
            R1 = D1 / 2.0
            R1 = R1 + (R1 * 0.0001)
    if R2 == 0.0:
        R2 = R1
    if R2 <= -1 or (R2 <= (D2 / 2.0)):
        R2 = D2 / 2.0
        R2 = R2 + (R2 * 0.0001)
    o1 = CPJO_Sub(s, D1=D1, D2=D2, L=L, L1=L1, H=H, A=A, R1=R1, R2=R2, m1=m1, m2=m2).translate((m1, 0.0, 0.0))
    o0 = ((CYLINDER(s, R=(D1 - (D1 * 0.01)) / 2.0, H=D1 * 0.01)).rotateY(90.0)).translate((m1, 0.0, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    if (not OF == 0.0):
        o2 = CPJO_Sub(s, D1=D1, D2=D2, L=L, L1=L1, H=H, A=A, R1=R1, R2=R2, OF=OF, m1=m1, m2=m2).translate((m1, 0.0, 0.0))
        o0.subtractFrom(o2)
        o2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1, 0, 0))
    s.setPoint((L, H, 0.0), (1, 0, 0))


def CPJO_Sub(s, D1=114.3, D2=0.0, L=0.0, L1=0.0, H=0.0, A=0.0, R1=0.0, R2=0.0, OF=0.0, m1=0.0, m2=0.0, ID='CPJO_Sub', **kw):
    L = (L - m1) - m2
    L1 = L1 - m1
    oR1 = (D1 / 2.0) - OF
    oR2 = (D2 / 2.0) - OF
    aL = R1 * (tan(asRadiants(A / 2.0)))
    aH = R1 - (sqrt(pow(R1, 2.0) - (pow(R1 * (cos(asRadiants(90.0 - A))), 2.0))))
    bL = R2 * (tan(asRadiants(A / 2.0)))
    bH = R2 - (sqrt(pow(R2, 2.0) - (pow(R2 * (cos(asRadiants(90.0 - A))), 2.0))))
    hL = H / tan(asRadiants(A))
    sL = sqrt(pow(H, 2.0) + pow(hL, 2.0))
    mL = (sL - aL) - bL
    eL = L - (((L1 + hL) + aL) + bL)
    o0 = CYLINDER(s, R=oR1, H=L1).rotateY(90.0)
    o1 = ARC3D2_(s, D=oR1, D2=oR1, R=R1, A=A).rotateZ(A).translate((L1 + aL, 0.0, 0.0))
    if oR1 > oR2:
        o2 = CONE(s, R1=oR1, R2=oR2, H=mL, E=0.0).rotateY(90.0)
    else:
        if oR1 < oR2:
            o2 = CONE(s, R1=oR2, R2=oR1, H=mL, E=0.0).rotateY(90.0).rotateZ(180.0).translate((mL, 0.0, 0.0))
        else:
            o2 = CYLINDER(s, R=oR1, H=mL).rotateY(90.0)
    o2.translate((aL, 0.0, 0.0)).rotateZ(A).translate((L1 + aL, 0.0, 0.0))
    o3 = ARC3D2_(s, D=oR2, D2=oR2, R=R2, A=A).rotateZ(180.0).translate((sL, 0.0, 0.0)).rotateZ(A).translate((L1 + aL, 0.0, 0.0))
    o4 = CYLINDER(s, R=oR2, H=eL).rotateY(-90.0).translate((L, H, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    o0.uniteWith(o3)
    o3.erase()
    o0.uniteWith(o4)
    o4.erase()
