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
from varmain.divsub.cnut6_001 import *
from varmain.supportssub.csghsub.csgh007 import *


@activate(Group="Support", TooltipShort="CSGH009", TooltipLong="CSGH009", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(H=LENGTH, TooltipShort="H")
@param(BW=LENGTH, TooltipShort="BW")
@param(BH=LENGTH, TooltipShort="BH")
@param(BL=LENGTH, TooltipShort="BL")
@param(BT=LENGTH, TooltipShort="BT")
@param(RD=LENGTH, TooltipShort="RD")
@param(RL=LENGTH, TooltipShort="RL")
@param(RDI=LENGTH, TooltipShort="RDI")
@param(RLI=LENGTH, TooltipShort="RLI")
@param(RTYPE=INT, TooltipShort="RTYPE")
@param(DOUBROLL=INT, TooltipShort="DOUBROLL")
@param(HD3=LENGTH, TooltipShort="HD3")
@param(HS=LENGTH, TooltipShort="HS")
@param(HO=LENGTH, TooltipShort="HO")
@param(test=LENGTH, TooltipShort="test")
@param(ID=STRING, TooltipShort="组件标识")
def CSGH009(s, D=116.0, H=500.0, BW=0.0, BH=0.0, BL=50.0, BT=5.0, RD=80.0, RL=150.0, RDI=0.0, RLI=50.0, RTYPE=0, DOUBROLL=0, HD3=0.0, HS=10.0, HO=0.0, test=False, ID='CSGH009', **kw):
    R1, R2, R3, RC, RD, RDI, RLI, LM = CSGR000_util(D=D, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE)
    if HD3 <= 0.0:
        HD3 = D / 10.0
    nHT = (round(HD3 * 750)) / 1000
    if BH <= 0.0:
        BH = ((RC + R1) + (nHT * 2.0)) + (BL / 2.0)
        if DOUBROLL:
            BH = BH + ((R2 + R3) + R3)
    if BW <= 0.0:
        BW = RL
    if BW <= D:
        BW = D
    tP = BH - RC
    o0 = ((CYLINDER(s, R=HD3 / 2.0, H=(H - BH) + RC, O=0.0)).rotateX(-90.0)).translate((0.0, tP, 0.0))
    o1 = ((CBOLT_001(s, D=HD3, L=nHT * 2.0)).rotateZ(90.0)).translate((0.0, (tP - BT) - (nHT * 1.5), 0.0))
    o2 = CNUT6_001(s, D=HD3, W=0.0, H=nHT).rotateZ(90.0).translate((0.0, tP, 0.0))
    o3 = CNUT6_001(s, D=HD3, W=0.0, H=nHT).rotateZ(-90.0).translate((0.0, tP - BT, 0.0))
    o4 = ((CBOLT_001(s, D=HD3, L=(nHT * 2.0) + HS)).rotateZ(90.0)).translate((0.0, H - (nHT * 0.5), 0.0))
    o5 = CNUT6_001(s, D=HD3, W=0.0, H=nHT).rotateZ(90.0).translate((0.0, H + HS, 0.0))
    o6 = CNUT6_001(s, D=HD3, W=0.0, H=nHT).rotateZ(-90.0).translate((0.0, H, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    o0.uniteWith(o3)
    o3.erase()
    o0.uniteWith(o4)
    o4.erase()
    o0.uniteWith(o5)
    o5.erase()
    o0.uniteWith(o6)
    o6.erase()
    o0.rotateX(90.0).rotateZ(90.0)
    o7 = CSGH007sub(s, D=D, BW=BW, BH=BH, BL=BL, BT=BT, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE, DOUBROLL=DOUBROLL, HD3=HD3, test=test).translate((0.0, 0.0, tP))
    o0.uniteWith(o7)
    o7.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setLinearDimension('H', (0, 0, 0), (0, 0, H))
