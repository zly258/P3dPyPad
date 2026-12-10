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
from varmain.teesub.cptpsub.cptp import *
from varmain.teesub.cptpsub.cptp_util import *


@activate(Group="Support", TooltipShort="CPTP_POFOFOF", TooltipLong="CPTP_POFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(H3=LENGTH, TooltipShort="H3")
@param(R3=LENGTH, TooltipShort="R3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(ID=STRING, TooltipShort="组件标识")
def CPTP_POFOFOF(s, D1=114.3, D2=0.0, D3=0.0, L1=350.0, L2=100.0, L3=300.0, H3=230.0, R3=0.0, A=0.0, OF=-1.0, I1=20.0, I2=0.0, I3=0.0, ID='CPTP_POFOFOF', **kw):
    if I1 == -2.0:
        I1 = 0.0
    if I2 == 0.0:
        I2 = I1
    else:
        if I2 == -2.0:
            I2 = 0.0
    if I3 == 0.0:
        I3 = I1
    else:
        if I3 == -2.0:
            I3 = 0.0
    vC = CPTPCORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, A=A, OF=OF, L12=None, I1=I1, L22=None, I2=I2, L32=None, I3=I3, Ever=1, FN=None, CPSTYPE=None, POF=True)
    o0 = CPTP(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[27] + I1, L2=vC[28] + I2, L3=vC[29] + I3, H3=vC[55], R3=vC[56], A=vC[7], OF=vC[6])
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[28], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint(vC[15], vC[18], vC[51])
    s.setPoint(vC[16], vC[19], vC[52])
    s.setPoint(vC[17], vC[20], vC[53])
