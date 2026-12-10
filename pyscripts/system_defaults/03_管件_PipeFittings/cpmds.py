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


@activate(Group="Support", TooltipShort="CPMDS", TooltipLong="CPMDS", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(D2=LENGTH, TooltipShort="D2")
@param(L=LENGTH, TooltipShort="L")
@param(SL=LENGTH, TooltipShort="SL")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(R2=LENGTH, TooltipShort="R2")
@param(OF=LENGTH, TooltipShort="OF")
@param(RHD=INT, TooltipShort="RHD")
@param(ID=STRING, TooltipShort="组件标识")
def CPMDS(s, D=114.3, D2=0.0, L=500.0, SL=0.0, H1=200.0, H2=300.0, R2=75.0, OF=-1.0, RHD=1, ID='CPMDS', **kw):
    defTest = False
    try:
        pH = float(kw['pH'])
    except KeyError:
        pH = 0.0
    if D2 <= 0.0:
        D2 = D
    if SL <= 0.0:
        SL = D2
    if R2 <= 0.0:
        R2 = (H1 / 2.0) - (D * 0.0001)
    if (L - (R2 * 3.0)) < 0.0:
        R2 = (L / 3.0) - (D * 0.0001)
    if H2 <= 0.0:
        H2 = H1
    OF = getThickness(D=D, OF=OF)
    pL1 = L - (R2 * 3.0)
    pH1 = H1 - (R2 * 2.0)
    pH2 = H2 - R2
    pR = R2
    o0 = (CYLINDER(s, R=D / 2.0, H=pL1, O=0.0)).rotateY(90.0)
    o1 = (((ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((pL1 + pR, 0.0, 0.0))
    o2 = (CYLINDER(s, R=D / 2.0, H=pH1, O=0.0)).translate((pL1 + pR, 0.0, -(pR + pH1)))
    o3 = (((ARC3D2(s, D=D / 2.0, D2=D / 2.0, R=pR, A=180.0)).rotateZ(90.0)).rotateX(90.0)).translate((L, 0.0, -((R2 * 2.0) + pH1)))
    if areEqual(D, D2):
        o4 = (CYLINDER(s, R=D / 2.0, H=pH2, O=0.0)).translate((L, 0.0, -(pR + pH1)))
    else:
        sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
        if pH <= 0.0:
            pH2a = ((H1 - R2) - (D / 2.0)) - sF
        else:
            pH2a = ((H1 - R2) - (D / 2.0)) - sF
        o4 = (CYLINDER(s, R=D / 2.0, H=pH2a, O=0.0)).translate((L, 0.0, -(pR + pH1)))
        o5 = (CONE(s, R1=D / 2.0, R2=D2 / 2.0, H=sF * 2.0, O=0.0)).translate((L, 0.0, (-(pR + pH1)) + pH2a))
        pH2b = ((H2 - pH2a) - (sF * 2.0)) - pR
        o6 = (CYLINDER(s, R=D2 / 2.0, H=pH2b, O=0.0)).translate((L, 0.0, ((-(pR + pH1)) + pH2a) + (sF * 2.0)))
        o4.uniteWith(o5)
        o5.erase()
        o4.uniteWith(o6)
        o6.erase()
    o7 = (CYLINDER(s, R=D2 / 2.0, H=SL, O=0.0)).rotateY(90.0)
    if RHD == 1:
        o7.rotateZ(90.0)
        yP2 = SL
        yD2 = 1.0
    else:
        o7.rotateZ(-90.0)
        yP2 = -SL
        yD2 = -1.0
    o7.translate((L, 0.0, H2 - H1))
    o8 = (SPHERE(s, R=D2 / 2)).translate((L, 0.0, H2 - H1))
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
    o0.uniteWith(o8)
    o8.erase()
    if OF > 0.0:
        O1 = getInsideDiameter(D=D, OF=OF, Ever=1)
        O2 = getInsideDiameter(D=D2, OF=OF, Ever=1)
        s0 = (CYLINDER(s, R=O1 / 2.0, H=pL1, O=0.0)).rotateY(90.0)
        s1 = (((ARC3D2(s, D=O1 / 2.0, D2=O1 / 2.0, R=pR, A=90.0)).rotateZ(180.0)).rotateX(90.0)).translate((pL1 + pR, 0.0, 0.0))
        s2 = (CYLINDER(s, R=O1 / 2.0, H=pH1, O=0.0)).translate((pL1 + pR, 0.0, -(pR + pH1)))
        s3 = (((ARC3D2(s, D=O1 / 2.0, D2=O1 / 2.0, R=pR, A=180.0)).rotateZ(90.0)).rotateX(90.0)).translate((pL1 + (R2 * 3.0), 0.0, -((R2 * 2.0) + pH1)))
        if areEqual(D, D2):
            s4 = (CYLINDER(s, R=O1 / 2.0, H=pH2, O=0.0)).translate((L, 0.0, -(pR + pH1)))
        else:
            s4 = (CYLINDER(s, R=O1 / 2.0, H=pH2a, O=0.0)).translate((L, 0.0, -(pR + pH1)))
            s5 = (CONE(s, R1=O1 / 2.0, R2=O2 / 2.0, H=sF * 2.0, O=0.0)).translate((L, 0.0, (-(pR + pH1)) + pH2a))
            s6 = (CYLINDER(s, R=O2 / 2.0, H=pH2b, O=0.0)).translate((L, 0.0, ((-(pR + pH1)) + pH2a) + (sF * 2.0)))
            s4.uniteWith(s5)
            s5.erase()
            s4.uniteWith(s6)
            s6.erase()
        s7 = (CYLINDER(s, R=O2 / 2.0, H=SL, O=0.0)).rotateY(90.0)
        if RHD == 1:
            s7.rotateZ(90.0)
        else:
            s7.rotateZ(-90.0)
        s7.translate((L, 0.0, H2 - H1))
        s8 = (SPHERE(s, R=O2 / 2)).translate((L, 0.0, H2 - H1))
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
        s0.uniteWith(s8)
        s8.erase()
        o0.subtractFrom(s0)
        s0.erase()
    if defTest:
        LINE(s, L=1).setEndpoints((0, 0, 0), (0, 0, -H1)).setColor(10)
        LINE(s, L=1).setEndpoints((0, 0, -H1), (L, 0, -H1)).setColor(10)
        (LINE(s, L=1).setEndpoints((L, 0, -H1), (L, 0, H2 - H1))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, H2 - H1), (L, 0, H2 - H1))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, -(D / 2.0)), (L, 0, -(D / 2.0)))).setColor(10)
        (LINE(s, L=1).setEndpoints((0, 0, (H2 - pH) - H1), (L, 0, (H2 - pH) - H1))).setColor(11)
        if RHD == 1:
            (LINE(s, L=1).setEndpoints((L, 0, (H2 - H1) - (D2 / 2.0)), (L, 200.0, (H2 - H1) - (D2 / 2.0)))).setColor(1)
        else:
            (LINE(s, L=1).setEndpoints((L, 0, (H2 - H1) - (D2 / 2.0)), (L, -200.0, (H2 - H1) - (D2 / 2.0)))).setColor(1)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
    s.setPoint((L, yP2, H2 - H1), (0.0, yD2, 0.0), 0.0)
