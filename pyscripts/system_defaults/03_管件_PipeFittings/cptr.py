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
from varmain.teesub.cptrsub.cptr_util import *


@activate(Group="Support", TooltipShort="CPTR", TooltipLong="CPTR", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(H3=LENGTH, TooltipShort="H3")
@param(R3=LENGTH, TooltipShort="R3")
@param(A=ANGLE, TooltipShort="A")
@param(OF=LENGTH, TooltipShort="OF")
@param(ID=STRING, TooltipShort="组件标识")
def CPTR(s, D1=114.3, D2=0.0, D3=0.0, L1=350.0, L2=100.0, L3=250.0, H3=180.0, R3=0.0, A=0.0, OF=-1.0, ID='CPTR', **kw):
    vC = CPTRCORRV(D1=D1, D2=D2, D3=D3, L1=L1, L2=L2, L3=L3, H3=H3, R3=R3, A=A, OF=OF, L12=0.0, I1=0.0, L22=0.0, I2=0.0, L32=0.0, I3=0.0, Ever=None, FN=None, CPSTYPE=None)
    R1 = vC[0] / 2.0
    R2 = vC[1] / 2.0
    R3 = vC[2] / 2.0
    if vC[0] == vC[1]:
        o1 = CYLINDER(s, R=R1, H=vC[12], O=0.0).rotateY(270).translate((vC[4], 0, 0))
        if vC[11]:
            o3 = CYLINDER(s, R=vC[8], H=vC[12], O=0.0).rotateY(270).translate((vC[4], 0, 0))
    else:
        o1 = CONE(s, R1=R1, R2=R2, H=vC[12], E=0.0).rotateY(90).translate((-vC[3], 0, 0))
        if vC[11]:
            o3 = CONE(s, R1=vC[8], R2=vC[9], H=vC[12], E=0.0).rotateY(90).translate((-vC[3], 0, 0))
    o2 = CYLINDER(s, R=R3, H=vC[57], O=vC[10]).rotateX(270).translate((0, -vC[57], 0)).rotateZ(vC[14])
    o2a = ((ARC3D2(s, D=R3, D2=R3, R=vC[56], A=90.0 - vC[7])).rotateZ(-vC[7])).translate(vC[58])
    o2b = CYLINDER(s, R=R3, H=vC[59], O=vC[10]).rotateX(270).translate(vC[60])
    if vC[11]:
        o4 = CYLINDER(s, R=vC[10], H=vC[57], O=0.0).rotateX(270).translate((0, -vC[57], 0)).rotateZ(vC[14])
        o4a = ((ARC3D2(s, D=vC[10], D2=vC[10], R=vC[56], A=90.0 - vC[7])).rotateZ(-vC[7])).translate(vC[58])
        o4b = CYLINDER(s, R=vC[10], H=vC[59], O=0.0).rotateX(270).translate(vC[60])
    o1.uniteWith(o2)
    o2.erase()
    o1.uniteWith(o2a)
    o2a.erase()
    o1.uniteWith(o2b)
    o2b.erase()
    if vC[11]:
        o3.uniteWith(o4)
        o4.erase()
        o3.uniteWith(o4a)
        o4a.erase()
        o3.uniteWith(o4b)
        o4b.erase()
        o1.subtractFrom(o3)
        o3.erase()
    s.setPoint(vC[15], vC[18], vC[51])
    s.setPoint(vC[16], vC[19], vC[52])
    s.setPoint(vC[17], vC[20], vC[53])
