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
from varmain.weldentsub.cpnssub.cpns import *
from varmain.weldentsub.cpnssub.cpns_util import *


@activate(Group="Support", TooltipShort="CPNS_W_N_", TooltipLong="CPNS_W_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(W=LENGTH, TooltipShort="W")
@param(A=ANGLE, TooltipShort="A")
@param(D2=LENGTH, TooltipShort="D2")
@param(D1=LENGTH, TooltipShort="D1")
@param(L1=LENGTH, TooltipShort="L1")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNS_W_N_(s, D=114.3, L=100.0, W=164.0, A=0.0, D2=0.0, D1=-1.0, L1=-1.0, OF=-1.0, ID='CPNS_W_N_', **kw):
    vC = CPNS_util(D=D, D2=D2, W=W, A=A, OF=OF, L=L, L1=L1, I=None, D1=D1)
    R = vC[0] / 2.0
    R2 = vC[1] / 2.0
    R3 = vC[17] / 2.0
    o0 = CPNS(s, D=vC[0], L=vC[14], W=W, A=vC[2], D2=vC[1], OF=vC[4])
    pA0 = o0.pointAt(0)
    pD0 = o0.directionAt(0)
    pD1 = o0.directionAt(1)
    o1 = CYLINDER(s, R=R3, H=vC[16], O=R).rotateY(90.0).rotateZ(asDegrees(pD1.theta())).translate(vC[9])
    oTMP = (((CYLINDER(s, R=R, H=0.001, O=R - 0.01)).rotateY(90.0)).rotateZ(asDegrees(pD1.theta()))).translate(vC[9])
    oTMP.uniteWith(o0)
    o0.erase()
    oTMP.uniteWith(o1)
    o1.erase()
    s.setPoint(pA0, pD0)
    s.setPoint(vC[15], pD1)
