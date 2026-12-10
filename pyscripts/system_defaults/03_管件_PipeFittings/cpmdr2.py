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
from varmain.miscellaneoussub.cpmdsub.cpmdrsub.cpmdr import *


@activate(Group="Support", TooltipShort="CPMDR2", TooltipLong="CPMDR2", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR2(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, H2=0.0, R2=75.0, OF=-1.0, ID='CPMDR2', **kw):
    defTest = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D1
    if D4 <= 0.0:
        D4 = D2
    if H1 <= 0.0:
        H1 = H / 2.0
    if H2 <= 0.0:
        H2 = H1
    if R2 <= 0.0:
        R2 = (H / 2.0) - (D1 * 0.0001)
    if (L - (R2 * 4.0)) < 0.0:
        R2 = (L / 4.0) - (D1 * 0.0001)
    if LL <= 0.0:
        LL = (L - (R2 * 2.0)) / 2.0
    if LL <= R2:
        LL = R2 + (D1 * 0.0001)
    if LR <= 0.0:
        LR = LL
    if LR <= R2:
        LR = R2 + (D1 * 0.0001)
    xL1 = LL
    xL2 = L - LR
    OF = getThickness(D=D1, OF=OF)
    o0 = (CYLINDER(s, R=D3 / 2.0, H=H1 + R2, O=0.0)).translate((xL1, 0.0, -R2))
    o1 = CPMDR(s, D=D1, D2=D2, L=L, LL=LL, LR=LR, H=H, R2=R2, OF=OF)
    o2 = (CYLINDER(s, R=D4 / 2.0, H=H2 + R2, O=0.0)).translate((xL2, 0.0, -R2))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    if OF > 0.0:
        O3 = getInsideDiameter(D=D3, OF=OF, Ever=1)
        O4 = getInsideDiameter(D=D4, OF=OF, Ever=1)
        s0 = (CYLINDER(s, R=O3 / 2.0, H=H1 + R2, O=0.0)).translate((xL1, 0.0, -R2))
        s1 = (CYLINDER(s, R=O4 / 2.0, H=H2 + R2, O=0.0)).translate((xL2, 0.0, -R2))
        s0.uniteWith(s1)
        s1.erase()
        o0.subtractFrom(s0)
        s0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((xL2, 0.0, H2), (0.0, 0.0, 1.0), 0.0)
