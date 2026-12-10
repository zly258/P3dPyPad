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


@activate(Group="Support", TooltipShort="CSGH008", TooltipLong="CSGH008", LengthUnit="mm", Ports=1)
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
@param(HL1=LENGTH, TooltipShort="HL1")
@param(HL2=LENGTH, TooltipShort="HL2")
@param(HL21=LENGTH, TooltipShort="HL21")
@param(HL22=LENGTH, TooltipShort="HL22")
@param(HD21=LENGTH, TooltipShort="HD21")
@param(HD22=LENGTH, TooltipShort="HD22")
@param(HD3=LENGTH, TooltipShort="HD3")
@param(HT4=LENGTH, TooltipShort="HT4")
@param(HL4=LENGTH, TooltipShort="HL4")
@param(HW4=LENGTH, TooltipShort="HW4")
@param(HH4=LENGTH, TooltipShort="HH4")
@param(test=LENGTH, TooltipShort="test")
@param(ID=STRING, TooltipShort="组件标识")
def CSGH008(s, D=116.0, H=500.0, BW=0.0, BH=0.0, BL=50.0, BT=5.0, RD=80.0, RL=150.0, RDI=0.0, RLI=50.0, RTYPE=0, DOUBROLL=0, HL1=0.0, HL2=0.0, HL21=0.0, HL22=0.0, HD21=0.0, HD22=0.0, HD3=0.0, HT4=0.0, HL4=0.0, HW4=0.0, HH4=0.0, test=False, ID='CSGH008', **kw):
    R1, R2, R3, RC, RD, RDI, RLI, LM = CSGR000_util(D=D, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE)
    if HL1 <= 0.0:
        HL1 = (H - R1) / 5.0
    if HL2 <= 0.0:
        HL2 = (H - R1) / 3.0
    if HD21 <= 0.0:
        HD21 = D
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
    if HT4 <= 0.0:
        HT4 = BT
    if HL4 <= 0.0:
        HL4 = HD3 + (HT4 * 3.0)
    if HW4 <= 0.0:
        HW4 = HD3
    if HH4 <= 0.0:
        HH4 = HD3
    if HL21 <= 0.0:
        HL21 = (HD21 / 2.0) - (HD3 * 2.0)
    if HL22 <= 0.0:
        HL22 = HL2 / 10.0
    if HD22 <= 0.0:
        HD22 = HD21 * 1.2
    tP = BH - RC
    cR2 = HD21 / 2.0
    cR3 = HD22 / 2.0
    o0 = ((CONE(s, R1=HD3 * 2.0, R2=cR2, H=HL21, E=0.0)).rotateX(-90.0)).translate((0.0, tP + HL1, 0.0))
    o1 = ((CYLINDER(s, R=cR2, H=(HL2 - HL21) - HL22, O=0.0)).rotateX(-90.0)).translate((0.0, (tP + HL1) + HL21, 0.0))
    o2 = CYLINDER(s, R=cR3, H=HL22, O=0.0).rotateX(90.0).translate((0.0, (tP + HL1) + HL2, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    o0.uniteWith(o2)
    o2.erase()
    o0.rotateX(90.0).rotateZ(90.0)
    o3 = CSGH007(s, D=D, H=H, BW=BW, BH=BH, BL=BL, BT=BT, RD=RD, RL=RL, RDI=RDI, RLI=RLI, RTYPE=RTYPE, DOUBROLL=DOUBROLL, HD3=HD3, HT4=HT4, HL4=HL4, HW4=HW4, HH4=HH4, test=test)
    o0.uniteWith(o3)
    o3.erase()
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setLinearDimension('H', (0, 0, 0), (0, 0, H))
