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
from varmain.flangesub.cpflo import *
from varmain.valvsub.cpvi004sub.cpvi004_util import *


@activate(Group="Support", TooltipShort="CPVI004000", TooltipLong="CPVI004000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(D3=LENGTH, TooltipShort="D3")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVI004000(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, H1=220.0, H2=0.0, D3=0.0, W1=0.0, W2=0.0, OF=-1.0, B1=22.0, B2=0.0, ID='CPVI004000', **kw):
    vC = CPVI004CORRV(D1=D1, D2=D2, L=L, LS=LS, H1=H1, H2=H2, D3=D3, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, L1=0.0, L2=0.0, I1=None, I2=None)
    R1 = vC[38] / 2.0
    R2 = vC[40] / 2.0
    R3 = vC[0] / 2.0
    R4 = vC[1] / 2.0
    if vC[30] > 0.0:
        oF1 = (CPFLO(s, L=vC[30], D1=vC[38], D2=(R3 - vC[17]) * 2.0, W=vC[39])).rotateX(vC[36])
    else:
        oF1 = None
    if vC[31] > 0.0:
        oF2 = ((CPFLO(s, L=vC[31], D1=vC[40], D2=(R4 - vC[17]) * 2.0, W=vC[41])).rotateX(vC[37])).translate(((vC[3] + vC[4]) + vC[30], 0, 0))
    else:
        oF2 = None
    oC1 = CONE(s, R1=R1, R2=0.0, H=vC[3]).rotateY(90).translate((vC[30], 0.0, 0.0))
    oC2 = CONE(s, R1=R2, R2=0.0, H=vC[4]).rotateY(-90).translate((vC[2] - vC[31], 0.0, 0.0))
    oC3 = SPHERE(s, R=vC[29]).translate((vC[30] + vC[3], 0, 0))
    sDist = vC[29] * 2.0
    if ((vC[2] - vC[30]) - vC[31]) < sDist:
        oS2 = (BOX(s, L=sDist, W=sDist, H=(vC[2] - vC[30]) - vC[31])).translate((vC[30] + vC[3], 0, 0))
        oS2.intersectWith(oC3)
        oC3.erase()
        oC3 = oS2
    oC1.uniteWith(oC3)
    oC3.erase()
    oC1.uniteWith(oC2)
    oC2.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if vC[17] > 0.0:
        oC5 = CPVI004000_Drill(s, D1=vC[0], D2=vC[1], L1=vC[3], L2=vC[4], H1=vC[38], H2=vC[40], OF=vC[17]).translate((vC[30], 0.0, 0.0))
        oC1.subtractFrom(oC5)
        oC5.erase()
    s.setPoint(vC[11], vC[12], vC[36])
    s.setPoint(vC[13], vC[14], vC[37])
