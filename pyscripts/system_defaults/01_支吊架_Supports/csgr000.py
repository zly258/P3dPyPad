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
from varmain.supportssub.csgrsub.csgr000 import *


@activate(Group="Support", TooltipShort="CSGR000", TooltipLong="CSGR000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(RD=LENGTH, TooltipShort="RD")
@param(RL=LENGTH, TooltipShort="RL")
@param(RDI=LENGTH, TooltipShort="RDI")
@param(RLI=LENGTH, TooltipShort="RLI")
@param(RLIU=INT, TooltipShort="RLIU")
@param(RTYPE=INT, TooltipShort="RTYPE")
@param(W=LENGTH, TooltipShort="W")
@param(WD=LENGTH, TooltipShort="WD")
@param(test=LENGTH, TooltipShort="test")
@param(ID=STRING, TooltipShort="组件标识")
def CSGR000(s, D=116.0, RD=80.0, RL=150.0, RDI=0.0, RLI=50.0, RLIU=1, RTYPE=0, W=0.0, WD=0.0, test=False, ID='CSGR000', **kw):
    R1, R2, R3, RC, RD, RDI, RLI, LM = CSGR000_util(D=D, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE)
    if RTYPE == 0:
        o0 = CYLINDER(s, R=R2, H=RL, O=0.0).rotateX(90.0).translate((0.0, RL / 2.0, 0.0))
        o1 = TORUS(s, R1=RC, R2=R1).rotateX(90.0)
        o2 = TORUS(s, R1=RC, R2=R1).rotateX(90.0).translate((0.0, LM, 0.0))
        o3 = TORUS(s, R1=RC, R2=R1).rotateX(90.0).translate((0.0, -LM, 0.0))
        o1.uniteWith(o2)
        o2.erase()
        o1.uniteWith(o3)
        o3.erase()
        sL = (RL - LM) / 2.0
        if (LM / 2.0) < sL:
            o2 = ((CYLINDER(s, R=RC + R1, H=sL, O=R3)).rotateX(-90.0)).translate((0.0, LM, 0.0))
            o3 = ((CYLINDER(s, R=RC + R1, H=sL, O=R3)).rotateX(90.0)).translate((0.0, -LM, 0.0))
            o1.uniteWith(o2)
            o2.erase()
            o1.uniteWith(o3)
            o3.erase()
        o0.subtractFrom(o1)
        o1.erase()
    else:
        if RTYPE == 1:
            o0 = ((CONE(s, R1=R2, R2=R3, H=RL / 2.0, E=0)).rotateX(90.0)).translate((0.0, RL / 2.0, 0.0))
            o1 = ((CONE(s, R1=R2, R2=R3, H=RL / 2.0, E=0)).rotateX(-90.0)).translate((0.0, -RL / 2.0, 0.0))
            o0.uniteWith(o1)
            o1.erase()
        else:
            if RTYPE == 2:
                o0 = ((CONE(s, R1=R2, R2=R3, H=(RL - RLI) / 2.0, E=0)).rotateX(90.0)).translate((0.0, RL / 2.0, 0.0))
                o1 = ((CONE(s, R1=R2, R2=R3, H=(RL - RLI) / 2.0, E=0)).rotateX(-90.0)).translate((0.0, -RL / 2.0, 0.0))
                o0.uniteWith(o1)
                o1.erase()
                if RLIU:
                    R4 = R3 * 0.8
                    o2 = CYLINDER(s, R=R4, H=RLI, O=0.0).rotateX(90.0).translate((0.0, RLI / 2.0, 0.0))
                    o0.uniteWith(o2)
                    o2.erase()
                    if R4 > (RC - R1):
                        o3 = TORUS(s, R1=RC, R2=R1).rotateX(90.0)
                        o0.subtractFrom(o3)
                        o3.erase()
            else:
                if RTYPE == 3:
                    o0 = CYLINDER(s, R=R2, H=RL, O=0.0).rotateX(90.0).translate((0.0, RL / 2.0, 0.0))
    if W > 0.0 and WD > 0.0:
        sL = (W - RL) / 2.0
        o1 = ((CYLINDER(s, R=WD / 2.0, H=sL, O=0.0)).rotateX(-90.0)).translate((0.0, RL / 2.0, 0.0))
        o2 = ((CYLINDER(s, R=WD / 2.0, H=sL, O=0.0)).rotateX(90.0)).translate((0.0, -(RL / 2.0), 0.0))
        o0.uniteWith(o1)
        o1.erase()
        o0.uniteWith(o2)
        o2.erase()
    o0.translate((0.0, 0.0, -RC))
    if test:
        oX = CYLINDER(s, R=R1, H=R1, O=0.0).rotateY(90.0).translate((-(R1 / 2.0), 0.0, 0.0))
    s.setPoint((0, 0, 0), (-1, 0, 0))


def CSGR000_util(D=116.0, RD=80.0, RL=150.0, RDI=0.0, RLI=0.0, RTYPE=0, **kw):
    R1 = D / 2.0
    if RDI <= 0.0:
        RDI = RD / 2.0
    R2 = RD / 2.0
    LM = 0.0
    if RTYPE < 3:
        R3 = RDI / 2.0
    else:
        R3 = RD / 4.0
    if RTYPE == 0:
        RC = R3 + R1
        LM = (sqrt(pow(R1, 2.0) - (pow(RC - R2, 2.0)))) * 2.0
    else:
        if RTYPE == 1:
            aa = atan((R2 - R3) / (RL / 2.0))
            ab = asRadiants(90.0) - aa
            RC = ((R1 * sin(ab)) + ((R1 * cos(ab)) * tan(aa))) + R3
        else:
            if RTYPE == 2:
                if RLI <= 0.0:
                    RLI = RL / 3.0
                aa = atan((R2 - R3) / ((RL - RLI) / 2.0))
                ab = asRadiants(90.0) - aa
                RC = (((R1 * sin(ab)) + ((R1 * cos(ab)) * tan(aa))) + R3) - ((RLI / 2.0) * tan(aa))
            else:
                if RTYPE == 3:
                    RC = R1 + R2
    return (R1, R2, R3, RC, RD, RDI, RLI, LM)
