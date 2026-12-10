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
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPJB_HMF_", TooltipLong="CPJB_HMF_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H=LENGTH, TooltipShort="H")
@param(L1=LENGTH, TooltipShort="L1")
@param(B=LENGTH, TooltipShort="B")
@param(D1=LENGTH, TooltipShort="D1")
@param(D3=LENGTH, TooltipShort="D3")
@param(W=LENGTH, TooltipShort="W")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPJB_HMF_(s, D=25.0, L=40.0, H=38.5, L1=38.0, B=16.0, D1=105.0, D3=40.0, W=0.0, OF=-1.0, ID='CPJB_HMF_', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    O = getInsideDiameter(D, OF=OF, Ever=1, mustCalc=True)
    O2 = getInsideDiameter(O, OF=OF, Ever=1)
    noRight = False
    if L1 == -2 or (B == -2):
        noRight = True
        L1 = 0.0
    if (not noRight):
        if L1 == 0.0:
            L1 = L
        if L1 <= L:
            L1 = L1 - (D * 0.001)
    o0 = ((CYLINDER(s, R=D / 2.0, H=L, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
    o1 = CON_HM(s, D=D, H=H, O2=O2, OF=OF)
    o0.uniteWith(o1)
    o1.erase()
    if areEqual(W, 0.0):
        W = D1
    if D1 < W:
        WA = 90.0
    else:
        WA = 0.0
    if (not noRight):
        o2 = CPFWO(s, L=L1, B=B, D1=D1, D2=D, D3=D3, W=W).rotateZ(180.0).translate((L, 0.0, 0.0))
        o0.uniteWith(o2)
        o2.erase()
    if OF > 0.0:
        o3 = ((CYLINDER(s, R=O2 / 2.0, H=H + L, O=0.0)).rotateY(90.0)).translate((-H, 0.0, 0.0))
        o0.subtractFrom(o3)
        o3.erase()
        o4 = ((CYLINDER(s, R=O / 2.0, H=L, O=0.0)).rotateY(-90.0)).translate((L, 0.0, 0.0))
        o0.subtractFrom(o4)
        o4.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), WA)
