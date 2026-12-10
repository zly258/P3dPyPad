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
from varmain.arcsub.cpbesub.cpbe import *


@activate(Group="Support", TooltipShort="CPBE_N_N_", TooltipLong="CPBE_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L11=LENGTH, TooltipShort="L11")
@param(L2=LENGTH, TooltipShort="L2")
@param(L12=LENGTH, TooltipShort="L12")
@param(OF=LENGTH, TooltipShort="OF")
@param(L31=LENGTH, TooltipShort="L31")
@param(D31=LENGTH, TooltipShort="D31")
@param(O31=INT, TooltipShort="O31")
@param(L32=LENGTH, TooltipShort="L32")
@param(D32=LENGTH, TooltipShort="D32")
@param(O32=INT, TooltipShort="O32")
@param(ID=STRING, TooltipShort="组件标识")
def CPBE_N_N_(s, D=114.3, D2=0.0, L1=180.0, L11=0.0, L2=0.0, L12=0.0, OF=-1.0, L31=0.0, D31=0.0, O31=1, L32=0.0, D32=0.0, O32=1, ID='CPBE_N_N_', **kw):
    vC = CPBE_calc(s, D=D, D2=D2, L1=L1, L11=L11, L2=L2, L12=L12, OF=OF, L31=L31, D31=D31, O31=O31, L32=L32, D32=D32, O32=O32)
    o0 = CPBE(s, D=vC[0], D2=vC[1], L1=vC[2] + vC[24], L11=vC[3] + vC[24], L2=vC[4] + vC[33], L12=vC[5] + vC[33], OF=0.0)
    arc3d2TMP = CYLINDER(s, R=(vC[0] * 0.01) / 2.0, H=vC[0] * 0.01)
    arc3d2TMP.uniteWith(o0)
    o0.erase()
    o0 = arc3d2TMP
    if (not vC[16]):
        oF1 = ((CYLINDER(s, R=vC[19] / 2.0, H=vC[17], O=0.0)).rotateY(-90)).translate((vC[2] + vC[24], 0.0, 0.0))
        o0.uniteWith(oF1)
        oF1.erase()
    if (not vC[25]):
        oF2 = (((CYLINDER(s, R=vC[28] / 2.0, H=vC[26], O=0.0)).rotateY(-90)).translate((vC[4] + vC[33], 0.0, 0.0))).rotateZ(vC[6])
        o0.uniteWith(oF2)
        oF2.erase()
    if vC[12] > 0.0:
        o3 = CPBE_sub(s, D=vC[14], D2=vC[15], L1=vC[2] + vC[24], L11=vC[3] + vC[24], L2=vC[4] + vC[33], L12=vC[5] + vC[33])
        o0.subtractFrom(o3)
        o3.erase()
    s.setPoint(vC[34], vC[35], vC[23])
    s.setPoint(vC[36], vC[37], vC[32])
