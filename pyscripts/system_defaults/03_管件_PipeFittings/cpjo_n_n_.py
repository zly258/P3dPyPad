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
from varmain.offsetsub.cpjo import *


@activate(Group="Support", TooltipShort="CPJO_N_N_", TooltipLong="CPJO_N_N_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(L1=LENGTH, TooltipShort="L1")
@param(H=LENGTH, TooltipShort="H")
@param(A=ANGLE, TooltipShort="A")
@param(R1=LENGTH, TooltipShort="R1")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(L11=LENGTH, TooltipShort="L11")
@param(D11=LENGTH, TooltipShort="D11")
@param(L12=LENGTH, TooltipShort="L12")
@param(D12=LENGTH, TooltipShort="D12")
@param(ID=STRING, TooltipShort="组件标识")
def CPJO_N_N_(s, D1=114.3, D2=0.0, L=500.0, L1=100.0, H=230.0, A=0.0, R1=0.0, R2=0.0, OF=-1.0, L11=-1.0, D11=-1.0, L12=0.0, D12=0.0, ID='CPJO_N_N_', **kw):
    if D2 <= 0.0:
        D2 = D1
    noLeft = False
    noRight = False
    sF1 = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
    sF2 = getThickness(D=D2, OF=OF, Ever=1, mustCalc=True)
    if L11 == 0.0 or (L11 == -1):
        L11 = sF1
    if L11 == -2:
        L11 = 0.0
        noLeft = True
    if L12 == 0.0 or (L12 == -1):
        L12 = sF2
    if L12 == -2:
        L12 = 0.0
        noRight = True
    if D11 == 0.0 or (D11 == -1):
        D11 = D1 + (sF1 * 2.0)
    if D12 == 0.0 or (D12 == -1):
        D12 = D2 + (sF2 * 2.0)
    OF = getThickness(D=D1, OF=OF, Ever=True)
    o0 = CPJO(s, D1=D1, D2=D2, L=L, L1=L1, H=H, A=A, R1=R1, R2=R2, OF=OF, POF=False)
    oTMP = (CYLINDER(s, R=(D1 - (D1 * 0.01)) / 2.0, H=D1 * 0.01, O=(D1 - ((D1 * 0.01) * 2.0)) / 2.0)).rotateY(90.0)
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        DI1 = getInsideDiameter(D=D1, OF=OF, Ever=True)
        oL1 = CPFLR(s, L=L11, D1=D11, D2=DI1)
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        DI2 = getInsideDiameter(D=D2, OF=OF, Ever=True)
        oL2 = CPFLR(s, L=L12, D1=D12, D2=DI2).rotateZ(180.0).translate((L, H, 0.0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1, 0, 0))
    s.setPoint((L, H, 0.0), (1, 0, 0))
