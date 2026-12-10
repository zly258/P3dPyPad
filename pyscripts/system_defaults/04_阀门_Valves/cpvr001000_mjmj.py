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
from varmain.valvsub.cpva001sub.cpva001000sub.cpva001000_mjmj import *
from varmain.valvsub.cpva001sub.cpva001_util import *
from varmain.valvsub.cpvxsub.cpvx201 import *
from varmain.valvsub.cpvxsub.cpvx202 import *


@activate(Group="Support", TooltipShort="CPVR001000_MJMJ", TooltipLong="CPVR001000_MJMJ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(DA=LENGTH, TooltipShort="DA")
@param(HA=LENGTH, TooltipShort="HA")
@param(isPilot=INT, TooltipShort="isPilot")
@param(ID=STRING, TooltipShort="组件标识")
def CPVR001000_MJMJ(s, D1=114.3, D2=0.0, L1=175.0, L2=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, A=0.0, OF=-1.0, L3=30.0, L4=0.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, DA=225.0, HA=345.0, isPilot=0, ID='CPVR001000_MJMJ', **kw):
    vC = CPVA001CORRV(D1=D1, D2=D2, L1=L1, L2=L2, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, A=A, OF=OF, L3=L3, L4=L4, I1=I1, I2=I2)
    oV = CPVA001000_MJMJ(s, D1=vC[1], D2=vC[0], L1=vC[3], L2=vC[2], H1=vC[5], H2=vC[4], B1=vC[30], B2=vC[29], W1=vC[32], W2=vC[31], A=vC[11], OF=vC[18], L3=vC[7], L4=vC[6], I1=vC[20], I2=vC[19])
    pP1 = oV.pointAt(1)
    pD1 = oV.directionAt(1)
    pP2 = oV.pointAt(0)
    pD2 = oV.directionAt(0)
    s.setPoint(pP1, pD1, vC[34])
    s.setPoint(pP2, pD2, vC[33])
    oA = None
    if HA > 0.0:
        if isPilot > 0:
            oA = CPVX202(s, D=DA, H=HA).rotateX(-90.0).rotateY(90.0)
        else:
            oA = CPVX201(s, D=DA, H=HA).rotateX(-90.0).rotateY(90.0)
    oTMP = CYLINDER(s, R=0.0001, H=0.0001, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if oA:
        oTMP.uniteWith(oA)
        oA.erase()
        return
