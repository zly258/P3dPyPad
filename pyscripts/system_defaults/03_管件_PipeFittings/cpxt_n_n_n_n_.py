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


@activate(Group="Support", TooltipShort="CPXT_N_N_N_N_", TooltipLong="CPXT_N_N_N_N_", LengthUnit="mm", Ports=1)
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
@param(D11=LENGTH, TooltipShort="D11")
@param(L12=LENGTH, TooltipShort="L12")
@param(D12=LENGTH, TooltipShort="D12")
@param(L13=LENGTH, TooltipShort="L13")
@param(D13=LENGTH, TooltipShort="D13")
@param(L14=LENGTH, TooltipShort="L14")
@param(D14=LENGTH, TooltipShort="D14")
@param(ID=STRING, TooltipShort="组件标识")
def CPXT_N_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=200.0, L2=0.0, L3=0.0, L4=0.0, OF=-1.0, L11=-1.0, D11=-1.0, L12=0.0, D12=0.0, L13=0.0, D13=0.0, L14=0.0, D14=0.0, ID='CPXT_N_N_N_N_', **kw):
    vC = CPXTCORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, OF=OF, D11=D11, D12=D12, D13=D13, D14=D14, L11=L11, L12=L12, L13=L13, L14=L14, Ever=1, FN=2, CPSTYPE=None)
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
        o1 = (CYLINDER(s, R=vC[42] / 2.0, H=vC[26], O=vC[10])).rotateY(90.0)
        pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(vC[34], 0, 0)
        o1.rotateZ(asDegrees(pD1.theta())).translate(pP1)
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[31]):
        o2 = (CYLINDER(s, R=vC[43] / 2.0, H=vC[27], O=vC[11])).rotateY(90.0)
        pP2 = mTransform().rotateZ(pD2.theta()) * mPoint(vC[35], 0, 0)
        o2.rotateZ(asDegrees(pD2.theta())).translate(pP2)
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[32]):
        o3 = (CYLINDER(s, R=vC[44] / 2.0, H=vC[28], O=vC[12])).rotateY(90.0)
        pP3 = (mTransform().rotateZ(pD3.theta()).rotateX(asRadiants(vC[9] / 2.0))) * mPoint(vC[36], 0, 0)
        (o3.rotateZ(asDegrees(pD3.theta())).rotateX(vC[9] / 2.0)).translate(pP3)
        oTMP.uniteWith(o3)
        o3.erase()
    if (not vC[33]):
        o4 = (CYLINDER(s, R=vC[45] / 2.0, H=vC[29], O=vC[13])).rotateY(90.0)
        pP4 = (mTransform().rotateZ(pD4.theta()).rotateX(asRadiants(0.0 - (vC[9] / 2.0)))) * mPoint(vC[37], 0, 0)
        (o4.rotateZ(asDegrees(pD4.theta())).rotateX(0.0 - (vC[9] / 2.0))).translate(pP4)
        oTMP.uniteWith(o4)
        o4.erase()
    s.setPoint(vC[18], vC[22], vC[68])
    s.setPoint(vC[19], vC[23], vC[69])
    s.setPoint(vC[20], vC[24], vC[70])
    s.setPoint(vC[21], vC[25], vC[71])
