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


@activate(Group="Support", TooltipShort="CYLSTACK108", TooltipLong="CYLSTACK108", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(D5=LENGTH, TooltipShort="D5")
@param(D6=LENGTH, TooltipShort="D6")
@param(D7=LENGTH, TooltipShort="D7")
@param(D8=LENGTH, TooltipShort="D8")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(L5=LENGTH, TooltipShort="L5")
@param(L6=LENGTH, TooltipShort="L6")
@param(L7=LENGTH, TooltipShort="L7")
@param(L8=LENGTH, TooltipShort="L8")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(C1=INT, TooltipShort="C1")
@param(C2=INT, TooltipShort="C2")
@param(C3=INT, TooltipShort="C3")
@param(C4=INT, TooltipShort="C4")
@param(C5=INT, TooltipShort="C5")
@param(C6=INT, TooltipShort="C6")
@param(C7=INT, TooltipShort="C7")
@param(C8=INT, TooltipShort="C8")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CYLSTACK108(s, D1=100.0, D2=200.0, D3=300.0, D4=400.0, D5=500.0, D6=600.0, D7=700.0, D8=800.0, L1=50.0, L2=100.0, L3=150.0, L4=200.0, L5=250.0, L6=300.0, L7=350.0, L8=400.0, I1=0.0, I2=0.0, C1=0, C2=0, C3=0, C4=0, C5=0, C6=0, C7=0, C8=6, OF=-1.0, ID='CYLSTACK108', **kw):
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
    if D5 <= 0.0:
        D5 = D4
    if D6 <= 0.0:
        D6 = D5
    if D7 <= 0.0:
        D7 = D6
    if D8 <= 0.0:
        D8 = D7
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
    o4 = CYLSTACK100_Sub(s, D=D5, L=L5, C=C5).translate((((L1 + L2) + L3) + L4, 0, 0))
    o0.uniteWith(o4)
    o4.erase()
    o5 = CYLSTACK100_Sub(s, D=D6, L=L6, C=C6).translate(((((L1 + L2) + L3) + L4) + L5, 0, 0))
    o0.uniteWith(o5)
    o5.erase()
    o6 = CYLSTACK100_Sub(s, D=D7, L=L7, C=C7).translate((((((L1 + L2) + L3) + L4) + L5) + L6, 0, 0))
    o0.uniteWith(o6)
    o6.erase()
    o7 = CYLSTACK100_Sub(s, D=D8, L=L8, C=C8).translate(((((((L1 + L2) + L3) + L4) + L5) + L6) + L7, 0, 0))
    o0.uniteWith(o7)
    o7.erase()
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
        sL5 = L5
        sL6 = L6
        sL7 = L7
        sL8 = L8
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
        if D3 > D4:
            sL3 = sL3 - OF
            sL4 = L4 + OF
        else:
            sL3 = sL3 + OF
            sL4 = L4 - OF
        if D4 > D5:
            sL4 = sL4 - OF
            sL5 = L5 + OF
        else:
            sL4 = sL4 + OF
            sL5 = L5 - OF
        if D5 > D6:
            sL5 = sL5 - OF
            sL6 = L6 + OF
        else:
            sL5 = sL5 + OF
            sL6 = L6 - OF
        if D6 > D7:
            sL6 = sL6 - OF
            sL7 = L7 + OF
        else:
            sL6 = sL6 + OF
            sL7 = L7 - OF
        if D7 > D8:
            sL7 = sL7 - OF
            sL8 = L8 + OF
        else:
            if D7 < D8:
                sL7 = sL7 + OF
                sL8 = L8 - OF
            else:
                if I2 > 0.0:
                    sL8 = L8
                else:
                    sL7 = (sL7 + L8) - OF
                    sL8 = None
        d0 = (CYLINDER(s, R=(D1 / 2.0) - OF, H=sL1, O=0.0)).rotateY(90.0)
        d1 = ((CYLINDER(s, R=(D2 / 2.0) - OF, H=sL2, O=0.0)).rotateY(90.0)).translate((sL1, 0, 0))
        d0.uniteWith(d1)
        d1.erase()
        d2 = ((CYLINDER(s, R=(D3 / 2.0) - OF, H=sL3, O=0.0)).rotateY(90.0)).translate((sL1 + sL2, 0, 0))
        d0.uniteWith(d2)
        d2.erase()
        d3 = ((CYLINDER(s, R=(D4 / 2.0) - OF, H=sL4, O=0.0)).rotateY(90.0)).translate(((sL1 + sL2) + sL3, 0, 0))
        d0.uniteWith(d3)
        d3.erase()
        d4 = ((CYLINDER(s, R=(D5 / 2.0) - OF, H=sL5, O=0.0)).rotateY(90.0)).translate((((sL1 + sL2) + sL3) + sL4, 0, 0))
        d0.uniteWith(d4)
        d4.erase()
        d5 = ((CYLINDER(s, R=(D6 / 2.0) - OF, H=sL6, O=0.0)).rotateY(90.0)).translate(((((sL1 + sL2) + sL3) + sL4) + sL5, 0, 0))
        d0.uniteWith(d5)
        d5.erase()
        d6 = ((CYLINDER(s, R=(D7 / 2.0) - OF, H=sL7, O=0.0)).rotateY(90.0)).translate((((((sL1 + sL2) + sL3) + sL4) + sL5) + sL6, 0, 0))
        d0.uniteWith(d6)
        d6.erase()
        if sL8 and sL8 > 0.0:
            d7 = ((CYLINDER(s, R=(D8 / 2.0) - OF, H=sL8, O=0.0)).rotateY(90.0)).translate(((((((sL1 + sL2) + sL3) + sL4) + sL5) + sL6) + sL7, 0, 0))
            d0.uniteWith(d7)
            d7.erase()
        o0.subtractFrom(d0)
        d0.erase()
    o0.translate((-I1, 0.0, 0.0))
    s.setPoint((0, 0, 0), (-1, 0, 0))
    if (not areEqual(D7, D8)):
        s.setPoint((((((((((L1 - I1) + L2) + L3) + L4) + L5) + L6) + L7) + L8) - I2, 0, 0), (1, 0, 0))
        return
