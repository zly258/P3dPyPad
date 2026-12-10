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
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *
from varmain.miscellaneoussub.cpmdsub.cpmdbsub.cpmdb import *


@activate(Group="Support", TooltipShort="CPMDB_POFOF", TooltipLong="CPMDB_POFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(SC=INT, TooltipShort="SC")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDB_POFOF(s, D=114.3, L=500.0, H1=300.0, H2=400.0, R2=150.0, OF=-1.0, SC=0, I1=25.0, I2=25.0, ID='CPMDB_POFOF', **kw):
    noLeft = 0
    noRight = 0
    if R2 <= 0.0:
        R2 = D * 1.5
    if I1 == -2:
        I1 = 0.0
        noLeft = 1
    if I2 == 0.0:
        if noLeft == 1:
            I2 = -2
        else:
            I2 = I1
    if I2 == -2:
        I2 = 0.0
        noRight = 1
    xD = D + (getThickness(D=D, OF=OF, Ever=None) * 2.0)
    o0 = (CPMDB(s, D=xD, L=L + I1, H1=H1, H2=H2 + I2, R2=R2, OF=OF, SC=SC)).translate((-I1, 0, 0))
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = ((CYLINDER(s, R=xD / 2.0, H=0.001, O=(xD - 1.0) / 2.0)).rotateY(90)).translate((-I1, 0, 0))
    oTMP.uniteWith(o0)
    o0.erase()
    if SC > 0:
        cpY = -R2
    else:
        cpY = R2
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, cpY, H2 - H1), (0.0, 0.0, 1.0), 0.0)
