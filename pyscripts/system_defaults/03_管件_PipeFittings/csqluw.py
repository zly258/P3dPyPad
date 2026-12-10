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
from varmain.squareconduitssub.elbow.csqkks_util import *


@activate(Group="Support", TooltipShort="CSQLUW", TooltipLong="CSQLUW", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQLUW(s, W=200.0, H=100.0, L=140.0, L1=100.0, L2=0.0, OF=-1.0, TO=0, ID='CSQLUW', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L=L, L1=L1, L2=L2, A=90.0, S=3, Elbow='S', TO=TO)
    bO, pt1, pd1, pt2, pd2 = CSQKKS_Sub(s, W=vCT['H'], H=vCT['W'], L=vCT['L'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], S=vCT['S'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQKKS_Sub(s, W=vCT['iH'], H=vCT['iW'], L=vCT['L'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], S=vCT['S'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'], OF=vCT['OF'], TO=TO, SO=2)[0]
        bO.subtractFrom(sO)
        sO.erase()
    bO.rotateX(90.0).rotateZ(180)
    pt1a = mPoint(-pt1.x(), pt1.y(), pt1.z())
    di1a = mVector(-pd1.x(), pd1.y(), pd1.z())
    pt2a = mPoint(-pt2.x(), pt2.z(), pt2.y())
    di2a = mVector(-pd2.x(), pd2.z(), pd2.y())
    s.setPoint(pt1a, di1a, 0.0)
    s.setPoint(pt2a, di2a, 0.0)
