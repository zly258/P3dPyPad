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
from varmain.squareconduitssub.reducer.csqrkz_util import *


@activate(Group="Support", TooltipShort="CSQRKZ", TooltipLong="CSQRKZ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(W2=LENGTH, TooltipShort="W2")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQRKZ(s, W=200.0, H=100.0, W2=100.0, L1=100.0, L2=0.0, L=400.0, OF=-1.0, TO=0, ID='CSQRKZ', **kw):
    vCT = CSQUtil(W=W, H=H, W2=W2, OF=OF, CP=8, L1=L1, L2=L2, TO=TO)
    bO = CSQRKZ_Sub(s, W=vCT['W'], H=vCT['H'], W2=vCT['W2'], L1=vCT['L1'], L2=vCT['L2'], L=L, RD=-1)
    if vCT['Drill'] or (TO > 0):
        sO = CSQRKZ_Sub(s, W=vCT['iW'], H=vCT['iH'], W2=vCT['iW2'], L1=vCT['L1'], L2=vCT['L2'], L=L, OF=vCT['OF'], TO=TO, RD=-1)
        bO.subtractFrom(sO)
        sO.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
