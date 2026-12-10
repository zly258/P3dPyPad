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
from varmain.crosssub.cpxtsub.cpxt import *
from varmain.crosssub.cpxtsub.cpxt_util import *


@activate(Group="Support", TooltipShort="CPXT_OFOFOFOF", TooltipLong="CPXT_OFOFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(OF=LENGTH, TooltipShort="OF")
@param(L11=LENGTH, TooltipShort="L11")
@param(I1=LENGTH, TooltipShort="I1")
@param(L12=LENGTH, TooltipShort="L12")
@param(I2=LENGTH, TooltipShort="I2")
@param(L13=LENGTH, TooltipShort="L13")
@param(I3=LENGTH, TooltipShort="I3")
@param(L14=LENGTH, TooltipShort="L14")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPXT_OFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=200.0, L2=0.0, L3=0.0, L4=0.0, OF=-1.0, L11=35.0, I1=25.0, L12=0.0, I2=0.0, L13=0.0, I3=0.0, L14=0.0, I4=0.0, ID='CPXT_OFOFOFOF', **kw):
    vC = CPXTCORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, OF=OF, L11=L11, I1=I1, L12=L12, I2=I2, L13=L13, I3=I3, L14=L14, I4=I4, Ever=1, FN=None, CPSTYPE=None)
    o0 = CPXT(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], L1=vC[34], L2=vC[35], L3=vC[36], L4=vC[37], A=vC[9], OF=vC[8])
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pA4 = o0.pointAt(3)
    pD4 = o0.directionAt(3)
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[35], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not vC[30]):
        o1 = CON_OF(s, D1=vC[0], D2=0.0, L=vC[26], OF=vC[8])
        pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(vC[34], 0, 0)
        o1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[31]):
        o2 = CON_OF(s, D1=vC[1], D2=0.0, L=vC[27], OF=vC[8])
        pP2 = mTransform().rotateZ(pD2.theta()) * mPoint(vC[35], 0, 0)
        o2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[32]):
        o3 = CON_OF(s, D1=vC[2], D2=0.0, L=vC[28], OF=vC[8])
        pP3 = (mTransform().rotateZ(pD3.theta()).rotateX(asRadiants(vC[9] / 2.0))) * mPoint(vC[36], 0, 0)
        (o3.rotateZ(asDegrees(pD3.theta())).rotateX(vC[9] / 2.0)).translate(pP3)
        oTMP.uniteWith(o3)
        o3.erase()
    if (not vC[33]):
        o4 = CON_OF(s, D1=vC[3], D2=0.0, L=vC[29], OF=vC[8])
        pP4 = (mTransform().rotateZ(pD4.theta()).rotateX(asRadiants(0.0 - (vC[9] / 2.0)))) * mPoint(vC[37], 0, 0)
        (o4.rotateZ(asDegrees(pD4.theta())).rotateX(0.0 - (vC[9] / 2.0))).translate(pP4)
        oTMP.uniteWith(o4)
        o4.erase()
    s.setPoint(vC[18], vC[22], vC[68])
    s.setPoint(vC[19], vC[23], vC[69])
    s.setPoint(vC[20], vC[24], vC[70])
    s.setPoint(vC[21], vC[25], vC[71])
