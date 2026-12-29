# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Tee", FirstPortEndtypes="SW", TooltipShort=u"PE承插异径三通", TooltipLong=u"PE给水管承插热熔异径三通，主管公称外径dn，支管公称外径dn1，主管长L，支管中心高H。", LengthUnit="mm", Ports="3")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"主管公称外径dn", TooltipLong=u"主管承口配合管材外径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"支管公称外径dn1", TooltipLong=u"支管承口配合管材外径，必须大于0")
@param(L=LENGTH, TooltipShort=u"主管总长L", TooltipLong=u"异径三通主管总长度，必须大于0", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"支管中心高H", TooltipLong=u"主管中心至支管端面高度，必须大于0")
def PE_SF_RED_TEE(s, DN=25.0, DN1=20.0, L=60.0, H=34.0, ID="PE_SF_RED_TEE", **kw):
    dn = float(DN)
    dn1 = float(DN1)
    length = float(L)
    height = float(H)
    if dn <= 1.0:
        dn = 25.0
    if dn1 <= 1.0:
        dn1 = 20.0
    if dn1 > dn:
        dn1 = dn
    wt = max(3.0, dn * 0.13)
    wt1 = max(3.0, dn1 * 0.13)
    r_in = dn / 2.0
    r_out = r_in + wt
    r1_in = dn1 / 2.0
    r1_out = r1_in + wt1
    if length < r_out * 2.2:
        length = r_out * 2.2
    if height < r_out + 2.0:
        height = r_out + 2.0
    main_o = CYLINDER(s, R=r_out, H=length, O=0.0).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    br_o = CYLINDER(s, R=r1_out, H=height, O=0.0)
    main_o.uniteWith(br_o)
    br_o.erase()
    main_i = CYLINDER(s, R=r_in, H=length + 0.2, O=0.0).rotateY(90.0).translate((-length / 2.0 - 0.1, 0.0, 0.0))
    br_i = CYLINDER(s, R=r1_in, H=height + 0.1, O=0.0)
    main_i.uniteWith(br_i)
    br_i.erase()
    main_o.subtractFrom(main_i)
    main_i.erase()
    main_o.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, height), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r_out), (length / 2.0, 0.0, -r_out))
    s.setLinearDimension("H", (r1_out, 0.0, 0.0), (r1_out, 0.0, height))
    s.setLinearDimension("DN1", (-r1_in, 0.0, height), (r1_in, 0.0, height))
