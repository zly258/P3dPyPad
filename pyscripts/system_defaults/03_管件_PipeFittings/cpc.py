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


@activate(Group="Support", TooltipShort="CPC", TooltipLong="CPC", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(DISP=INT, TooltipShort="DISP")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPC(s, D=114.3, L=64.0, DISP=0, OF=-1.0, ID='CPC', **kw):
    OF = getThickness(D=D, OF=OF, Ever=1)
    vTH = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    sF = getThickness(D=D, OF=OF, Ever=1, mustCalc=True)
    if DISP == 0 or (DISP == 3):
        o2 = (TORISPHERICHEAD(s, R=D / 2.0)).rotateY(90.0)
        vT = o2.parameters()
        vTH = float(vT['H'])
        if (L - vTH) < 0.0:
            o2.erase()
            o2 = (TORISPHERICHEADH(s, R=D / 2.0, H=L)).rotateY(90.0)
            vTH = L
        o2.translate((L - vTH, 0.0, 0.0))
    if DISP == 1:
        vTH = vTH + vTH
        o2 = ((CYLINDER(s, R=(D + vTH) / 2.0, H=vTH, O=0.0)).rotateY(90)).translate((L - vTH, 0.0, 0.0))
    else:
        o2 = ((CYLINDER(s, R=D / 2.0, H=vTH, O=0.0)).rotateY(90)).translate((L - vTH, 0.0, 0.0))
    if DISP == 3:
        sFx = sF / 4.0
        x1 = (BOX(s, L=vTH, W=D / 2.0, H=L)).translate((L / 2.0, 0.0, D / 4.0))
        x2 = ((BOX(s, L=vTH, W=D / 2.0, H=L)).translate((L / 2.0, 0.0, D / 4.0))).rotateX(120.0)
        x1.uniteWith(x2)
        x2.erase()
        x3 = ((BOX(s, L=vTH, W=D / 2.0, H=L)).translate((L / 2.0, 0.0, D / 4.0))).rotateX(-120.0)
        x1.uniteWith(x3)
        x3.erase()
        x4 = (CYLINDER(s, R=D / 2.0, H=L, O=0.0)).rotateY(90.0)
        x1.intersectWith(x4)
        x4.erase()
        o2.uniteWith(x1)
        x1.erase()
    if (L - vTH) > 0.0:
        o1 = (CYLINDER(s, R=D / 2.0, H=L - vTH, O=0.0)).rotateY(90.0)
        o1.uniteWith(o2)
        o2.erase()
    else:
        o1 = o2
    if (not OF == 0.0):
        if OF == -1:
            O = CON_OF_DIV(D)
        else:
            O = D - (OF * 2.0)
        L2 = (L - (D - O)) + OF
        if DISP == 0 or (DISP == 3):
            o4 = (TORISPHERICHEAD(s, R=O / 2.0)).rotateY(90.0)
            o4.translate((L - vTH, 0.0, 0.0))
        o4 = None
        if (L - vTH) > 0.0:
            o3 = (CYLINDER(s, R=O / 2.0, H=L - vTH, O=0.0)).rotateY(90.0)
            if o4:
                o3.uniteWith(o4)
                o4.erase()
            o1.subtractFrom(o3)
            o3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.0)
