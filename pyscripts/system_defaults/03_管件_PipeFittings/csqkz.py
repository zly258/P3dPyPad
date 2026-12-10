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


@activate(Group="Support", TooltipShort="CSQKZ", TooltipLong="CSQKZ", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(W=LENGTH, TooltipShort="W")
@param(H=LENGTH, TooltipShort="H")
@param(L=LENGTH, TooltipShort="L")
@param(OF=LENGTH, TooltipShort="OF")
@param(TO=INT, TooltipShort="TO")
@param(ID=STRING, TooltipShort="组件标识")
def CSQKZ(s, W=200.0, H=100.0, L=0.0, OF=-1.0, TO=0, ID='CSQKZ', **kw):
    vCT = CSQUtil(W=W, H=H, OF=OF, CP=8, TO=TO)
    if L <= 0.0:
        L = defaultPipeLength
    bO = BOX(s, L=L, W=vCT['W'], H=vCT['H'])
    if vCT['Drill'] or (TO > 0):
        mZ = 0.0
        if TO > 0:
            mZ = getThickness(H, OF=OF, Ever=1, mustCalc=True)
            OF = getThickness(H, OF=OF, Ever=1, mustCalc=True)
        sO = (BOX(s, L=L, W=vCT['iW'], H=vCT['iH'] + mZ)).translate((mZ / 2.0, 0.0, 0.0))
        bO.subtractFrom(sO)
        sO.erase()
    bO.rotateX(-90.0).rotateY(-90.0).translate((L / 2.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0)
