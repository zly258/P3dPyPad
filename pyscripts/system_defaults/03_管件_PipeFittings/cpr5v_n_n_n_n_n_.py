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
from varmain.multisub.cpr5vsub.cpr5v import *
from varmain.multisub.cpr5vsub.cpr5v_util import *


@activate(Group="Support", TooltipShort="CPR5V_N_N_N_N_N_", TooltipLong="CPR5V_N_N_N_N_N_", LengthUnit="mm", Ports=1)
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
@param(L11=LENGTH, TooltipShort="L11")
@param(D11=LENGTH, TooltipShort="D11")
@param(L12=LENGTH, TooltipShort="L12")
@param(D12=LENGTH, TooltipShort="D12")
@param(L13=LENGTH, TooltipShort="L13")
@param(D13=LENGTH, TooltipShort="D13")
@param(L14=LENGTH, TooltipShort="L14")
@param(D14=LENGTH, TooltipShort="D14")
@param(L15=LENGTH, TooltipShort="L15")
@param(D15=LENGTH, TooltipShort="D15")
@param(TOP=INT, TooltipShort="TOP")
@param(ID=STRING, TooltipShort="组件标识")
def CPR5V_N_N_N_N_N_(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, D5=0.0, L1=350.0, L2=100.0, L3=250.0, H3=180.0, R3=0.0, L4=0.0, H4=0.0, R4=0.0, L5=100.0, H5=180.0, A1=0.0, A2=0.0, OF=-1.0, L11=-1.0, D11=-1.0, L12=0.0, D12=0.0, L13=0.0, D13=0.0, L14=0.0, D14=0.0, L15=0.0, D15=0.0, TOP=1, ID='CPR5V_N_N_N_N_N_', **kw):
    vC = CPR5VCORRV(D1=D1, D2=D2, D3=D3, D4=D4, D5=D5, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, L4=L4, H4=H4, R4=R4, L5=L5, H5=H5, A1=A1, A2=A2, OF=OF, D11=D11, D12=D12, D13=D13, D14=D14, L11=L11, L12=L12, L13=L13, L14=L14, D15=D15, L15=L15, TOP=TOP, Ever=1, FN=2, CPSTYPE=None)
    o0 = CPR5V(s, D1=vC[0], D2=vC[1], D3=vC[2], D4=vC[3], D5=vC[89], L1=vC[34], L2=vC[35], L3=vC[36], H3=vC[73], R3=vC[75], L4=vC[37], H4=vC[74], R4=vC[76], L5=vC[90], H5=vC[91], TOP=TOP, A1=vC[9], A2=vC[70], OF=vC[8])
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[35], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not vC[30]):
        o1 = ((CYLINDER(s, R=vC[42] / 2.0, H=vC[26], O=vC[10])).rotateY(270)).translate((-vC[34], 0.0, 0.0))
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[31]):
        o2 = ((CYLINDER(s, R=vC[43] / 2.0, H=vC[27], O=vC[11])).rotateY(90)).translate((vC[35], 0.0, 0.0))
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[32]):
        o3 = ((CYLINDER(s, R=vC[44] / 2.0, H=vC[28], O=vC[12])).rotateX(90)).translate((-vC[73], vC[6], 0.0))
        oTMP.uniteWith(o3)
        o3.erase()
    if (not vC[33]):
        o4 = ((CYLINDER(s, R=vC[45] / 2.0, H=vC[29], O=vC[13])).rotateX(-90)).translate((-vC[74], -vC[7], 0.0))
        oTMP.uniteWith(o4)
        o4.erase()
    if (not vC[106]):
        o5 = ((CYLINDER(s, R=vC[99] / 2.0, H=vC[96], O=vC[95])).rotateY(180.0 + vC[87])).translate((vC[92], 0.0, vC[86]))
        oTMP.uniteWith(o5)
        o5.erase()
    s.setPoint(vC[18], vC[22], vC[66])
    s.setPoint(vC[19], vC[23], vC[67])
    s.setPoint(vC[20], vC[24], vC[68])
    s.setPoint(vC[21], vC[25], vC[69])
    s.setPoint(vC[93], vC[94], vC[105])
