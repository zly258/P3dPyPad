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
from varmain.crosssub.cpxrsub.cpxr import *
from varmain.crosssub.cpxrsub.cpxr_util import *
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPXR_F_F_F_F_", TooltipLong="CPXR_F_F_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(H3=LENGTH, TooltipShort="H3")
@param(R3=LENGTH, TooltipShort="R3")
@param(L4=LENGTH, TooltipShort="L4")
@param(H4=LENGTH, TooltipShort="H4")
@param(R4=LENGTH, TooltipShort="R4")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L11=LENGTH, TooltipShort="L11")
@param(D11=LENGTH, TooltipShort="D11")
@param(B1=LENGTH, TooltipShort="B1")
@param(D21=LENGTH, TooltipShort="D21")
@param(W1=LENGTH, TooltipShort="W1")
@param(L12=LENGTH, TooltipShort="L12")
@param(D12=LENGTH, TooltipShort="D12")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(W2=LENGTH, TooltipShort="W2")
@param(L13=LENGTH, TooltipShort="L13")
@param(D13=LENGTH, TooltipShort="D13")
@param(B3=LENGTH, TooltipShort="B3")
@param(D23=LENGTH, TooltipShort="D23")
@param(W3=LENGTH, TooltipShort="W3")
@param(L14=LENGTH, TooltipShort="L14")
@param(D14=LENGTH, TooltipShort="D14")
@param(B4=LENGTH, TooltipShort="B4")
@param(D24=LENGTH, TooltipShort="D24")
@param(W4=LENGTH, TooltipShort="W4")
@param(ID=STRING, TooltipShort="组件标识")
def CPXR_F_F_F_F_(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, L1=350.0, L2=100.0, L3=250.0, H3=180.0, R3=0.0, L4=0.0, H4=0.0, R4=0.0, A1=0.0, A2=0.0, OF=-1.0, L11=44.0, D11=220.0, B1=22.0, D21=170.0, W1=0.0, L12=0.0, D12=0.0, B2=0.0, D22=0.0, W2=0.0, L13=0.0, D13=0.0, B3=0.0, D23=0.0, W3=0.0, L14=0.0, D14=0.0, B4=0.0, D24=0.0, W4=0.0, ID='CPXR_F_F_F_F_', **kw):
    vC = CPXRCORRV(D1=D1, D2=D2, D3=D3, D4=D4, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, L4=L4, H4=H4, R4=R4, A1=A1, A2=A2, OF=OF, L11=L11, B1=B1, D11=D11, D21=D21, L12=L12, W1=W1, B2=B2, D12=D12, D22=D22, L13=L13, W2=W2, B3=B3, D13=D13, D23=D23, L14=L14, W3=W3, B4=B4, D14=D14, D24=D24, W4=W4, Ever=1, FN=1, CPSTYPE=None)
    o0 = CPXR(s, **{'D1': vC[0], 'D2': vC[1], 'D3': vC[2], 'D4': vC[3], 'L1': vC[4], 'L2': vC[5], 'L3': vC[6], 'H3': vC[73], 'R3': vC[75], 'L4': vC[7], 'H4': vC[74], 'R4': vC[76], 'A1': vC[9], 'A2': vC[70], 'OF': vC[8]})
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[35], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not vC[30]):
        o1 = CPFWO(s, L=vC[26], B=vC[46], D1=vC[58], D2=vC[0], D3=vC[50], W=vC[62]).rotateX(vC[66]).translate((-vC[4], 0.0, 0.0))
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[31]):
        o2 = CPFWO(s, L=vC[27], B=vC[47], D1=vC[59], D2=vC[1], D3=vC[51], W=vC[63]).rotateX(vC[67]).rotateZ(180.0).translate((vC[5], 0.0, 0.0))
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[32]):
        o3 = CPFWO(s, L=vC[28], B=vC[48], D1=vC[60], D2=vC[2], D3=vC[52], W=vC[64]).rotateX(vC[68]).rotateZ(-90.0).translate((-vC[73], vC[6], 0.0))
        oTMP.uniteWith(o3)
        o3.erase()
    if (not vC[33]):
        o4 = CPFWO(s, L=vC[29], B=vC[49], D1=vC[61], D2=vC[3], D3=vC[53], W=vC[65]).rotateX(vC[69]).rotateZ(90.0).translate((-vC[74], -vC[7], 0.0))
        oTMP.uniteWith(o4)
        o4.erase()
    s.setPoint(vC[18], vC[22], vC[66])
    s.setPoint(vC[19], vC[23], vC[67])
    s.setPoint(vC[20], vC[24], vC[68])
    s.setPoint(vC[21], vC[25], vC[69])
