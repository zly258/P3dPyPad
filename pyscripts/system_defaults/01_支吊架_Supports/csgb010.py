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
from varmain.supportssub.csgcsub.csgc002 import *


@activate(Group="Support", TooltipShort="CSGB010", TooltipLong="CSGB010", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(W=LENGTH, TooltipShort="W")
@param(K=LENGTH, TooltipShort="K")
@param(SL=LENGTH, TooltipShort="SL")
@param(SW=LENGTH, TooltipShort="SW")
@param(ST=LENGTH, TooltipShort="ST")
@param(SM=LENGTH, TooltipShort="SM")
@param(SD=LENGTH, TooltipShort="SD")
@param(E=LENGTH, TooltipShort="E")
@param(BL=LENGTH, TooltipShort="BL")
@param(BW=LENGTH, TooltipShort="BW")
@param(BH=LENGTH, TooltipShort="BH")
@param(ID=STRING, TooltipShort="组件标识")
def CSGB010(s, D=116.0, L=40.0, W=4.0, K=0.0, SL=180.0, SW=80.0, ST=0.0, SM=20.0, SD=-1.0, E=90.0, BL=220.0, BW=60.0, BH=2.0, ID='CSGB010', **kw):
    R1 = D / 2.0
    R2 = R1 + W
    if SW <= 0.0:
        SW = SL
    if K <= 0.0:
        K = D + (L * 2.0)
    if BL <= 0.0:
        BL = SL
    if BW <= 0.0:
        BW = L
    if ST <= 0.0:
        ST = W
    o0 = CSGB010_Sub(s, D=D, SL=SL, SW=SW, ST=ST, SM=SM, SD=SD, E=E).rotateZ(180.0).translate((-((D / 2.0) + W), 0.0, 0.0))
    o1 = ((CYLINDER(s, R=E * 0.01, H=ST, O=0.0)).rotateY(180.0)).translate((-(((D + E) / 2.0) + W), 0.0, 0.0))
    o2 = CSGC002(s, D=D, L=L, W=W, K=K).rotateY(-90).translate((0.0, 0.0, L / 2.0))
    o3 = CSGC002(s, D=D, L=L, W=W, K=K).rotateY(-90).translate((0.0, 0.0, SL - (L / 2.0)))
    o4 = CSGB010_Rem(s, D=D, L=L, W=W, SL=SL, SD=SD, SW=SW, ST=ST)
    if BH > 0.0:
        o5 = CYLINDER(s, R=R1, H=BL, O=R1 - BH)
        o6 = BOX(s, L=BW, W=BL, H=D).translate((0.0, 0.0, BL / 2.0))
    else:
        o5 = None
    o1.uniteWith(o0)
    o0.erase()
    o1.subtractFrom(o4)
    o4.erase()
    o1.uniteWith(o2)
    o2.erase()
    o1.uniteWith(o3)
    o3.erase()
    if o5:
        o5.intersectWith(o6)
        o6.erase()
        o1.uniteWith(o5)
        o5.erase()
    o1.translate((0.0, 0.0, ST))
    s.setPoint((0, 0, ST + (SL / 2.0)), (0.0, 0.0, -1.0))


def CSGB010_Sub(s, D=124.0, SL=180.0, SW=80.0, ST=0.0, SM=20.0, SD=-1.0, E=90.0, ID='CSGB010_Sub', **kw):
    if ST <= 0:
        ST = getThickness(D=SL, OF=0.0, Ever=1, mustCalc=True) / 2.0
    o1 = BOX(s, L=SW, W=ST, H=E).translate((E / 2.0, 0.0, -(ST / 2.0)))
    o2 = CSGB010_Tmp(s, D=D, SL=SL, ST=ST, SM=SM, E=E)
    if SD >= -1.0:
        if (not SD < 0.0):
            pass
    if SD > 0.0:
        if SD < 0.0:
            SD = SW - (ST * 4.0)
        if SD > D:
            SD = D - ST
        mL = (SD / 2.0) + (ST / 2.0)
        o2.translate((0.0, mL, 0.0))
        o3 = CSGB010_Tmp(s, D=D, SL=SL, ST=ST, SM=SM, E=E).translate((0.0, -mL, 0.0))
    else:
        o3 = None
    o1.uniteWith(o2)
    o2.erase()
    if o3:
        o1.uniteWith(o3)
        o3.erase()
        return


def CSGB010_Tmp(s, D=124.0, SL=180.0, ST=0.0, SM=20.0, E=90.0, ID='CSGB010_Tmp', **kw):
    if ST <= 0:
        ST = getThickness(D=SL, OF=0.0, Ever=1, mustCalc=True) / 2.0
    xE = E + (D / 2.0)
    o1 = BOX(s, L=ST, W=SL, H=xE).translate(((xE / 2.0) - (D / 2.0), 0.0, SL / 2.0))
    if SM > 0.0:
        tE = E - SM
        tH = SL - SM
    else:
        tE = E
        tH = SL
    tL = sqrt(pow(tE, 2.0) + pow(tH, 2.0))
    tA = asDegrees(asin(tE / tL))
    o2 = ((BOX(s, L=ST, W=tL, H=tL).translate((tL / 2.0, 0.0, tL / 2.0))).rotateY(-tA)).translate((E, 0.0, SM))
    o1.subtractFrom(o2)
    o2.erase()


def CSGB010_Rem(s, D=124.0, L=40.0, W=4.0, SL=180.0, SD=-1.0, SW=80.0, ST=0.0, ID='CSGB010_Tmp', **kw):
    R1 = D / 2.0
    R2 = R1 + W
    if ST <= 0.0:
        ST = W
    o4 = CYLINDER(s, R=R1, H=SL, O=0.0)
    tL = R2 * 2.0
    tH = SL - (L * 2.0)
    if SD != 0 and SD >= -1.0:
        if SD < 0.0 or (SD >= D):
            SD = SW - (ST * 4.0)
            if SD > D:
                SD = D - ST
        tW = (sqrt(pow(R1, 2.0) - (pow(SD / 2.0, 2.0)))) * 2.0
    else:
        tW = D
    o5 = BOX(s, L=tL, W=tH, H=tW).translate((0.0, 0.0, SL / 2.0))
    o4.uniteWith(o5)
    o5.erase()
