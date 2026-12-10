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
from varmain.valvsub.cpva001sub.cpva001000sub.cpva001000_n_n_ import *
from varmain.valvsub.cpva001sub.cpva001_util import *
from varmain.valvsub.cpvxsub.cpvx201 import *
from varmain.valvsub.cpvxsub.cpvx202 import *


@activate(Group="Support", TooltipShort="CPVR001000_N_N_", TooltipLong="CPVR001000_N_N_", LengthUnit="mm", Ports=1)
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
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(DA=LENGTH, TooltipShort="DA")
@param(HA=LENGTH, TooltipShort="HA")
@param(isPilot=INT, TooltipShort="isPilot")
@param(ID=STRING, TooltipShort="组件标识")
def CPVR001000_N_N_(s, D1=114.3, D2=0.0, L1=175.0, L2=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, A=0.0, OF=-1.0, D31=-1.0, D32=0.0, L31=-1.0, L32=0.0, B1=0.0, B2=0.0, DA=225.0, HA=345.0, isPilot=0, ID='CPVR001000_N_N_', **kw):
    vC = CPVA001CORRV(D1=D1, D2=D2, L1=L1, L2=L2, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, A=A, OF=OF, L31=L31, L32=L32, D31=D31, D32=D32, I1=None, I2=None)
    oV = CPVA001000_N_N_(s, D1=vC[1], D2=vC[0], L1=vC[3], L2=vC[2], H1=vC[5], H2=vC[4], B1=vC[30], B2=vC[29], W1=vC[32], W2=vC[31], A=vC[11], OF=vC[18], D31=vC[24], D32=vC[23], L31=vC[22], L32=vC[21])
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
