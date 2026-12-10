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


@activate(Group="Support", TooltipShort="CSGF004", TooltipLong="CSGF004", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(TT=LENGTH, TooltipShort="TT")
@param(L=LENGTH, TooltipShort="L")
@param(AL=LENGTH, TooltipShort="AL")
@param(SW=LENGTH, TooltipShort="SW")
@param(ST=LENGTH, TooltipShort="ST")
@param(ID=STRING, TooltipShort="组件标识")
def CSGF004(s, D=115.0, D1=52.5, D2=100.0, TT=5.0, L=200.0, AL=150.0, SW=150.0, ST=10.0, ID='CSGF004', **kw):
    if AL <= 0.0 or (L < AL):
        AL = (3.0 * L) / 4.0
    if TT < 0.0:
        TT = 0.0
    L1 = (L - AL) - TT
    o1 = (CYLINDER(s, R=D1 / 2.0, H=L1)).translate((0.0, 0.0, -L1 - TT))
    o2 = (CYLINDER(s, R=D / 2.0, H=AL)).translate((0.0, 0.0, -L))
    o1.uniteWith(o2)
    o2.erase()
    if ST > 0.0:
        if SW < 0.0:
            SW = 1.05 * D
        o2 = BOX(s, L=SW, H=SW, W=ST).translate((0.0, 0.0, -(L - (ST / 2.0))))
        o1.uniteWith(o2)
        o2.erase()
    if TT > 0.0:
        if D2 <= 0.0:
            D2 = 1.2 * D1
        o2 = (CYLINDER(s, R=D2 / 2.0, H=TT)).translate((0.0, 0.0, -TT))
        o1.uniteWith(o2)
        o2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setLinearDimension('L', (0, 0, 0), (0, 0, -L))
