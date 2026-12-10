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
from varmain.squareconduitssub.elbow.csqkkr_util import *


@activate(Group="Support", TooltipShort="CSQKKR", TooltipLong="CSQKKR", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(OF=LENGTH, TooltipShort="OF")
@param(RD=INT, TooltipShort="RD")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQKKR(s, W=200.0, H=100.0, L1=0.0, L2=0.0, L3=0.0, L4=0.0, OF=-1.0, RD=0, TO=0, ID='CSQKKR', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L1=L1, L2=L2, L3=L3, L4=L4, Elbow='R', TO=TO)
    bO, pP1, pD1, pP2, pD2 = CSQKKR_Sub(s, W=vCT['W'], H=vCT['H'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], RD=RD, xTrans=vCT['xTrans'], yTrans=vCT['yTrans'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQKKR_Sub(s, W=vCT['iW'], H=vCT['iH'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], RD=RD, xTrans=vCT['xTrans'], yTrans=vCT['yTrans'], OF=vCT['OF'], TO=TO)[0]
        bO.subtractFrom(sO)
        sO.erase()
    s.setPoint(pP1, pD1, 0.0)
    s.setPoint(pP2, pD2, 90.0)
