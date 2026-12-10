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
from varmain.arcsub.cpb_util import *
from varmain.flangesub.cpfwo import *
from varmain.arcsub.cpbesub.cpbe import *


@activate(Group="Support", TooltipShort="CPBE_F_F_", TooltipLong="CPBE_F_F_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L11=LENGTH, TooltipShort="L11")
@param(L2=LENGTH, TooltipShort="L2")
@param(L12=LENGTH, TooltipShort="L12")
@param(OF=LENGTH, TooltipShort="OF")
@param(L31=LENGTH, TooltipShort="L31")
@param(B31=LENGTH, TooltipShort="B31")
@param(D31=LENGTH, TooltipShort="D31")
@param(D41=LENGTH, TooltipShort="D41")
@param(W1=LENGTH, TooltipShort="W1")
@param(O31=INT, TooltipShort="O31")
@param(L32=LENGTH, TooltipShort="L32")
@param(B32=LENGTH, TooltipShort="B32")
@param(D32=LENGTH, TooltipShort="D32")
@param(D42=LENGTH, TooltipShort="D42")
@param(W2=LENGTH, TooltipShort="W2")
@param(O32=INT, TooltipShort="O32")
@param(ID=STRING, TooltipShort="组件标识")
def CPBE_F_F_(s, D=114.3, D2=0.0, L1=180.0, L11=0.0, L2=0.0, L12=0.0, OF=-1.0, L31=44.0, B31=20.0, D31=220.0, D41=165.0, W1=0.0, O31=0, L32=44.0, B32=20.0, D32=200.0, D42=165.0, W2=0.0, O32=0, ID='CPBE_F_F_', **kw):
    vC = CPBE_calc(s, D=D, D2=D2, L1=L1, L11=L11, L2=L2, L12=L12, OF=OF, L31=L31, B31=B31, D31=D31, D41=D41, W1=W1, O31=O31, L32=L32, B32=B32, D32=D32, D42=D42, W2=W2, O32=O32)
    o0 = CPBE(s, D=vC[0], D2=vC[1], L1=vC[2] + vC[24], L11=vC[3] + vC[24], L2=vC[4] + vC[33], L12=vC[5] + vC[33], OF=0.0)
    arc3d2TMP = CYLINDER(s, R=(vC[0] * 0.01) / 2.0, H=vC[0] * 0.01)
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if (not vC[16]):
        oF1 = CPFWO(s, L=vC[17], B=vC[18], D1=vC[19], D2=vC[0], D3=vC[20], W=vC[21]).rotateX(90.0).rotateZ(180.0).translate((vC[2] + vC[24], 0.0, 0.0))
        o0.uniteWith(oF1)
        oF1.erase()
    if (not vC[25]):
        oF2 = (CPFWO(s, L=vC[26], B=vC[27], D1=vC[28], D2=vC[1], D3=vC[29], W=vC[30]).rotateX(90.0).rotateZ(180.0).translate((vC[4] + vC[33], 0.0, 0.0))).rotateZ(vC[6])
        o0.uniteWith(oF2)
        oF2.erase()
    if vC[12] > 0.0:
        o3 = CPBE_sub(s, D=vC[14], D2=vC[15], L1=vC[2] + vC[24], L11=vC[3] + vC[24], L2=vC[4] + vC[33], L12=vC[5] + vC[33])
        o0.subtractFrom(o3)
        o3.erase()
    s.setPoint(vC[34], vC[35], vC[23])
    s.setPoint(vC[36], vC[37], vC[32])
