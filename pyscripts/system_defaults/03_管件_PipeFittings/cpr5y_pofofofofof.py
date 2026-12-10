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
from varmain.multisub.cpr5ysub.cpr5y import *
from varmain.multisub.cpr5ysub.cpr5y_util import *


@activate(Group="Support", TooltipShort="CPR5Y_POFOFOFOFOF", TooltipLong="CPR5Y_POFOFOFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(D5=LENGTH, TooltipShort="D5")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(H3=LENGTH, TooltipShort="H3")
@param(R3=LENGTH, TooltipShort="R3")
@param(L4=LENGTH, TooltipShort="L4")
@param(H4=LENGTH, TooltipShort="H4")
@param(R4=LENGTH, TooltipShort="R4")
@param(L5=LENGTH, TooltipShort="L5")
@param(H5=LENGTH, TooltipShort="H5")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(OF=LENGTH, TooltipShort="OF")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(I4=LENGTH, TooltipShort="I4")
@param(I5=LENGTH, TooltipShort="I5")
@param(TOP=INT, TooltipShort="TOP")
@param(ID=STRING, TooltipShort="组件标识")
def CPR5Y_POFOFOFOFOF(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, D5=0.0, L1=350.0, L2=100.0, L3=300.0, H3=230.0, R3=0.0, L4=0.0, H4=0.0, R4=0.0, L5=100.0, H5=180.0, A1=0.0, A2=0.0, OF=-1.0, I1=20.0, I2=0.0, I3=0.0, I4=0.0, I5=0.0, TOP=1, ID='CPR5Y_POFOFOFOFOF', **kw):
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
    if I4 == 0.0:
        I4 = I3
    else:
        if I4 == -2.0:
            I4 = 0.0
    if I5 == 0.0:
        I5 = I1
    else:
        if I5 == -2.0:
            I5 = 0.0
    vC = CPR5YCORRV(D1=D1, D2=D2, D3=D3, D4=D4, D5=D5, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, L4=L4, H4=H4, R4=R4, L5=L5, H5=H5, A1=A1, A2=A2, OF=OF, L11=None, I1=I1, L12=None, I2=I2, L13=None, I3=I3, L14=None, I4=I4, L15=None, I5=I5, TOP=TOP, Ever=1, FN=None, CPSTYPE=None, POF=True)
    o0 = CPR5Y(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], D5=vC[89], L1=vC[34] + I1, L2=vC[35] + I2, L3=vC[36] + I3, H3=vC[73], R3=vC[75], L4=vC[37] + I4, H4=vC[74], R4=vC[76], L5=vC[108] + I5, H5=vC[91], TOP=TOP, A1=vC[9], A2=vC[70], OF=vC[8])
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[35], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint(vC[18], vC[22], vC[66])
    s.setPoint(vC[19], vC[23], vC[67])
    s.setPoint(vC[20], vC[24], vC[68])
    s.setPoint(vC[21], vC[25], vC[69])
    s.setPoint(vC[93], vC[94], vC[105])
