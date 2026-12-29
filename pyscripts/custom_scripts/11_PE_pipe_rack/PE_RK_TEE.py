# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Tee", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE等径三通", TooltipLong=u"钢骨架塑料复合管等径三通，主管总长L，支管中心高H，三端电熔或法兰连接。", LengthUnit="mm", Ports="3")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称内径DN", TooltipLong=u"公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"内径d", TooltipLong=u"管件基本内径，必须大于0")
@param(WT=LENGTH, TooltipShort=u"壁厚e", TooltipLong=u"管件基本壁厚，必须大于0")
@param(OD=LENGTH, TooltipShort=u"外径D", TooltipLong=u"管件外径，大于内径")
@param(L=LENGTH, TooltipShort=u"主管总长L", TooltipLong=u"等径三通主管总长，必须大于0", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"支管高度H", TooltipLong=u"主管中心至支管端面高度，必须大于0")
def PE_RK_TEE(s, DN=50.0, ID_D=50.0, WT=11.0, OD=71.5, L=300.0, H=150.0, ID="PE_RK_TEE", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    od = float(OD)
    length = float(L)
    height = float(H)
    if d_in <= 1.0:
        d_in = 50.0
    if wt <= 1.0:
        wt = 11.0
    if od <= d_in + 2.0:
        od = d_in + 2.0 * wt
    r_in = d_in / 2.0
    r_out = od / 2.0
    if length < od * 1.6:
        length = od * 1.6
    if height < r_out + 10.0:
        height = r_out + 10.0
    main_o = CYLINDER(s, R=r_out, H=length, O=0.0).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    br_o = CYLINDER(s, R=r_out, H=height, O=0.0)
    main_o.uniteWith(br_o)
    br_o.erase()
    main_i = CYLINDER(s, R=r_in, H=length + 0.2, O=0.0).rotateY(90.0).translate((-length / 2.0 - 0.1, 0.0, 0.0))
    br_i = CYLINDER(s, R=r_in, H=height + 0.1, O=0.0)
    main_i.uniteWith(br_i)
    br_i.erase()
    main_o.subtractFrom(main_i)
    main_i.erase()
    main_o.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, height), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r_out), (length / 2.0, 0.0, -r_out))
    s.setLinearDimension("H", (r_out, 0.0, 0.0), (r_out, 0.0, height))
    s.setLinearDimension("OD", (-length / 2.0, 0.0, -r_out), (-length / 2.0, 0.0, r_out))
