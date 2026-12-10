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
from varmain.weldentsub.cpnlsub.cpnl_util import *


@activate(Group="Support", TooltipShort="CPNL", TooltipLong="CPNL", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(D2=LENGTH, TooltipShort="D2")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPNL(s, D=114.3, L=100.0, D2=0.0, A=0.0, OF=-1.0, ID='CPNL', **kw):
    vC = CPNL_util(D=D, D2=D2, A=A, OF=OF, L=L)
    R = vC[0] / 2.0
    R2 = vC[1] / 2.0
    o1 = CYLINDER(s, R=R, H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
    o6 = CYLINDER(s, R=R, H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
    o1.uniteWith(o6)
    o6.erase()
    if vC[5]:
        o4 = CYLINDER(s, R=vC[11], H=vC[13], O=0.0).rotateY(90).rotateZ(vC[2])
        o7 = CYLINDER(s, R=vC[11], H=vC[6], O=0.0).rotateY(90).rotateZ(vC[2] + 180.0)
        o4.uniteWith(o7)
        o7.erase()
        o1.subtractFrom(o4)
        o4.erase()
    o5 = CYLINDER(s, R=R2, H=vC[10], O=0.0).rotateY(270).translate((vC[10] / 2.0, -vC[8], 0))
    o9 = BOX(s, L=R2, W=vC[1], H=vC[10]).translate((0.0, -(R2 + (R2 / 2.0)), 0))
    o5.uniteWith(o9)
    o9.erase()
    o1.subtractFrom(o5)
    o5.erase()
    o1.translate((vC[7], vC[8], 0.0))
    s.setPoint((0, 0, 0), (0, -1, 0))
    s.setPoint(vC[9], vC[12])
