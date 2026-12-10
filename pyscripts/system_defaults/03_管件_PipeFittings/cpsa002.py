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
from varmain.filtersub.cpsasub.cpsa_util import *


@activate(Group="Support", TooltipShort="CPSA002", TooltipLong="CPSA002", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(LS=LENGTH, TooltipShort="LS")
@param(LP=LENGTH, TooltipShort="LP")
@param(D3=LENGTH, TooltipShort="D3")
@param(H3=LENGTH, TooltipShort="H3")
@param(D4=LENGTH, TooltipShort="D4")
@param(H4=LENGTH, TooltipShort="H4")
@param(D7=LENGTH, TooltipShort="D7")
@param(H7=LENGTH, TooltipShort="H7")
@param(HO1=LENGTH, TooltipShort="HO1")
@param(HO2=LENGTH, TooltipShort="HO2")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(P=INT, TooltipShort="P")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(ID=STRING, TooltipShort="组件标识")
def CPSA002(s, D1=114.3, D2=0.0, LS=200.0, LP=0.0, D3=0.0, H3=500.0, D4=0.0, H4=0.0, D7=0.0, H7=0.0, HO1=0.0, HO2=0.0, A=0.0, OF=-1.0, P=1, H1=220.0, H2=0.0, B1=22.0, B2=0.0, ID='CPSA002', **kw):
    vC = CPSACORRV(D1=D1, D2=D2, LS=LS, LP=LP, D3=D3, H3=H3, D4=D4, H4=H4, D7=D7, H7=H7, HO1=HO1, HO2=HO2, A=A, OF=OF, P=P, H1=H1, H2=H2, B1=B1, B2=B2, L1=0.0, L2=0.0, I1=None, I2=None, CPSTYPE=2)
    R1 = vC[5] / 2.0
    R2 = vC[6] / 2.0
    R3 = vC[0] / 2.0
    R4 = vC[1] / 2.0
    oC0 = CYLINDER(s, R=vC[30], H=vC[29], O=0.0).translate((0.0, 0.0, -vC[36]))
    if vC[51]:
        oC1 = CYLINDER(s, R=vC[39], H=vC[37], O=0.0).translate((0.0, 0.0, vC[34] - vC[37]))
    else:
        oC1 = None
    if vC[52]:
        oC2 = CYLINDER(s, R=vC[50], H=vC[49], O=0.0).translate((0.0, 0.0, vC[43].z()))
    else:
        oC2 = None
    oC4 = CYLINDER(s, R=R3, H=vC[3], O=0.0).rotateY(90.0)
    if vC[32] > 0.0:
        oF1 = CYLINDER(s, R=R1, H=vC[32], O=0.0).rotateY(-90.0).translate((vC[3], 0.0, 0.0))
    else:
        oF1 = None
    oC5 = CYLINDER(s, R=R4, H=vC[4], O=0.0).rotateY(90.0).translate((0.0, 0.0, vC[31])).rotateZ(vC[48])
    if vC[33] > 0.0:
        oF2 = CYLINDER(s, R=R2, H=vC[33], O=0.0).rotateY(-90.0).translate((vC[4], 0.0, vC[31])).rotateZ(vC[48])
    else:
        oF2 = None
    oC6 = None
    oC7 = None
    oCC1 = None
    oCC2 = None
    oCC3 = None
    if vC[17] > 0.0:
        R6 = R3 - vC[17]
        oC6 = CYLINDER(s, R=R6, H=vC[3], O=0.0).rotateY(90.0)
        oCC1 = SPHERE(s, R=R6).translate((0.0, 0.0, 0.0))
        R7 = R4 - vC[17]
        oC7 = CYLINDER(s, R=R7, H=vC[4], O=0.0).rotateY(90.0).translate((0.0, 0.0, vC[31])).rotateZ(vC[48])
        oCC2 = SPHERE(s, R=R7).translate((0.0, 0.0, vC[31])).rotateZ(vC[48])
        if vC[31] != 0.0:
            if R6 != R7:
                oCC3 = CONE(s, R1=R7, R2=R6, H=abs(vC[31]), O=0.0)
            else:
                oCC3 = CYLINDER(s, R=R6, H=abs(vC[31]), O=0.0)
            if vC[31] > 0.0:
                oCC3.rotateY(180.0)
            oCC3.translate((0.0, 0.0, vC[31]))
        else:
            oCC3 = None
    if oC1:
        oC0.uniteWith(oC1)
        oC1.erase()
    if oC2:
        oC0.uniteWith(oC2)
        oC2.erase()
    if oF1:
        oC4.uniteWith(oF1)
        oF1.erase()
    oC0.uniteWith(oC4)
    oC4.erase()
    if oF2:
        oC5.uniteWith(oF2)
        oF2.erase()
    oC0.uniteWith(oC5)
    oC5.erase()
    if oC6:
        oC6.uniteWith(oCC1)
        oCC1.erase()
        if oCC3:
            oC6.uniteWith(oCC3)
            oCC3.erase()
            oCC3 = None
        oC7.uniteWith(oCC2)
        oCC2.erase()
        oC6.uniteWith(oC7)
        oC7.erase()
        oC0.subtractFrom(oC6)
        oC6.erase()
    oC0.translate((-vC[3], 0.0, 0.0))
    s.setPoint(vC[11], vC[12])
    s.setPoint(vC[13], vC[14])
    if vC[53] > 0:
        s.setPoint(vC[43], vC[44])
        return
