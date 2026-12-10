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
from varmain.crosssub.cpxlsub.cpxl import *
from varmain.crosssub.cpxlsub.cpxl_util import *


@activate(Group="Support", TooltipShort="CPXL_POFOFOFOF", TooltipLong="CPXL_POFOFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(ID=STRING, TooltipShort="组件标识")
def CPXL_POFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=350.0, L2=100.0, L3=250.0, L4=0.0, A1=0.0, A2=0.0, OF=-1.0, I1=25.0, I2=0.0, I3=0.0, I4=0.0, ID='CPXL_POFOFOFOF', **kw):
    vC = CPXLCORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, L4=L4, A1=A1, A2=A2, OF=OF, L11=None, I1=I1, L12=None, I2=I2, L13=None, I3=I3, L14=None, I4=I4, Ever=1, FN=None, CPSTYPE=None)
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    if I4 == 0.0:
        I4 = I3
    if I1 > 0.0:
        D1 = vC[0] + (vC[8] * 2.0)
    else:
        D1 = vC[0]
    if I2 > 0.0:
        D2 = vC[1] + (vC[8] * 2.0)
    else:
        D2 = vC[0]
    if I3 > 0.0:
        D3 = vC[2] + (vC[8] * 2.0)
    else:
        D3 = vC[0]
    if I4 > 0.0:
        D4 = vC[3] + (vC[8] * 2.0)
    else:
        D4 = vC[0]
    o0 = CPXL(s, D1=D1, D2=D2, D3=D3, D4=D4, L1=vC[4] + I1, L2=vC[5] + I2, L3=vC[6] + I3, L4=vC[7] + I4, A1=vC[9], A2=vC[70], OF=vC[8])
    oTMP = ((CYLINDER(s, R=D2 / 2.0, H=0.0001, O=(D2 - 0.0001) / 2.0)).rotateY(270)).translate((vC[35], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint(vC[18], vC[22], vC[66])
    s.setPoint(vC[19], vC[23], vC[67])
    s.setPoint(vC[20], vC[24], vC[68])
    s.setPoint(vC[21], vC[25], vC[69])
