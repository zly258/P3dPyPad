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


@activate(Group="Support", TooltipShort="CYLSTACK202", TooltipLong="CYLSTACK202", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(C1=INT, TooltipShort="C1")
@param(W1=LENGTH, TooltipShort="W1")
@param(H1=LENGTH, TooltipShort="H1")
@param(C2=INT, TooltipShort="C2")
@param(W2=LENGTH, TooltipShort="W2")
@param(H2=LENGTH, TooltipShort="H2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CYLSTACK202(s, D1=100.0, D2=200.0, L1=50.0, L2=100.0, I1=0.0, I2=0.0, C1=0, W1=0.0, H1=0.0, C2=0, W2=0.0, H2=0.0, OF=-1.0, ID='CYLSTACK202', **kw):
    if PnP3dACPAdapterIgnoreWallThickness == False:
        if I1 > 0 or (I2 > 0):
            if OF == 0.0:
                OF = -1
    if D2 <= 0.0:
        D2 = D1
    o0 = (CYLINDER(s, R=D1 / 2.0, H=L1, O=0.0)).rotateY(90.0)
    o1 = ((CYLINDER(s, R=D2 / 2.0, H=L2, O=0.0)).rotateY(90.0)).translate((L1, 0, 0))
    o0.uniteWith(o1)
    o1.erase()
    Drill = 1
    if OF == -1:
        OF = (D1 - CON_OF_DIV(D1)) / 2.0
    else:
        if OF == 0.0:
            Drill = None
    if Drill:
        sL1 = L1
        sL2 = L2
        if D1 > D2:
            sL1 = L1 - OF
            sL2 = L2 + OF
        else:
            if D1 < D2:
                sL1 = L1 + OF
                sL2 = L2 - OF
            else:
                if I2 > 0.0:
                    sL1 = L1
                    sL2 = L2
                else:
                    sL1 = (L1 + L2) - OF
                    sL2 = None
        d0 = (CYLINDER(s, R=(D1 / 2.0) - OF, H=sL1, O=0.0)).rotateY(90.0)
        if sL2 and sL2 > 0.0:
            d1 = ((CYLINDER(s, R=(D2 / 2.0) - OF, H=sL2, O=0.0)).rotateY(90.0)).translate((sL1, 0, 0))
            d0.uniteWith(d1)
            d1.erase()
        o0.subtractFrom(d0)
        d0.erase()
    cL = L1 + L2
    if C1 > 0 and W1 > 0.0:
        h0 = CYLSTACK200_Sub(s, D=W1, L=H1, C=C1, cL=cL)
        o0.subtractFrom(h0)
        h0.erase()
    if C2 > 0 and W2 > 0.0:
        h0 = CYLSTACK200_Sub(s, D=W2, L=H2, C=C2, cL=cL).rotateY(180.0).translate((cL, 0.0, 0.0))
        o0.subtractFrom(h0)
        h0.erase()
    o0.translate((-I1, 0.0, 0.0))
    s.setPoint((0, 0, 0), (-1, 0, 0))
    if (not areEqual(D1, D2)):
        s.setPoint((((L1 - I1) + L2) - I2, 0, 0), (1, 0, 0))
        return


def CYLSTACK200_Sub(s, D=100.0, L=50.0, C=6, cL=0, ID='CYLSTACK200_Sub', **kw):
    if L <= 0.0:
        L = cL / 3.0
    if C > 4:
        aWidth = (D * sqrt(3.0)) / 3.0
        o0 = BOX(s, L=D, W=L, H=aWidth)
        o1 = BOX(s, L=D, W=L, H=aWidth).rotateZ(60.0)
        o2 = BOX(s, L=D, W=L, H=aWidth).rotateZ(-60.0)
        o0.uniteWith(o1)
        o1.erase()
        o0.uniteWith(o2)
        o2.erase()
        o0.rotateY(90.0).translate((L / 2.0, 0.0, 0.0))
    else:
        if C > 0:
            o0 = BOX(s, L=D, W=D, H=L).translate((L / 2.0, 0.0, 0.0))
    return o0
