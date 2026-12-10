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


@activate(Group="Support", TooltipShort="CPTP_OFOFOF", TooltipLong="CPTP_OFOFOF", LengthUnit="mm", Ports=1)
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
@param(L12=LENGTH, TooltipShort="L12")
@param(I1=LENGTH, TooltipShort="I1")
@param(L22=LENGTH, TooltipShort="L22")
@param(I2=LENGTH, TooltipShort="I2")
@param(L32=LENGTH, TooltipShort="L32")
@param(I3=LENGTH, TooltipShort="I3")
@param(ID=STRING, TooltipShort="组件标识")
def CPTP_OFOFOF(s, D1=114.3, D2=0.0, D3=0.0, L1=350.0, L2=100.0, L3=300.0, H3=230.0, R3=0.0, A=0.0, OF=-1.0, L12=30.0, I1=20.0, L22=0.0, I2=0.0, L32=0.0, I3=0.0, ID='CPTP_OFOFOF', **kw):
    vC = CPTPCORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, A=A, OF=OF, L12=L12, I1=I1, L22=L22, I2=I2, L32=L32, I3=I3, Ever=1, FN=None, CPSTYPE=None)
    o0 = CPTP(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[27], L2=vC[28], L3=vC[29], H3=vC[55], R3=vC[56], A=vC[7], OF=vC[6])
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[28], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not vC[24]):
        o1 = CON_OF(s, D1=vC[0], D2=0.0, L=vC[21], OF=vC[6]).rotateY(180).translate((-vC[27], 0.0, 0.0))
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[25]):
        o2 = CON_OF(s, D1=vC[1], D2=0.0, L=vC[22], OF=vC[6]).translate((vC[28], 0.0, 0.0))
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[26]):
        o3 = CON_OF(s, D1=vC[2], D2=0.0, L=vC[23], OF=vC[6]).rotateZ(180.0).translate((-vC[29], vC[55], 0.0))
        oTMP.uniteWith(o3)
        o3.erase()
    s.setPoint(vC[15], vC[18], vC[51])
    s.setPoint(vC[16], vC[19], vC[52])
    s.setPoint(vC[17], vC[20], vC[53])
