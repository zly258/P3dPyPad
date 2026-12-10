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


@activate(Group="Support", TooltipShort="CPC_Q_", TooltipLong="CPC_Q_", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(CW=LENGTH, TooltipShort="CW")
@param(CH=LENGTH, TooltipShort="CH")
@param(CC=LENGTH, TooltipShort="CC")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPC_Q_(s, CW=40.0, CH=0.0, CC=0.0, OF=-1.0, ID='CPC_Q_', **kw):
    OF = getThickness(CW, OF=OF, Ever=1)
    sF = getThickness(CW, OF=OF, Ever=1, mustCalc=True)
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=0.0)
    o0 = CYLINDER(s, R=vC[5], H=sF, O=0.0).rotateY(-90.0).translate((vC[6], 0.0, 0.0))
    o1 = CON_Q_(s, CW=vC[0], CH=vC[1], CC=vC[2], O=vC[3]).rotateY(180).translate((vC[6], 0.0, 0.0))
    o0.uniteWith(o1)
    o1.erase()
    o2 = CPC_Q__Sub(s, CW=vC[0], CH=vC[1], CC=vC[2], OF=OF)
    o0.uniteWith(o2)
    o2.erase()
    o3 = CPC_Q__Sub(s, CW=vC[0], CH=vC[1], CC=vC[2], OF=OF).rotateX(180.0)
    o0.uniteWith(o3)
    o3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)


def CPC_Q__Sub(s, CW=40.0, CH=0.0, CC=0.0, OF=0.0, ID='CPC_Q__Sub', **kw):
    vC = CON_Q__Calc(CW=CW, CH=CH, CC=CC, O=0.0)
    p0 = BOX(s, L=vC[1], W=vC[13], H=vC[23]).rotateX(-90).rotateY(-90).translate((-vC[24], -vC[22], -vC[25]))
    p1 = BOX(s, L=vC[26], W=vC[13], H=vC[28]).rotateX(-90).rotateY(-90).translate((-vC[27], -vC[22], -vC[29]))
    p0.uniteWith(p1)
    p1.erase()
    p2 = (((BOX(s, L=vC[28], W=vC[13], H=vC[28]).rotateX(-90).rotateY(-90).translate((vC[28] / 2.0, vC[13] / 2.0, vC[28] / 2.0))).rotateY(-45.0)).rotateX(180.0)).translate((-vC[9], 0.0, -vC[6]))
    p0.subtractFrom(p2)
    p2.erase()
    p3 = (((BOX(s, L=vC[28], W=vC[13], H=vC[28]).rotateX(-90).rotateY(-90).translate((vC[28] / 2.0, vC[13] / 2.0, vC[28] / 2.0))).rotateZ(180.0)).rotateY(-45.0)).translate((-vC[30], 0.0, -vC[31]))
    p0.subtractFrom(p3)
    p3.erase()
    p0.rotateY(-90.0)
