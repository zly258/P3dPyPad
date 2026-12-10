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
from varmain.valvsub.cpvii002sub.cpvii002000sub.cpvii002000 import *
from varmain.valvsub.cpvii002sub.cpvii002_util import *


@activate(Group="Support", TooltipShort="CPVII002000_N_N_", TooltipLong="CPVII002000_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(DS=LENGTH, TooltipShort="DS")
@param(H=LENGTH, TooltipShort="H")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(OF=LENGTH, TooltipShort="OF")
@param(D31=LENGTH, TooltipShort="D31")
@param(D32=LENGTH, TooltipShort="D32")
@param(L31=LENGTH, TooltipShort="L31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(N=LENGTH, TooltipShort="N")
@param(XROT=ANGLE, TooltipShort="XROT")
@param(ID=STRING, TooltipShort="组件标识")
def CPVII002000_N_N_(s, D1=114.3, D2=0.0, L=350.0, DS=0.0, H=250.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, D31=-1.0, D32=0.0, L31=-1.0, L32=0.0, B1=0.0, B2=0.0, N=1, XROT=0.0, ID='CPVII002000_N_N_', **kw):
    vC = CPVII002CORRV(D1=D1, D2=D2, L=L, DS=DS, H=H, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, N=N, L31=L31, L32=L32, D31=D31, D32=D32, I1=None, I2=None)
    oV = (CPVII002000(s, **{'D1': vC[0], 'D2': vC[1], 'L': vC[9] + vC[10], 'DS': vC[4], 'LS': vC[3], 'H': H, 'H1': vC[5], 'H2': vC[6], 'B1': vC[28], 'B2': vC[29], 'W1': vC[41], 'W2': vC[42], 'N': N, 'OF': vC[17], 'XROT': XROT})).translate((vC[24], 0, 0))
    bC = CPVII002CORRV(D1=vC[0], D2=vC[1], L=vC[9] + vC[10], DS=vC[4], H=H, H1=vC[5], H2=vC[6], B1=vC[28], B2=vC[29], W1=vC[41], W2=vC[42], OF=vC[17], N=N, L1=0.0, L2=0.0, I1=None, I2=None)
    s.setPoint(vC[11], vC[12], vC[43])
    s.setPoint(vC[13], vC[14], vC[44])
    oTMP = ((CYLINDER(s, R=vC[0] / 2.0, H=0.001, O=(vC[0] - 0.01) / 2.0)).rotateY(-90)).translate((vC[26] + vC[28], 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        oP3 = (CYLINDER(s, R=vC[0] / 2.0, H=vC[24], O=getInsideDiameter(D=vC[0], OF=vC[17], Ever=1) / 2.0)).rotateY(90.0)
        oL3 = (CYLINDER(s, R=vC[22] / 2.0, H=vC[20], O=vC[0] / 2.0)).rotateY(90.0)
        oL3.uniteWith(oP3)
        oP3.erase()
        oTMP.uniteWith(oL3)
        oL3.erase()
    if vC[16] == 0:
        oP4 = ((CYLINDER(s, R=vC[1] / 2.0, H=vC[25], O=getInsideDiameter(D=vC[1], OF=vC[17], Ever=1) / 2.0)).rotateY(-90.0)).translate((vC[2], 0, 0))
        oL4 = ((CYLINDER(s, R=vC[23] / 2.0, H=vC[21], O=vC[1] / 2.0)).rotateY(-90.0)).translate((vC[2], 0, 0))
        oL4.uniteWith(oP4)
        oP4.erase()
        oTMP.uniteWith(oL4)
        oL4.erase()
    if vC[17] > 0.0:
        oC5 = CPVII002000_Drill(s, D1=bC[0], D2=bC[1], L=bC[2], LS=bC[3], bR1=bC[34], bR2=bC[35], A1=bC[30], A2=bC[33], H1=bC[38], H2=bC[4], H3=bC[40], M1=bC[36], M2=bC[37], OF=bC[17]).translate((vC[24], 0, 0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
