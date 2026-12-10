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


@activate(Group="Support", TooltipShort="CPJB_HMMJ", TooltipLong="CPJB_HMMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H=LENGTH, TooltipShort="H")
@param(L1=LENGTH, TooltipShort="L1")
@param(I=LENGTH, TooltipShort="I")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_HMMJ(s, D=25.0, L=10.0, H=38.5, L1=10.0, I=7.5, OF=-1.0, ID='CPJB_HMMJ', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    O = getInsideDiameter(D, OF=OF, Ever=1, mustCalc=True)
    O2 = getInsideDiameter(O, OF=OF, Ever=1)
    noRight = False
    if L1 == -2 or (I == -2):
        noRight = True
        L1 = 0.0
        I = 0.0
    if L1 == 0.0:
        L1 = I
    o0 = ((CYLINDER(s, R=D / 2.0, H=(L - L1) + I, O=0.0)).rotateY(-90.0)).translate(((L - L1) + I, 0.0, 0.0))
    o1 = CON_HM(s, D=D, H=H, O2=O2, OF=OF)
    o0.uniteWith(o1)
    o1.erase()
    if (not noRight):
        o2 = CON_MJ(s, D1=D, D2=0.0, L=L1, OF=OF, NOEXT=1).translate(((L - L1) + I, 0.0, 0.0))
        o0.uniteWith(o2)
        o2.erase()
    if OF > 0.0:
        o3 = ((CYLINDER(s, R=O2 / 2.0, H=H + L, O=0.0)).rotateY(90.0)).translate((-H, 0.0, 0.0))
        o0.subtractFrom(o3)
        o3.erase()
        o4 = ((CYLINDER(s, R=O / 2.0, H=(L - L1) + I, O=0.0)).rotateY(-90.0)).translate(((L - L1) + I, 0.0, 0.0))
        o0.subtractFrom(o4)
        o4.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
