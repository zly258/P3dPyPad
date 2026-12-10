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
from varmain.squareconduitssub.tee.csqtkz_util import *


@activate(Group="Support", TooltipShort="CSQTKZ", TooltipLong="CSQTKZ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(R=LENGTH, TooltipShort="R")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQTKZ(s, W=200.0, H=100.0, R=140.0, L1=100.0, L2=0.0, L3=0.0, OF=-1.0, TO=0, ID='CSQTKZ', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L1=L1, L2=L2, L3=L3, R=R, TO=TO)
    bO = CSQTKZ_Sub(s, W=vCT['W'], H=vCT['H'], R=vCT['R'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQTKZ_Sub(s, W=vCT['iW'], H=vCT['iH'], R=vCT['R'] + vCT['OF'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], OF=vCT['OF'], TO=TO)
        bO.subtractFrom(sO)
        sO.erase()
    xyMove = (W / 2.0) + R
    s.setPoint((-(xyMove + vCT['L1']), 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((xyMove + vCT['L2'], 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, xyMove + vCT['L3'], 0.0), (0.0, 1.0, 0.0))
