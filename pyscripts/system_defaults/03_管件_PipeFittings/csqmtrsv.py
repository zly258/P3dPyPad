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
from varmain.squareconduitssub.sq_util import *
from varmain.squareconduitssub.transition.csqmtrs_util import *


@activate(Group="Support", TooltipShort="CSQMTRSV", TooltipLong="CSQMTRSV", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(E=LENGTH, TooltipShort="E")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CSQMTRSV(s, W=200.0, H=100.0, D=400.0, L=500.0, E=-1.0, OF=-1, ID='CSQMTRSV', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8)
    R = D / 2.0
    if E < 0.0:
        E = R - (H / 2.0)
    o0 = CSQMTRS_sub(s, W=vCT['H'], H=vCT['W'], R=R, L=L, E=E).rotateZ(90.0)
    if vCT['Drill']:
        o1 = (CSQMTRS_sub(s, W=vCT['iH'], H=vCT['iW'], R=R - vCT['OF'], L=L, E=E)).rotateZ(90.0)
        o0.subtractFrom(o1)
        o1.erase()
    o0.rotateY(90.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, E), (1.0, 0.0, 0.0), 0.0)
