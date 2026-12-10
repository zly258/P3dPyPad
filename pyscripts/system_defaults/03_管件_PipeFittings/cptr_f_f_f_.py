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
from varmain.teesub.cptrsub.cptr import *
from varmain.teesub.cptrsub.cptr_util import *
from varmain.flangesub.cpfwo import *


@activate(Group="Support", TooltipShort="CPTR_F_F_F_", TooltipLong="CPTR_F_F_F_", LengthUnit="mm", Ports=1)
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
@param(L41=LENGTH, TooltipShort="L41")
@param(D41=LENGTH, TooltipShort="D41")
@param(B41=LENGTH, TooltipShort="B41")
@param(D51=LENGTH, TooltipShort="D51")
@param(W1=LENGTH, TooltipShort="W1")
@param(O41=INT, TooltipShort="O41")
@param(L42=LENGTH, TooltipShort="L42")
@param(D42=LENGTH, TooltipShort="D42")
@param(B42=LENGTH, TooltipShort="B42")
@param(D52=LENGTH, TooltipShort="D52")
@param(W2=LENGTH, TooltipShort="W2")
@param(O42=INT, TooltipShort="O42")
@param(L43=LENGTH, TooltipShort="L43")
@param(D43=LENGTH, TooltipShort="D43")
@param(B43=LENGTH, TooltipShort="B43")
@param(D53=LENGTH, TooltipShort="D53")
@param(W3=LENGTH, TooltipShort="W3")
@param(O43=INT, TooltipShort="O43")
@param(ID=STRING, TooltipShort="组件标识")
def CPTR_F_F_F_(s, D1=114.3, D2=0.0, D3=0.0, L1=350.0, L2=100.0, L3=250.0, H3=180.0, R3=0.0, A=0.0, OF=-1.0, L41=44.0, D41=220.0, B41=22.0, D51=170.0, W1=0.0, O41=1, L42=0.0, D42=0.0, B42=0.0, D52=0.0, W2=0.0, O42=1, L43=0.0, D43=0.0, B43=0.0, D53=0.0, W3=0.0, O43=1, ID='CPTR_F_F_F_', **kw):
    vC = CPTRCORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, A=A, OF=OF, L12=L41, B1=B41, D11=D41, D21=D51, L22=L42, W1=W1, O41=O41, B2=B42, D12=D42, D22=D52, L32=L43, W2=W2, O42=O42, B3=B43, D13=D43, D23=D53, W3=W3, O43=O43, Ever=1, FN=1, CPSTYPE=None)
    o0 = CPTR(s, D1=vC[0], D2=vC[1], D3=vC[2], L1=vC[3], L2=vC[4], L3=vC[5], H3=vC[55], R3=vC[56], A=vC[7], OF=vC[6])
    oTMP = ((CYLINDER(s, R=vC[1] / 2.0, H=0.01, O=(vC[1] - 0.1) / 2.0)).rotateY(270)).translate((vC[28], 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not vC[24]):
        o1 = CPFWO(s, L=vC[21], B=vC[36], D1=vC[45], D2=vC[0], D3=vC[39], W=vC[48]).rotateX(vC[51]).translate((-vC[3], 0.0, 0.0))
        oTMP.uniteWith(o1)
        o1.erase()
    if (not vC[25]):
        o2 = CPFWO(s, L=vC[22], B=vC[37], D1=vC[46], D2=vC[1], D3=vC[40], W=vC[49]).rotateX(vC[52]).rotateZ(180.0).translate((vC[4], 0.0, 0.0))
        oTMP.uniteWith(o2)
        o2.erase()
    if (not vC[26]):
        o3 = CPFWO(s, L=vC[23], B=vC[38], D1=vC[47], D2=vC[2], D3=vC[41], W=vC[50]).rotateX(vC[53]).rotateZ(-90.0).translate((-vC[55], vC[5], 0.0))
        oTMP.uniteWith(o3)
        o3.erase()
    s.setPoint(vC[15], vC[18], vC[51])
    s.setPoint(vC[16], vC[19], vC[52])
    s.setPoint(vC[17], vC[20], vC[53])
