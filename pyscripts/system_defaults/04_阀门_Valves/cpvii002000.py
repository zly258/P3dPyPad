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
from varmain.valvsub.cpvii002sub.cpvii002_util import *


@activate(Group="Support", TooltipShort="CPVII002000", TooltipLong="CPVII002000", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(N=LENGTH, TooltipShort="N")
@param(XROT=ANGLE, TooltipShort="XROT")
@param(ID=STRING, TooltipShort="组件标识")
def CPVII002000(s, D1=114.3, D2=0.0, L=350.0, DS=0.0, H=250.0, H1=220.0, H2=0.0, W1=0.0, W2=0.0, OF=-1.0, B1=22.0, B2=0.0, N=1, XROT=0.0, ID='CPVII002000', **kw):
    vC = CPVII002CORRV(D1=D1, D2=D2, L=L, DS=DS, H=H, H1=H1, H2=H2, B1=B1, B2=B2, W1=W1, W2=W2, OF=OF, N=N, L1=0.0, L2=0.0, I1=None, I2=None)
    bC = vC
    R3 = vC[0] / 2.0
    R4 = R3 - vC[17]
    R5 = vC[1] / 2.0
    R6 = R5 - vC[17]
    L = vC[2]
    if vC[28] > 0.0:
        L = L - vC[28]
        oF1 = (CPFLO(s, L=vC[28], D1=vC[45], D2=(R3 - vC[17]) * 2.0, W=vC[46])).rotateX(vC[43])
    else:
        oF1 = None
    if vC[29] > 0.0:
        L = L - vC[29]
        oF2 = ((CPFLO(s, L=vC[29], D1=vC[47], D2=(R5 - vC[17]) * 2.0, W=vC[48])).rotateX(vC[44])).translate((L + vC[28], 0, 0))
    else:
        oF2 = None
    oL = L
    oC2 = (((CYLINDER(s, R=vC[4] / 2.0, H=vC[31], O=0.0)).translate((0, 0, vC[3]))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC1 = ARC3D(s, D=R3, R=vC[34], A=vC[30]).rotateX(90.0).rotateZ(180.0).translate((vC[36], 0, 0))
    oC7 = ((((CYLINDER(s, R=R5, H=vC[4] / 2.0, O=0.0)).rotateY(90.0)).translate((0, 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC4 = ((ARC3D(s, D=R5, R=vC[35], A=vC[33]).rotateX(90.0).rotateZ(180.0).translate((vC[37] + (vC[4] / 2.0), 0, (vC[36] + vC[38]) + R5))).rotateY(90.0 - vC[30])).translate((vC[3], 0, 0))
    oC9 = None
    xL = L - vC[39]
    if vC[39] < L:
        oC9 = CYLINDER(s, R=R5, H=xL, O=R6).rotateY(90.0).translate((vC[39], 0, 0))
    oC1.uniteWith(oC4)
    oC4.erase()
    oC1.uniteWith(oC7)
    oC7.erase()
    oC1.uniteWith(oC2)
    oC2.erase()
    if oC9:
        oC1.uniteWith(oC9)
        oC9.erase()
    xM = 0.0
    if xL > 0.0:
        xM = vC[28]
    else:
        if abs(xL) < vC[28]:
            xM = abs(vC[40] + vC[28])
    if xM > 0.0:
        oC1.translate((xM, 0.0, 0.0))
    if oF2:
        oC1.uniteWith(oF2)
        oF2.erase()
    if oF1:
        oC1.uniteWith(oF1)
        oF1.erase()
    if vC[17] > 0.0:
        oC5 = CPVII002000_Drill_TMP(s, D1=bC[0], D2=bC[1], L=bC[2], LS=bC[3], bR1=bC[34], bR2=bC[35], A1=bC[30], A2=bC[33], H1=bC[38], H2=bC[4], H3=bC[40], M1=bC[36], M2=bC[37], OF=bC[17]).translate((xM, 0.0, 0.0))
        oC1.subtractFrom(oC5)
        oC5.erase()
    oC1.rotateX(XROT)
    s.setPoint(vC[11], vC[12], vC[43])
    s.setPoint(vC[13], vC[14], vC[44])
