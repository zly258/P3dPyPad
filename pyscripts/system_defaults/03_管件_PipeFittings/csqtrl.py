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
from varmain.squareconduitssub.tee.csqtrl_util import *


@activate(Group="Support", TooltipShort="CSQTRL", TooltipLong="CSQTRL", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(L5=LENGTH, TooltipShort="L5")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQTRL(s, W=200.0, H=100.0, L1=300.0, L2=0.0, L3=250.0, L4=0.0, L5=0.0, OF=-1.0, TO=0, ID='CSQTRL', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L1=L1, L2=L2, L3=L3, L4=L4, L5=L5, Elbow='T', TO=TO)
    bO = CSQTRL_Sub(s, W=vCT['W'], H=vCT['H'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], L5=vCT['L5'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQTRL_Sub(s, W=vCT['iW'], H=vCT['iH'], L1=vCT['L1'], L2=vCT['L2'], L3=vCT['L3'], L4=vCT['L4'], L5=vCT['L5'], OF=vCT['OF'], TO=TO)
        bO.subtractFrom(sO)
        sO.erase()
    bO.translate((0.0, vCT['yIns'], vCT['zIns']))
    s.setPoint((-vCT['L1'], 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((vCT['L2'], 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
    s.setPoint((0.0, (W / 2.0) - (H / 2.0), -vCT['L3']), (0.0, 1.0, 0.0), 90.0)
