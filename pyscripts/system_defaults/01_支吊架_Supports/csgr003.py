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
from varmain.supportssub.csgrsub.csgr002 import *
from varmain.divsub.cnut6_001 import *
from varmain.divsub.cbolt6_001 import *


@activate(Group="Support", TooltipShort="CSGR003", TooltipLong="CSGR003", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(SL=LENGTH, TooltipShort="SL")
@param(SW=LENGTH, TooltipShort="SW")
@param(SH=LENGTH, TooltipShort="SH")
@param(ST=LENGTH, TooltipShort="ST")
@param(RC=LENGTH, TooltipShort="RC")
@param(RD=LENGTH, TooltipShort="RD")
@param(RL=LENGTH, TooltipShort="RL")
@param(RDI=LENGTH, TooltipShort="RDI")
@param(RLI=LENGTH, TooltipShort="RLI")
@param(RTYPE=INT, TooltipShort="RTYPE")
@param(TRAV=LENGTH, TooltipShort="TRAV")
@param(H=LENGTH, TooltipShort="H")
@param(test=LENGTH, TooltipShort="test")
@param(ID=STRING, TooltipShort="组件标识")
def CSGR003(s, D=116.0, SL=250.0, SW=200.0, SH=100.0, ST=10.0, RC=150.0, RD=80.0, RL=150.0, RDI=0.0, RLI=50.0, RTYPE=0, TRAV=0.0, H=180.0, test=False, ID='CSGR003', **kw):
    R1, R2, R3, RM, RD, RDI, RLI, LM = CSGR000_util(D=D, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE)
    if SW <= 0.0:
        SW = SL
    if SH <= 0.0:
        SH = (RC - RM) + R3
    if ST <= 0.0:
        ST = (RC - RM) - R2
    tM = 0.0
    if TRAV > 0.0:
        mX = (SW - (ST * 2.0)) - RL
        if TRAV > mX:
            TRAV = mX
        tM = TRAV - (mX / 2.0)
    SWx = SW - ST
    HS = SH
    o0 = ((BOX(s, L=SW, W=SL, H=ST).translate((ST / 2.0, 0.0, 0.0))).rotateY(90.0)).translate((0.0, -tM, -(H - ST)))
    o1 = CSGR002(s, D=D, SL=SL, SW=SW, SH=SH, ST=ST, RC=RC, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE, TRAV=TRAV, HL=0.0, HW=0.0, HH=0.0, test=test)
    o0.uniteWith(o1)
    o1.erase()
    tP = -(RC - ST)
    rD = RDI * 0.5
    nH = (round(rD * 750)) / 1000
    rW = (round(rD * 1500)) / 1000
    nD = rW * 0.75
    rL = (nH * 2.5) + SW
    bL = H - RM
    bPX = [(SL / 2.0) - nD, -((SL / 2.0) - nD)]
    bPY = [-((SW - ST) / 2.0), (SW - ST) / 2.0]
    for pX in bPX:
        for pY in bPY:
            o1 = (BOX(s, L=ST, W=SH, H=nD * 2.0)).translate((pX, pY - tM, tP + (SH / 2.0)))
            o0.subtractFrom(o1)
            o1.erase()
    cA = ((SL - R2) - (nD * 4.0)) / 2.0
    if cA > 0.0:
        cB = SH - ST
        cC = sqrt((pow(SH - ST, 2.0)) + pow(cA, 2.0))
        ac = asDegrees(acos(cB / cC))
        o1 = ((BOX(s, L=ST, W=cC, H=cB).translate((-(cB / 2.0), ST / 2.0, cC / 2.0))).rotateY(ac)).translate((-((SL / 2.0) - (nD * 2.0)), (-(SW / 2.0)) - tM, tP))
        o2 = ((BOX(s, L=ST, W=cC, H=cB).translate((cB / 2.0, ST / 2.0, cC / 2.0))).rotateY(-ac)).translate(((SL / 2.0) - (nD * 2.0), (-(SW / 2.0)) - tM, tP))
        o3 = ((BOX(s, L=ST, W=cC, H=cB).translate((-(cB / 2.0), -(ST / 2.0), cC / 2.0))).rotateY(ac)).translate((-((SL / 2.0) - (nD * 2.0)), (SW / 2.0) - tM, tP))
        o4 = ((BOX(s, L=ST, W=cC, H=cB).translate((cB / 2.0, -(ST / 2.0), cC / 2.0))).rotateY(-ac)).translate(((SL / 2.0) - (nD * 2.0), (SW / 2.0) - tM, tP))
        o0.subtractFrom(o1)
        o1.erase()
        o0.subtractFrom(o2)
        o2.erase()
        o0.subtractFrom(o3)
        o3.erase()
        o0.subtractFrom(o4)
        o4.erase()
    bPX = [(SL / 2.0) - nD, -((SL / 2.0) - nD)]
    bPY = [(SW / 2.0) - nD, -((SW / 2.0) - nD)]
    for pX in bPX:
        for pY in bPY:
            o1 = CNUT6_001(s, D=rD, W=rW, H=nH).rotateY(-90.0).translate((pX, pY - tM, tP))
            o2 = CBOLT6_001(s, D=rD, L=bL, W=rW, H=nH).rotateY(90.0).translate((pX, pY - tM, -(H - bL)))
            o0.uniteWith(o1)
            o1.erase()
            o0.uniteWith(o2)
            o2.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setLinearDimension('H', (0, 0, 0), (0, 0, -H))
