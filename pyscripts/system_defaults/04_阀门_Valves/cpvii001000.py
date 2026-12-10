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
from varmain.valvsub.cpvii001sub.cpvii001_util import *


@activate(Group="Support", TooltipShort="CPVII001000", TooltipLong="CPVII001000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(LS=LENGTH, TooltipShort="LS")
@param(DS=LENGTH, TooltipShort="DS")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(A=ANGLE, TooltipShort="A")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(N=LENGTH, TooltipShort="N")
@param(XROT=ANGLE, TooltipShort="XROT")
@param(ID=STRING, TooltipShort="组件标识")
def CPVII001000(s, D1=114.3, D2=0.0, L=350.0, LS=0.0, DS=0.0, H=250.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, A=0.0, B1=22.0, B2=0.0, N=1, XROT=0.0, ID='CPVII001000', **kw):
    vC = CPVII001CORRV(D1=D1, D2=D2, L=L, LS=LS, DS=DS, H=H, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, A=A, N=N, L1=0.0, L2=0.0, I1=None, I2=None)
    R1 = vC[0] / 2.0
    R2 = vC[1] / 2.0
    if vC[28] > 0.0:
        oF1 = (CPFLO(s, L=vC[28], D1=vC[37], D2=(R1 - vC[17]) * 2.0, W=vC[38])).rotateX(vC[35])
        R3 = R1 + vC[17]
        R4 = R1
    else:
        oF1 = None
        R3 = R1
        R4 = R1 - vC[17]
    if vC[29] > 0.0:
        oF2 = ((CPFLO(s, L=vC[29], D1=vC[39], D2=(R2 - vC[17]) * 2.0, W=vC[40])).rotateX(vC[36])).translate((vC[2] - vC[28], 0, 0))
        R5 = R2 + vC[17]
        R6 = R2
    else:
        oF2 = None
        R5 = R2
        R6 = R2 - vC[17]
    if vC[0] == vC[1]:
        oC1 = CYLINDER(s, R=R3, H=vC[2], O=0.0).rotateY(90).translate((0, 0, 0))
    else:
        oC1 = CONE(s, R1=R3, R2=R5, H=vC[2]).rotateY(90).translate((0, 0, 0))
    oC2 = ((CYLINDER(s, R=vC[4] / 2.0, H=vC[31], O=0.0)).rotateY(90.0 - vC[30])).translate((vC[3] + vC[28], 0, 0))
    oC1.uniteWith(oC2)
    oC2.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if vC[17] > 0.0:
        oC5 = CPVII001000_Drill(s, D1=vC[0], D2=vC[1], L=vC[2], OF=vC[17])
        oC1.subtractFrom(oC5)
        oC5.erase()
    oC1.rotateX(XROT)
    s.setPoint(vC[11], vC[12], vC[35])
    s.setPoint(vC[13], vC[14], vC[36])
