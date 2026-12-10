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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *


@activate(Group="Support", TooltipShort="CPMDR", TooltipLong="CPMDR", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR(s, D=114.3, D2=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, R2=75.0, OF=-1.0, ID='CPMDR', **kw):
    defTest = False
    if D2 <= 0.0:
        D2 = D
    D3 = D2 + ((D - D2) / 2.0)
    if R2 <= 0.0:
        R2 = (H / 2.0) - (D * 0.0001)
    if (L - (R2 * 4.0)) < 0.0:
        R2 = (L / 4.0) - (D * 0.0001)
    if LL <= 0.0:
        LL = (L - (R2 * 2.0)) / 2.0
    if LL <= R2:
        LL = R2 + (D * 0.0001)
    if LR <= 0.0:
        LR = LL
    if LR <= R2:
        LR = R2 + (D * 0.0001)
    LL1 = LL - R2
    LR1 = LR - R2
    OF = getThickness(D=D, OF=OF)
    pH1 = H - (R2 * 2.0)
    mX1 = LL1 + R2
    mX2 = (L - LR1) - R2
    mZ1 = -(R2 + pH1)
    mZ2 = -((R2 * 2.0) + pH1)
    pH2 = (mX2 - mX1) - (R2 * 2.0)
    o0 = (CYLINDER(s, R=D / 2.0, H=LL1, O=0.0)).rotateY(90.0)
    o1 = (((ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=R2, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((mX1, 0.0, 0.0))
    o2 = (CYLINDER(s, R=D / 2.0, H=pH1, O=0.0)).translate((mX1, 0.0, mZ1))
    o3 = (((ARC3D2(s, D=D / 2.0, D2=D3 / 2.0, R=R2, A=90.0)).rotateY(-90.0)).rotateZ(-90.0)).translate((mX1, 0.0, mZ2))
    o4 = None
    if pH2 > 0.0:
        o4 = ((CYLINDER(s, R=D3 / 2.0, H=pH2, O=0.0)).rotateY(90.0)).translate((mX1 + R2, 0.0, mZ2))
    o5 = (((ARC3D2(s, D=D3 / 2.0, D2=D2 / 2.0, R=R2, A=90.0)).rotateX(90.0)).rotateZ(180.0)).translate((mX2, 0.0, mZ2))
    o6 = (CYLINDER(s, R=D2 / 2.0, H=pH1, O=0.0)).translate((mX2, 0.0, mZ1))
    o7 = (((ARC3D2(s, D=D2 / 2.0, D2=D2 / 2.0, R=R2, A=90.0)).rotateZ(-90.0)).rotateX(90.0)).translate((mX2, 0.0, 0.0))
    o8 = ((CYLINDER(s, R=D2 / 2.0, H=LR1, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    o0.uniteWith(o3)
    o3.erase()
    if o4 != None:
        o0.uniteWith(o4)
        o4.erase()
    o0.uniteWith(o5)
    o5.erase()
    o0.uniteWith(o6)
    o6.erase()
    o0.uniteWith(o7)
    o7.erase()
    o0.uniteWith(o8)
    o8.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        O3 = getInsideDiameter(D=D3, OF=OF, Ever=1)
        s0 = (CYLINDER(s, R=O1 / 2.0, H=LL1, O=0.0)).rotateY(90.0)
        s1 = (((ARC3D2(s, D=O1 / 2.0, D2=O1 / 2.0, R=R2, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((mX1, 0.0, 0.0))
        s2 = (CYLINDER(s, R=O1 / 2.0, H=pH1, O=0.0)).translate((mX1, 0.0, mZ1))
        s3 = (((ARC3D2(s, D=O1 / 2.0, D2=O3 / 2.0, R=R2, A=90.0)).rotateY(-90.0)).rotateZ(-90.0)).translate((mX1, 0.0, mZ2))
        s4 = None
        if pH2 > 0.0:
            s4 = ((CYLINDER(s, R=O3 / 2.0, H=pH2, O=0.0)).rotateY(90.0)).translate((mX1 + R2, 0.0, mZ2))
        s5 = (((ARC3D2(s, D=O3 / 2.0, D2=O2 / 2.0, R=R2, A=90.0)).rotateX(90.0)).rotateZ(180.0)).translate((mX2, 0.0, mZ2))
        s6 = (CYLINDER(s, R=O2 / 2.0, H=pH1, O=0.0)).translate((mX2, 0.0, mZ1))
        s7 = (((ARC3D2(s, D=O2 / 2.0, D2=O2 / 2.0, R=R2, A=90.0)).rotateZ(-90.0)).rotateX(90.0)).translate((mX2, 0.0, 0.0))
        s8 = ((CYLINDER(s, R=O2 / 2.0, H=LR1, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
        s0.uniteWith(s1)
        s1.erase()
        s0.uniteWith(s2)
        s2.erase()
        s0.uniteWith(s3)
        s3.erase()
        if s4 != None:
            s0.uniteWith(s4)
            s4.erase()
        s0.uniteWith(s5)
        s5.erase()
        s0.uniteWith(s6)
        s6.erase()
        s0.uniteWith(s7)
        s7.erase()
        s0.uniteWith(s8)
        s8.erase()
        o0.subtractFrom(s0)
        s0.erase()
    if defTest:
        LINE(s, L=1).setEndpoints((0, 0, 0), (0, 0, -H)).setColor(10)
        LINE(s, L=1).setEndpoints((0, 0, -H), (L, 0, -H)).setColor(10)
        LINE(s, L=1).setEndpoints((L, 0, -H), (L, 0, 0)).setColor(10)
        LINE(s, L=1).setEndpoints((L, 0, 0), (0, 0, 0)).setColor(10)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
