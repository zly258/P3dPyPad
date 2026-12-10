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
from varmain.teesub.cptsesub.cptse import *


@activate(Group="Support", TooltipShort="CPTSE_POFOFOF", TooltipLong="CPTSE_POFOFOF", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(I1=LENGTH, TooltipShort="I1")
@param(I2=LENGTH, TooltipShort="I2")
@param(I3=LENGTH, TooltipShort="I3")
@param(E=LENGTH, TooltipShort="E")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTSE_POFOFOF(s, D1=114.3, D2=0.0, D3=60.3, L1=105.0, L2=0.0, L3=95.0, I1=20.0, I2=20.0, I3=20.0, E=0.0, A=90.0, OF=-1.0, ID='CPTSE_POFOFOF', **kw):
    OF = getThickness(D=D1, OF=OF, Ever=1)
    if D2 == 0.0:
        D2 = D1
    if D3 == 0.0:
        D3 = D1
    if L2 == 0.0:
        L2 = L1
    if L3 == 0.0:
        L3 = L1
    if I2 == 0.0:
        I2 = I1
    if I3 == 0.0:
        I3 = I1
    D1 = D1 + (getThickness(D1, OF=OF, Ever=1) * 2.0)
    D2 = D2 + (getThickness(D2, OF=OF, Ever=1) * 2.0)
    D3 = D3 + (getThickness(D3, OF=OF, Ever=1) * 2.0)
    if E <= 0.0:
        if ((D1 / 2.0) - (D3 / 2.0)) == 0.0:
            E = (D1 / 2.0) - (D3 / 2.0)
        else:
            xD4 = (D1 / 2.0) - (D2 / 2.0)
            obL = sqrt(pow(xD4, 2) + (pow(L1 + L2, 2.0)))
            xL1 = pow(xD4, 2.0) / obL
            xL2 = obL - xL1
            xR = (D2 / 2.0) + (L2 * (tan(atan((sqrt(xL2 * xL1)) / xL2))))
            E = xR - (D3 / 2.0)
    o0 = CPTSE(s, D1=D1, D2=D2, D3=D3, L1=L1 + I1, L2=L2 + I2, L3=L3 + I3, I1=-I1, I2=-I2, I3=-I3, A=A, E=E, OF=OF)
    pA1 = o0.pointAt(0)
    pD1 = o0.directionAt(0)
    pA2 = o0.pointAt(1)
    pD2 = o0.directionAt(1)
    pA3 = o0.pointAt(2)
    pD3 = o0.directionAt(2)
    pD1 = o0.directionAt(0)
    pP1 = mTransform().rotateZ(pD1.theta()) * mPoint(L1, 0, 0)
    oTMP = ((CYLINDER(s, R=D1 / 2.0, H=0.001, O=(D1 - 0.01) / 2.0)).rotateY(-90)).translate(pP1)
    oTMP.uniteWith(o0)
    o0.erase()
    s.setPoint(pA1, pD1)
    s.setPoint(pA2, pD2)
    s.setPoint(pA3, pD3)
