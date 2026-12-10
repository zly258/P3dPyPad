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


@activate(Group="Support", TooltipShort="CPMDN", TooltipLong="CPMDN", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L=LENGTH, TooltipShort="L")
@param(LN=LENGTH, TooltipShort="LN")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDN(s, D1=114.3, D2=0.0, D3=60.3, L=500.0, LN=650.0, H1=200.0, H2=300.0, H3=100.0, R2=75.0, OF=-1.0, ID='CPMDN', **kw):
    defTest = False
    try:
        pH = float(kw['pH'])
    except KeyError:
        pH = 0.0
    if D2 <= 0.0:
        D2 = D1
    if D3 <= 0.0:
        D3 = D2
    if R2 <= 0.0:
        R2 = (H1 / 2.0) - (D1 * 0.0001)
    if (L - (R2 * 3.0)) < 0.0:
        R2 = (L / 3.0) - (D1 * 0.0001)
    if H2 <= 0.0:
        H2 = H1
    if H3 <= 0.0:
        H3 = H2 / 3.0
    OF = getThickness(D=D1, OF=OF)
    pL1 = L - (R2 * 3.0)
    pH1 = H1 - (R2 * 2.0)
    pH2 = H2 - R2
    pR = R2
    o0 = (CYLINDER(s, R=D1 / 2.0, H=pL1, O=0.0)).rotateY(90.0)
    o1 = (((ARC3D2(s, D=D1 / 2.0, D2=D1 / 2.0, R=pR, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((pL1 + pR, 0.0, 0.0))
    o2 = (CYLINDER(s, R=D1 / 2.0, H=pH1, O=0.0)).translate((pL1 + pR, 0.0, -(pR + pH1)))
    o3 = (((ARC3D2(s, D=D1 / 2.0, D2=D1 / 2.0, R=pR, A=180.0)).rotateZ(90.0)).rotateX(90.0)).translate((L, 0.0, -((R2 * 2.0) + pH1)))
    if areEqual(D1, D2):
        o4 = (CYLINDER(s, R=D1 / 2.0, H=pH2, O=0.0)).translate((L, 0.0, -(pR + pH1)))
    else:
        sF = getThickness(D=D1, OF=OF, Ever=1, mustCalc=True)
        if pH <= 0.0:
            pH2a = ((H1 - R2) - (D1 / 2.0)) - sF
        else:
            pH2a = ((H1 - R2) - (D1 / 2.0)) - sF
        o4 = (CYLINDER(s, R=D1 / 2.0, H=pH2a, O=0.0)).translate((L, 0.0, -(pR + pH1)))
        o5 = (CONE(s, R1=D1 / 2.0, R2=D2 / 2.0, H=sF * 2.0, O=0.0)).translate((L, 0.0, (-(pR + pH1)) + pH2a))
        pH2b = ((H2 - pH2a) - (sF * 2.0)) - pR
        o6 = (CYLINDER(s, R=D2 / 2.0, H=pH2b, O=0.0)).translate((L, 0.0, ((-(pR + pH1)) + pH2a) + (sF * 2.0)))
        o4.uniteWith(o5)
        o5.erase()
        o4.uniteWith(o6)
        o6.erase()
    o7 = ((CYLINDER(s, R=D3 / 2.0, H=LN - L, O=0.0)).rotateY(90.0)).translate((L, 0.0, (H2 - H3) - H1))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    o0.uniteWith(o3)
    o3.erase()
    o0.uniteWith(o4)
    o4.erase()
    o0.uniteWith(o7)
    o7.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D1, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        O3 = getInsideDiameter(D=D3, OF=OF, Ever=1)
        s0 = (CYLINDER(s, R=O1 / 2.0, H=pL1, O=0.0)).rotateY(90.0)
        s1 = (((ARC3D2(s, D=O1 / 2.0, D2=O1 / 2.0, R=pR, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((pL1 + pR, 0.0, 0.0))
        s2 = (CYLINDER(s, R=O1 / 2.0, H=pH1, O=0.0)).translate((pL1 + pR, 0.0, -(pR + pH1)))
        s3 = (((ARC3D2(s, D=O1 / 2.0, D2=O1 / 2.0, R=pR, A=180.0)).rotateZ(90.0)).rotateX(90.0)).translate((pL1 + (R2 * 3.0), 0.0, -((R2 * 2.0) + pH1)))
        if areEqual(D1, D2):
            s4 = (CYLINDER(s, R=O1 / 2.0, H=pH2, O=0.0)).translate((L, 0.0, -(pR + pH1)))
        else:
            s4 = (CYLINDER(s, R=O1 / 2.0, H=pH2a, O=0.0)).translate((L, 0.0, -(pR + pH1)))
            s5 = (CONE(s, R1=O1 / 2.0, R2=O2 / 2.0, H=sF * 2.0, O=0.0)).translate((L, 0.0, (-(pR + pH1)) + pH2a))
            s6 = (CYLINDER(s, R=O2 / 2.0, H=pH2b, O=0.0)).translate((L, 0.0, ((-(pR + pH1)) + pH2a) + (sF * 2.0)))
            s4.uniteWith(s5)
            s5.erase()
            s4.uniteWith(s6)
            s6.erase()
        s7 = ((CYLINDER(s, R=O3 / 2.0, H=LN - L, O=0.0)).rotateY(90.0)).translate((L, 0.0, (H2 - H3) - H1))
        s0.uniteWith(s1)
        s1.erase()
        s0.uniteWith(s2)
        s2.erase()
        s0.uniteWith(s3)
        s3.erase()
        s0.uniteWith(s4)
        s4.erase()
        s0.uniteWith(s7)
        s7.erase()
        o0.subtractFrom(s0)
        s0.erase()
    if defTest:
        LINE(s, L=1).setEndpoints((0, 0, 0), (0, 0, -H1)).setColor(10)
        LINE(s, L=1).setEndpoints((0, 0, -H1), (L, 0, -H1)).setColor(10)
        (LINE(s, L=1).setEndpoints((L, 0, -H1), (L, 0, H2 - H1))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, H2 - H1), (L, 0, H2 - H1))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, -(D1 / 2.0)), (L, 0, -(D1 / 2.0)))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, (H2 - pH) - H1), (L, 0, (H2 - pH) - H1))).setColor(11)
        (LINE(s, L=1).setEndpoints((L, 0, (H2 - H3) - H1), (LN, 0, (H2 - H3) - H1))).setColor(4)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, 0.0, H2 - H1), (0.0, 0.0, 1.0), 0.0)
    s.setPoint((LN, 0.0, (H2 - H1) - H3), (1.0, 0.0, 0.0), 0.0)
