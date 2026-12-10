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
from varmain.squareconduitssub.transition.csqop_util import *


@activate(Group="Support", TooltipShort="CSQOPZR", TooltipLong="CSQOPZR", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(E=LENGTH, TooltipShort="E")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQOPZR(s, W=200.0, H=100.0, L=500.0, L1=100.0, L2=0.0, E=-1.0, OF=-1, TO=0, ID='CSQOPZR', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, TO=TO)
    if L2 <= 0.0:
        L2 = L1
    if E <= 0.0:
        E = vCT['W']
    o0 = CSQOP_sub(s, W=vCT['H'], H=vCT['W'], L=L, L1=L1, L2=L2, E=E, Disp=1)
    if vCT['Drill'] or (TO > 0):
        o1 = CSQOP_sub(s, W=vCT['iH'], H=vCT['iW'], L=L, L1=L1, L2=L2, E=E, OF=vCT['OF'], TO=TO, Disp=1, SO=0)
        o0.subtractFrom(o1)
        o1.erase()
    o0.rotateX(-90.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, E, 0.0), (1.0, 0.0, 0.0), 0.0)
