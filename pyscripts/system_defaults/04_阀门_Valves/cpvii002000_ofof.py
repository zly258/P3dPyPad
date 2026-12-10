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


@activate(Group="Support", TooltipShort="CPVII002000_OFOF", TooltipLong="CPVII002000_OFOF", LengthUnit="mm", Ports=1)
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
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(N=LENGTH, TooltipShort="N")
@param(XROT=ANGLE, TooltipShort="XROT")
@param(ID=STRING, TooltipShort="组件标识")
def CPVII002000_OFOF(s, D1=114.3, D2=0.0, L=350.0, DS=0.0, H=250.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, L1=30.0, L2=0.0, I1=20.0, I2=0.0, B1=0.0, B2=0.0, N=1, XROT=0.0, ID='CPVII002000_OFOF', **kw):
    vC = CPVII002CORRV(D1=D1, D2=D2, L=L, DS=DS, H=H, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, N=N, L1=L1, L2=L2, I1=I1, I2=I2)
    oV = (CPVII002000(s, **{'D1': vC[0], 'D2': vC[1], 'L': vC[9] + vC[10], 'DS': vC[4], 'LS': vC[3], 'H': H, 'H1': vC[5], 'H2': vC[6], 'B1': vC[28], 'B2': vC[29], 'W1': vC[41], 'W2': vC[42], 'N': N, 'OF': vC[17], 'XROT': XROT})).translate((vC[26], 0, 0))
    bC = CPVII002CORRV(D1=vC[0], D2=vC[1], L=vC[9] + vC[10], DS=vC[4], H=H, H1=vC[5], H2=vC[6], B1=vC[28], B2=vC[29], W1=vC[41], W2=vC[42], OF=vC[17], N=N, L1=0.0, L2=0.0, I1=None, I2=None)
    s.setPoint(vC[11], vC[12], vC[43])
    s.setPoint(vC[13], vC[14], vC[44])
    oTMP = ((CYLINDER(s, R=vC[0] / 2.0, H=0.001, O=(vC[0] - 0.01) / 2.0)).rotateY(-90)).translate(((vC[7] - vC[18]) + vC[28], 0, 0))
    oTMP.uniteWith(oV)
    oV.erase()
    if vC[15] == 0:
        oL1 = CON_OF(s, D1=vC[0], D2=0.0, L=vC[7], OF=vC[17]).rotateY(180).translate((vC[7] - vC[18], 0, 0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if vC[16] == 0:
        oL2 = CON_OF(s, D1=vC[1], D2=0.0, L=vC[8], OF=vC[17]).translate(((vC[2] - vC[8]) + vC[19], 0, 0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    if vC[17] > 0.0:
        oC5 = CPVII002000_Drill(s, D1=bC[0], D2=bC[1], L=bC[2], LS=bC[3], bR1=bC[34], bR2=bC[35], A1=bC[30], A2=bC[33], H1=bC[38], H2=bC[4], H3=bC[40], M1=bC[36], M2=bC[37], OF=bC[17]).translate((vC[26], 0, 0))
        oTMP.subtractFrom(oC5)
        oC5.erase()
        return
