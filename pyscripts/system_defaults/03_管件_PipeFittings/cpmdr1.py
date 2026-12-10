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


@activate(Group="Support", TooltipShort="CPMDR1", TooltipLong="CPMDR1", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L=LENGTH, TooltipShort="L")
@param(LL=LENGTH, TooltipShort="LL")
@param(LR=LENGTH, TooltipShort="LR")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(V1=INT, TooltipShort="V1")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDR1(s, D1=114.3, D2=0.0, D3=0.0, L=600.0, LL=0.0, LR=0.0, H=200.0, H1=150.0, V1=1, R2=75.0, OF=-1.0, ID='CPMDR1', **kw):
    defTest = False
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        if V1 == 1:
            D3 = D1
        else:
            D3 = D2
    if H1 <= 0.0:
        H1 = H / 2.0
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
    if V1 == 1:
        xL1 = LL
    else:
        xL1 = L - LR
    OF = getThickness(D=D1, OF=OF)
    o0 = (CYLINDER(s, R=D3 / 2.0, H=H1 + R2, O=0.0)).translate((xL1, 0.0, -R2))
    o1 = CPMDR(s, D=D1, D2=D2, D3=D3, L=L, LL=LL, LR=LR, H=H, R2=R2, OF=OF)
    o0.uniteWith(o1)
    o1.erase()
    if OF > 0.0:
        O3 = getInsideDiameter(D=D3, OF=OF, Ever=1)
        s0 = (CYLINDER(s, R=O3 / 2.0, H=H1 + R2, O=0.0)).translate((xL1, 0.0, -R2))
        o0.subtractFrom(s0)
        s0.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((xL1, 0.0, H1), (0.0, 0.0, 1.0), 0.0)
