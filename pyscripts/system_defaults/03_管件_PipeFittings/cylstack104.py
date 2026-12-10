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
from varmain.cylinderstacksub.cylstack102 import *


@activate(Group="Support", TooltipShort="CYLSTACK104", TooltipLong="CYLSTACK104", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(C1=INT, TooltipShort="C1")
@param(C2=INT, TooltipShort="C2")
@param(C3=INT, TooltipShort="C3")
@param(C4=INT, TooltipShort="C4")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CYLSTACK104(s, D1=100.0, D2=200.0, D3=300.0, D4=400.0, L1=50.0, L2=100.0, L3=150.0, L4=200.0, I1=0.0, I2=0.0, C1=0, C2=0, C3=0, C4=6, OF=-1.0, ID='CYLSTACK104', **kw):
    if PnP3dACPAdapterIgnoreWallThickness == False:
        if I1 > 0 or (I2 > 0):
            if OF == 0.0:
                OF = -1
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D2
    if D4 <= 0.0:
        D4 = D3
    o0 = CYLSTACK100_Sub(s, D=D1, L=L1, C=C1)
    o1 = CYLSTACK100_Sub(s, D=D2, L=L2, C=C2).translate((L1, 0, 0))
    o0.uniteWith(o1)
    o1.erase()
    o2 = CYLSTACK100_Sub(s, D=D3, L=L3, C=C3).translate((L1 + L2, 0, 0))
    o0.uniteWith(o2)
    o2.erase()
    o3 = CYLSTACK100_Sub(s, D=D4, L=L4, C=C4).translate(((L1 + L2) + L3, 0, 0))
    o0.uniteWith(o3)
    o3.erase()
    Drill = 1
    if OF == -1:
        OF = (D1 - CON_OF_DIV(D1)) / 2.0
    else:
        if OF == 0.0:
            Drill = None
    if Drill:
        sL1 = L1
        sL2 = L2
        sL3 = L3
        sL4 = L4
        if D1 > D2:
            sL1 = L1 - OF
            sL2 = L2 + OF
        else:
            sL1 = L1 + OF
            sL2 = L2 - OF
        if D2 > D3:
            sL2 = sL2 - OF
            sL3 = L3 + OF
        else:
            sL2 = sL2 + OF
            sL3 = L3 - OF
        if OF > sL3:
            sL3 = L3
        if D3 > D4:
            sL3 = sL3 - OF
            sL4 = L4 + OF
        else:
            if D3 < D4:
                sL3 = sL3 + OF
                sL4 = L4 - OF
            else:
                if I2 > 0.0:
                    sL4 = L4
                else:
                    sL3 = (sL3 + L4) - OF
                    sL4 = None
        d0 = (CYLINDER(s, R=(D1 / 2.0) - OF, H=sL1, O=0.0)).rotateY(90.0)
        if sL2 and sL2 > 0.0:
            d1 = ((CYLINDER(s, R=(D2 / 2.0) - OF, H=sL2, O=0.0)).rotateY(90.0)).translate((sL1, 0, 0))
            d0.uniteWith(d1)
            d1.erase()
        d2 = ((CYLINDER(s, R=(D3 / 2.0) - OF, H=sL3, O=0.0)).rotateY(90.0)).translate((sL1 + sL2, 0, 0))
        d0.uniteWith(d2)
        d2.erase()
        if sL4 and sL4 > 0.0:
            d3 = ((CYLINDER(s, R=(D4 / 2.0) - OF, H=sL4, O=0.0)).rotateY(90.0)).translate(((sL1 + sL2) + sL3, 0, 0))
            d0.uniteWith(d3)
            d3.erase()
        o0.subtractFrom(d0)
        d0.erase()
    o0.translate((-I1, 0.0, 0.0))
    s.setPoint((0, 0, 0), (-1, 0, 0))
    if (not areEqual(D3, D4)):
        s.setPoint((((((L1 - I1) + L2) + L3) + L4) - I2, 0, 0), (1, 0, 0))
        return
