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
from varmain.couplingsub.cpjhs import *


@activate(Group="Support", TooltipShort="CPJH", TooltipLong="CPJH", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(HH=LENGTH, TooltipShort="HH")
@param(HL=LENGTH, TooltipShort="HL")
@param(HT=LENGTH, TooltipShort="HT")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJH(s, D=114.3, L=150.0, HH=0.0, HL=0.0, HT=0.0, OF=-1.0, ID='CPJH', **kw):
    try:
        D2 = float(kw['D2'])
    except KeyError:
        D2 = D
    R1 = D / 2.0
    OF = getThickness(D, OF=OF)
    if areEqual(D, D2):
        o0 = CYLINDER(s, R=R1, H=L, O=0.0).rotateY(90.0)
    else:
        o0 = (CYLINDER(s, R=R1, H=L / 2.0, O=0.0)).rotateY(90.0)
        R2 = D2 / 2.0
        o3 = ((CYLINDER(s, R=R2, H=L / 2.0, O=0.0)).rotateY(90.0)).translate((L / 2.0, 0.0, 0.0))
        o0.uniteWith(o3)
        o3.erase()
    o2 = CPJHS(s, D=D, H=HH, L=HL, T=HT, OF=OF, D2=D2).translate((L / 2.0, 0.0, 0.0))
    o0.uniteWith(o2)
    o2.erase()
    if OF > 0.0:
        Drill = True
    else:
        Drill = False
    if Drill:
        sR1 = R1 - OF
        if areEqual(D, D2):
            o1 = CYLINDER(s, R=sR1, H=L, O=0.0).rotateY(90.0)
        else:
            o1 = (CYLINDER(s, R=sR1, H=L / 2.0, O=0.0)).rotateY(90.0)
            sR2 = R2 - OF
            o4 = ((CYLINDER(s, R=sR2, H=L / 2.0, O=0.0)).rotateY(90.0)).translate((L / 2.0, 0.0, 0.0))
            o1.uniteWith(o4)
            o4.erase()
        o0.subtractFrom(o1)
        o1.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((L, 0, 0), (1, 0, 0))
