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
from varmain.flangesub.cpfwo import *
from varmain.offsetsub.cpjo import *


@activate(Group="Support", TooltipShort="CPJO_F_F_", TooltipLong="CPJO_F_F_", LengthUnit="mm", Ports=1)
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
@param(B1=LENGTH, TooltipShort="B1")
@param(D12=LENGTH, TooltipShort="D12")
@param(D13=LENGTH, TooltipShort="D13")
@param(W1=LENGTH, TooltipShort="W1")
@param(L12=LENGTH, TooltipShort="L12")
@param(B2=LENGTH, TooltipShort="B2")
@param(D22=LENGTH, TooltipShort="D22")
@param(D23=LENGTH, TooltipShort="D23")
@param(W2=LENGTH, TooltipShort="W2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJO_F_F_(s, D1=114.3, D2=0.0, L=500.0, L1=100.0, H=230.0, A=0.0, R1=0.0, R2=0.0, OF=-1.0, L11=44.0, B1=22.0, D12=220.0, D13=170.0, W1=0.0, L12=0.0, B2=0.0, D22=0.0, D23=0.0, W2=0.0, ID='CPJO_F_F_', **kw):
    if D2 <= 0.0:
        D2 = D1
    OF = getThickness(D=D1, OF=OF, Ever=True)
    noLeft = False
    noRight = False
    if L11 == -2 or (B1 == -2):
        L11 = 0.0
        noLeft = True
    if L12 == 0.0:
        if noLeft:
            L12 = -2
        else:
            L12 = L11
    if L12 == -2 or (B2 == -2):
        L12 = 0.0
        noRight = True
    if areEqual(W1, 0.0):
        W1 = D12
    DI1 = getInsideDiameter(D=D1, OF=OF, Ever=True)
    if D12 < W1:
        WA1 = 90.0
    else:
        WA1 = 0.0
    if D22 <= 0:
        D22 = D12
    if D23 <= 0:
        D23 = D13
    if B2 <= 0:
        B2 = B1
    if areEqual(W2, 0.0):
        W2 = D22
    if D22 < W2:
        WA2 = 90.0
    else:
        WA2 = 0.0
    DI2 = getInsideDiameter(D=D2, OF=OF, Ever=True)
    o0 = CPJO(s, D1=D1, D2=D2, L=L, L1=L1, H=H, A=A, R1=R1, R2=R2, OF=OF, POF=False)
    oTMP = (CYLINDER(s, R=(D1 - (D1 * 0.01)) / 2.0, H=D1 * 0.01, O=(D1 - ((D1 * 0.01) * 2.0)) / 2.0)).rotateY(90.0)
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        oL1 = (CYLINDER(s, R=D1 / 2.0, H=L11, O=DI1 / 2.0)).rotateY(90.0)
        oL3 = CPFWO(s, L=L11, B=B1, D1=D12, D2=D1, D3=D13, W=W1)
        oL1.uniteWith(oL3)
        oL3.erase()
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        oL2 = ((CYLINDER(s, R=D2 / 2.0, H=L12, O=DI2 / 2.0)).rotateY(-90.0)).translate((L, H, 0.0))
        oL4 = CPFWO(s, L=L12, B=B2, D1=D22, D2=D2, D3=D23, W=W2).rotateZ(180.0).translate((L, H, 0.0))
        oL2.uniteWith(oL4)
        oL4.erase()
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1, 0, 0), WA1)
    s.setPoint((L, H, 0.0), (1, 0, 0), WA2)
