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


@activate(Group="Support", TooltipShort="CPJHS", TooltipLong="CPJHS", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(H=LENGTH, TooltipShort="H")
@param(L=LENGTH, TooltipShort="L")
@param(T=LENGTH, TooltipShort="T")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJHS(s, D=114.3, H=0.0, L=0.0, T=0.0, OF=-1.0, ID='CPJHS', **kw):
    D1 = D
    try:
        D2 = float(kw['D2'])
    except KeyError:
        D2 = D
    if D2 > D:
        D1 = D2
        D2 = D
    if L <= 0.0:
        L = D1 * 0.5
    if H <= 0.0:
        H = D1
    OF = getThickness(D1, OF=OF)
    sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    if T <= 0.0:
        T = sF * 4.0
    sFx = sF / 4.0
    x1 = BOX(s, L=T, W=H, H=L).translate((L / 2.0, 0.0, H / 2.0))
    x2 = (BOX(s, L=T, W=H, H=L).translate((L / 2.0, 0.0, H / 2.0))).rotateX(120.0)
    x1.uniteWith(x2)
    x2.erase()
    x3 = (BOX(s, L=T, W=H, H=L).translate((L / 2.0, 0.0, H / 2.0))).rotateX(-120.0)
    x1.uniteWith(x3)
    x3.erase()
    x4 = CYLINDER(s, R=H, H=L, O=0.0).rotateY(90.0)
    x1.intersectWith(x4)
    x4.erase()
    o1 = (CYLINDER(s, R=(D1 / 2.0) + sF, H=L, O=0.0)).rotateY(90.0)
    o1.uniteWith(x1)
    x1.erase()
    if (not OF == 0.0):
        o3 = (CYLINDER(s, R=D2 / 2.0, H=L, O=0.0)).rotateY(90.0)
        o1.subtractFrom(o3)
        o3.erase()
    o1.translate((-(L / 2.0), 0.0, 0.0))
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((0, 0, 0), (1, 0, 0))
