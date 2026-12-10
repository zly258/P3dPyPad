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
from varmain.weldentsub.cpnssub.cpns import *
from varmain.weldentsub.cpnssub.cpns_util import *


@activate(Group="Support", TooltipShort="CPNS_W_F_", TooltipLong="CPNS_W_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(W=LENGTH, TooltipShort="W")
@param(A=ANGLE, TooltipShort="A")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(B=LENGTH, TooltipShort="B")
@param(D11=LENGTH, TooltipShort="D11")
@param(D12=LENGTH, TooltipShort="D12")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNS_W_F_(s, D=114.3, L=100.0, W=164.0, A=0.0, D2=0.0, L1=44.0, B=22.0, D11=220.0, D12=0.0, W2=0.0, OF=-1.0, ID='CPNS_W_F_', **kw):
    vC = CPNS_util(D=D, D2=D2, W=W, A=A, OF=OF, L=L)
    R = vC[0] / 2.0
    R2 = vC[1] / 2.0
    if areEqual(W2, 0.0):
        W2 = D11
    if D11 < W2:
        WA2 = 90.0
    else:
        WA2 = 0.0
    o0 = CPNS(s, D=vC[0], L=vC[13], W=W, A=vC[2], D2=vC[1], OF=vC[4])
    pA0 = o0.pointAt(0)
    pD0 = o0.directionAt(0)
    pD1 = o0.directionAt(1)
    o1 = CPFWO(s, L=L1, B=B, D1=D11, D2=vC[18], D3=D12, W=W2).rotateZ(180.0).rotateZ(asDegrees(pD1.theta())).translate(vC[15])
    oTMP = (((CYLINDER(s, R=R, H=0.001, O=R - 0.01)).rotateY(90.0)).rotateZ(asDegrees(pD1.theta()))).translate(vC[9])
    oTMP.uniteWith(o0)
    o0.erase()
    oTMP.uniteWith(o1)
    o1.erase()
    s.setPoint(pA0, pD0)
    s.setPoint(vC[15], pD1, WA2)
