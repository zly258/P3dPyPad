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
from varmain.flangesub.cpflr import *
from varmain.miscellaneoussub.cpmdsub.cpmd_util import *
from varmain.miscellaneoussub.cpmdsub.cpmdbsub.cpmdb import *


@activate(Group="Support", TooltipShort="CPMDB_N_N_", TooltipLong="CPMDB_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(SC=INT, TooltipShort="SC")
@param(L1=LENGTH, TooltipShort="L1")
@param(D12=LENGTH, TooltipShort="D12")
@param(L2=LENGTH, TooltipShort="L2")
@param(D22=LENGTH, TooltipShort="D22")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDB_N_N_(s, D=114.3, L=500.0, H1=300.0, H2=400.0, R2=150.0, OF=-1.0, SC=0, L1=0.0, D12=0.0, L2=0.0, D22=0.0, ID='CPMDB_N_N_', **kw):
    noLeft = 0
    noRight = 0
    if R2 <= 0.0:
        R2 = D * 1.5
    OF = getThickness(D=D, OF=OF, Ever=1)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if L1 == 0.0 or (L1 == -1):
        L1 = sF
    if L1 == -2:
        L1 = 0.0
        noLeft = 1
    if L2 == 0.0:
        if noLeft == 1:
            L2 = -2
        else:
            L2 = L1
    if L2 == -2:
        L2 = 0.0
        noRight = 1
    else:
        if L2 == -1:
            L2 = sF
    if D12 == 0:
        D12 = D + (sF * 2.0)
    if D22 == 0:
        D22 = D + (sF * 2.0)
    o0 = CPMDB(s, D=D, L=L, H1=H1, H2=H2, R2=R2, OF=OF, SC=SC)
    cP1 = o0.pointAt(1)
    cD1 = o0.directionAt(1)
    oTMP = (CYLINDER(s, R=D / 2.0, H=0.001, O=(D - 1.0) / 2.0)).rotateY(90)
    oTMP.uniteWith(o0)
    o0.erase()
    if noLeft == 0:
        DI1 = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=False)
        oL1 = CPFLR(s, L=L1, D1=D12, D2=DI1)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if noRight == 0:
        DI2 = getInsideDiameter(D=D, OF=OF, Ever=1, mustCalc=False)
        oL2 = CPFLR(s, L=L2, D1=D22, D2=DI2).rotateY(90).translate(cP1)
        oTMP.uniteWith(oL2)
        oL2.erase()
    if SC > 0:
        cpY = -R2
    else:
        cpY = R2
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, cpY, H2 - H1), (0.0, 0.0, 1.0), 0.0)
