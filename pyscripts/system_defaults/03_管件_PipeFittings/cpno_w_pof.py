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
from varmain.weldentsub.cpnosub.cpno import *
from varmain.weldentsub.cpnosub.cpno_util import *


@activate(Group="Support", TooltipShort="CPNO_W_POF", TooltipLong="CPNO_W_POF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(R=LENGTH, TooltipShort="R")
@param(L=LENGTH, TooltipShort="L")
@param(D2=LENGTH, TooltipShort="D2")
@param(A=ANGLE, TooltipShort="A")
@param(I=LENGTH, TooltipShort="I")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNO_W_POF(s, D=114.3, R=300.0, L=100.0, D2=0.0, A=90.0, I=20.0, OF=-1.0, ID='CPNO_W_POF', **kw):
    vC = CPNO_util(D=D, D2=D2, OF=OF, L=L, R=R, A=A, I=I)
    R1 = vC[0] / 2.0
    o1 = CPNO(s, D=vC[0], R=vC[6], L=L, D2=vC[1], A=vC[2], OF=vC[4])
    pA1o = o1.pointAt(0)
    pA2o = o1.pointAt(1)
    pD1 = o1.directionAt(0)
    pD2 = o1.directionAt(1)
    A2 = pD2.theta()
    oTMP = (((CYLINDER(s, R=R1, H=I, O=R1 - vC[4])).rotateY(90.0)).rotateZ(asDegrees(A2))).translate(pA2o)
    oTMP.uniteWith(o1)
    o1.erase()
    s.setPoint(pA1o, pD1)
    s.setPoint(pA2o, pD2)
