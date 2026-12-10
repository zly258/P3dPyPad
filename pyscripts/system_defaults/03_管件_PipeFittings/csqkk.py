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
from varmain.squareconduitssub.elbow.csqkk_util import *


@activate(Group="Support", TooltipShort="CSQKK", TooltipLong="CSQKK", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L1=LENGTH, TooltipShort="L1")
@param(L3=LENGTH, TooltipShort="L3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQKK(s, W=200.0, H=100.0, L1=250.0, L3=40.0, A=90.0, OF=-1.0, TO=0, ID='CSQKK', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L1=L1, L2=L1, L3=L3, L4=L3, A=A, Elbow='K', TO=TO)
    bO, pt1, pd1, pt2, pd2 = CSQKK_Sub(s, W=vCT['W'], H=vCT['H'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQKK_Sub(s, W=vCT['iW'], H=vCT['iH'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'], OF=vCT['OF'], TO=TO)[0]
        bO.subtractFrom(sO)
        sO.erase()
    s.setPoint(pt1, pd1, 0.0)
    s.setPoint(pt2, pd2, 0.0)
