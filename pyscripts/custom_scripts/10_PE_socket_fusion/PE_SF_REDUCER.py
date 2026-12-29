# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Reducer", FirstPortEndtypes="SW", TooltipShort=u"PE承插异径直通", TooltipLong=u"PE给水管承插热熔异径直通，大端dn与小端dn1同心变径承插连接。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"大端公称外径dn", TooltipLong=u"大端承口配合管材外径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"小端公称外径dn1", TooltipLong=u"小端承口配合管材外径，必须大于0")
@param(L=LENGTH, TooltipShort=u"管件总长L", TooltipLong=u"异径直通总长度，必须大于0", Ask4Dist=True)
def PE_SF_REDUCER(s, DN=25.0, DN1=20.0, L=37.0, ID="PE_SF_REDUCER", **kw):
    dn = float(DN)
    dn1 = float(DN1)
    length = float(L)
    if dn <= 1.0:
        dn = 25.0
    if dn1 <= 1.0:
        dn1 = 20.0
    if dn1 > dn:
        dn, dn1 = dn1, dn
    if length <= 4.0:
        length = 37.0
    wt1 = max(3.0, dn * 0.13)
    wt2 = max(3.0, dn1 * 0.13)
    r1_in = dn / 2.0
    r1_out = r1_in + wt1
    r2_in = dn1 / 2.0
    r2_out = r2_in + wt2
    l1 = max(2.0, length * 0.42)
    l2 = max(2.0, length * 0.40)
    lt = max(1.5, length - l1 - l2)
    if l1 + l2 + lt > length + 1e-4:
        l1 = length * 0.40
        l2 = length * 0.40
        lt = length - l1 - l2
    x0 = -length / 2.0
    x1 = x0 + l1
    x2 = x1 + lt
    c1 = CYLINDER(s, R=r1_out, H=l1 + 0.1, O=0.0).rotateY(90.0).translate((x0, 0.0, 0.0))
    cone_o = CONE(s, R1=r1_out, R2=r2_out, H=lt + 0.2, E=0.0).rotateY(90.0).translate((x1 - 0.1, 0.0, 0.0))
    c2 = CYLINDER(s, R=r2_out, H=l2 + 0.1, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
    c1.uniteWith(cone_o)
    cone_o.erase()
    c1.uniteWith(c2)
    c2.erase()
    b1 = CYLINDER(s, R=r1_in, H=l1 + 0.2, O=0.0).rotateY(90.0).translate((x0 - 0.1, 0.0, 0.0))
    b_mid = CONE(s, R1=r1_in, R2=r2_in, H=lt + 0.4, E=0.0).rotateY(90.0).translate((x1 - 0.2, 0.0, 0.0))
    b2 = CYLINDER(s, R=r2_in, H=l2 + 0.2, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
    b1.uniteWith(b_mid)
    b_mid.erase()
    b1.uniteWith(b2)
    b2.erase()
    c1.subtractFrom(b1)
    b1.erase()
    c1.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, r1_out), (length / 2.0, 0.0, r1_out))
    s.setLinearDimension("DN", (-length / 2.0, 0.0, -r1_in), (-length / 2.0, 0.0, r1_in))
    s.setLinearDimension("DN1", (length / 2.0, 0.0, -r2_in), (length / 2.0, 0.0, r2_in))
