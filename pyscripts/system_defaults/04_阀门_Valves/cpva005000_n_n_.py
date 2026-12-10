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
from varmain.valvsub.cpva005sub.cpva005000sub.cpva005000 import *
from varmain.valvsub.cpva005sub.cpva005_util import *


@activate(Group="Support", TooltipShort="CPVA005000_N_N_", TooltipLong="CPVA005000_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(HB=LENGTH, TooltipShort="HB")
@param(WB=LENGTH, TooltipShort="WB")
@param(LB=LENGTH, TooltipShort="LB")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPVA005000_N_N_(s, D1=114.3, D2=0.0, L1=175.0, L2=0.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, HB=220.0, WB=240.0, LB=260.0, A=0.0, OF=-1.0, D31=-1.0, D32=0.0, L31=-1.0, L32=0.0, B1=0.0, B2=0.0, ID='CPVA005000_N_N_', **kw):
    vC = CPVA005CORRV(D1=D1, D2=D2, L1=L1, L2=L2, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, LB=LB, WB=WB, HB=HB, A=A, OF=OF, L31=L31, L32=L32, D31=D31, D32=D31, I1=None, I2=None)
    oV = CPVA005000(s, **{'D1': vC[0], 'D2': vC[1], 'L1': vC[8], 'L2': vC[9], 'LB': vC[33], 'WB': vC[34], 'HB': vC[35], 'H1': vC[4], 'H2': vC[5], 'B1': vC[29], 'B2': vC[30], 'W1': vC[36], 'W2': vC[37], 'A': vC[11], 'OF': vC[18]})
    s.setPoint(vC[12], vC[13], vC[38])
    s.setPoint(vC[14], vC[15], vC[39])
    oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[16] == 0:
        oP3 = (((CYLINDER(s, R=vC[0] / 2.0, H=vC[25], O=getInsideDiameter(D=vC[0], OF=vC[18], Ever=1) / 2.0)).rotateY(-90.0)).translate((vC[2], 0, 0))).rotateZ(vC[10])
        oL3 = (((CYLINDER(s, R=vC[23] / 2.0, H=vC[21], O=vC[0] / 2.0)).rotateY(-90.0)).translate((vC[2], 0, 0))).rotateZ(vC[10])
        oL3.uniteWith(oP3)
        oP3.erase()
        oTMP.uniteWith(oL3)
        oL3.erase()
    if vC[17] == 0:
        oP4 = (((CYLINDER(s, R=vC[1] / 2.0, H=vC[26], O=getInsideDiameter(D=vC[1], OF=vC[18], Ever=1) / 2.0)).rotateY(-90.0)).translate((vC[3], 0, 0))).rotateZ(-90.0)
        oL4 = (((CYLINDER(s, R=vC[24] / 2.0, H=vC[22], O=vC[1] / 2.0)).rotateY(-90.0)).translate((vC[3], 0, 0))).rotateZ(-90.0)
        oL4.uniteWith(oP4)
        oP4.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[18] > 0.0:
        oC7 = CPVA005000_Drill(s, D1=vC[0], D2=vC[1], OF=vC[18], L1=vC[2], L2=vC[3], A=vC[10])
        oTMP.subtractFrom(oC7)
        oC7.erase()
        return
