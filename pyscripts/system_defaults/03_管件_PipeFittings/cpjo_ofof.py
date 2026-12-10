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
from varmain.offsetsub.cpjo import *


@activate(Group="Support", TooltipShort="CPJO_OFOF", TooltipLong="CPJO_OFOF", LengthUnit="mm", Ports=1)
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
@param(I1=LENGTH, TooltipShort="I1")
@param(L12=LENGTH, TooltipShort="L12")
@param(I2=LENGTH, TooltipShort="I2")
@param(ID=STRING, TooltipShort="组件标识")
def CPJO_OFOF(s, D1=114.3, D2=0.0, L=500.0, L1=100.0, H=230.0, A=0.0, R1=0.0, R2=0.0, OF=-1.0, L11=30.0, I1=20.0, L12=0.0, I2=0.0, ID='CPJO_OFOF', **kw):
    if D2 <= 0.0:
        D2 = D1
    if I2 <= 0.0:
        I2 = I1
    noLeft = False
    noRight = False
    if L11 == -2 or (I1 == -2):
        L11 = 0.0
        I1 = 0.0
        noLeft = True
    if L12 == 0.0:
        if noLeft:
            L12 = -2
        else:
            L12 = L11
    if L12 == -2 or (I2 == -2):
        L12 = 0.0
        I2 = 0.0
        noRight = True
    m1 = L11 - I1
    m2 = L12 - I2
    OF = getThickness(D=D1, OF=OF, Ever=True)
    o0 = CPJO(s, D1=D1, D2=D2, L=L, L1=L1, H=H, A=A, R1=R1, R2=R2, OF=OF, m1=m1, m2=m2, POF=False)
    oTMP = ((CYLINDER(s, R=(D1 - (D1 * 0.01)) / 2.0, H=D1 * 0.01, O=(D1 - ((D1 * 0.01) * 2.0)) / 2.0)).rotateY(90.0)).translate((m1, 0.0, 0.0))
    oTMP.uniteWith(o0)
    o0.erase()
    if (not noLeft):
        oL1 = CON_OF(s, D1=D1, D2=0.0, L=L11, OF=OF).rotateY(180).translate((m1, 0.0, 0.0))
        oTMP.uniteWith(oL1)
        oL1.erase()
    if (not noRight):
        oL2 = CON_OF(s, D1=D2, D2=0.0, L=L12, OF=OF).translate((L - m2, H, 0.0))
        oTMP.uniteWith(oL2)
        oL2.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1, 0, 0))
    s.setPoint((L, H, 0.0), (1, 0, 0))
