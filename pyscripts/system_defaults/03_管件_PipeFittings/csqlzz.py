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
from varmain.squareconduitssub.elbow.csqkkz_util import *


@activate(Group="Support", TooltipShort="CSQLZZ", TooltipLong="CSQLZZ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(R=LENGTH, TooltipShort="R")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQLZZ(s, W=200.0, H=100.0, R=140.0, L1=100.0, L2=0.0, A=90.0, OF=-1.0, TO=0, ID='CSQLZZ', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, L1=L1, L2=L2, R=R, A=A, Elbow='E', TO=TO)
    bO = CSQKKZ_Sub(s, W=vCT['H'], H=vCT['W'], R=vCT['R'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'])
    if vCT['Drill'] or (TO > 0):
        sO = CSQKKZ_Sub(s, W=vCT['iH'], H=vCT['iW'], R=vCT['R'] + vCT['OF'], A=vCT['A'], L1=vCT['L1'], L2=vCT['L2'], xTrans=vCT['xTrans'], yTrans=vCT['yTrans'], OF=vCT['OF'], TO=TO, SO=3)
        bO.subtractFrom(sO)
        sO.erase()
    bO.rotateX(-90.0).rotateZ(180.0)
    pt1a = mPoint(-vCT['connPt1'].x(), vCT['connPt1'].y(), vCT['connPt1'].z())
    di1a = mVector(-vCT['connDir1'].x(), vCT['connDir1'].y(), vCT['connDir1'].z())
    pt2a = mPoint(-vCT['connPt2'].x(), vCT['connPt2'].z(), -vCT['connPt2'].y())
    di2a = mVector(-vCT['connDir2'].x(), vCT['connDir2'].z(), -vCT['connDir2'].y())
    s.setPoint(pt1a, di1a, 0.0)
    s.setPoint(pt2a, di2a, 0.0)
