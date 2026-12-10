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
from varmain.weldentsub.cpnesub.cpne_util import *


@activate(Group="Support", TooltipShort="CPNE", TooltipLong="CPNE", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(D2=LENGTH, TooltipShort="D2")
@param(RA=LENGTH, TooltipShort="RA")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNE(s, D=114.3, L=100.0, D2=0.0, RA=150.0, OF=-1.0, ID='CPNE', **kw):
    vC = CPNE_util(D=D, D2=D2, OF=OF, L=L, RA=RA)
    R = vC[0] / 2.0
    R2 = vC[1] / 2.0
    o1 = CYLINDER(s, R=R, H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
    o2 = CYLINDER(s, R=R, H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
    o1.uniteWith(o2)
    o2.erase()
    if vC[5]:
        o4 = CYLINDER(s, R=vC[11], H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
        o5 = CYLINDER(s, R=vC[11], H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
        o4.uniteWith(o5)
        o5.erase()
        o1.subtractFrom(o4)
        o4.erase()
    o2 = (CYLINDER(s, R=vC[24], H=vC[24] * 2.0, O=0.0)).translate(((vC[24] - vC[6]) - vC[24], -vC[24], -vC[24]))
    o3 = (((ARC3D(s, D=R2 + 0.01, R=vC[24], A=vC[25])).rotateX(180)).rotateY(180)).translate((vC[24] - vC[6], 0.0, 0.0))
    o2.uniteWith(o3)
    o3.erase()
    o1.subtractFrom(o2)
    o2.erase()
    s.setPoint((0, 0, 0), (0, -1, 0))
    s.setPoint(vC[9], vC[12])
