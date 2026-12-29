# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Tee", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE变径三通", TooltipLong=u"钢骨架塑料复合管变径三通，主管大端DN与支管小端DN1，主管总长L，支管中心高H。", LengthUnit="mm", Ports="3")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"主管公称内径DN", TooltipLong=u"大端主管公称通径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"支管公称内径DN1", TooltipLong=u"小端支管公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"主管内径d", TooltipLong=u"主管内径基本尺寸，必须大于0")
@param(WT=LENGTH, TooltipShort=u"主管壁厚e", TooltipLong=u"主管公称壁厚，必须大于0")
@param(OD=LENGTH, TooltipShort=u"主管外径D", TooltipLong=u"主管外径，大于内径")
@param(ID_D1=LENGTH, TooltipShort=u"支管内径d1", TooltipLong=u"支管内径基本尺寸，必须大于0")
@param(WT1=LENGTH, TooltipShort=u"支管壁厚e1", TooltipLong=u"支管公称壁厚，必须大于0")
@param(OD1=LENGTH, TooltipShort=u"支管外径D1", TooltipLong=u"支管外径，大于内径")
@param(L=LENGTH, TooltipShort=u"主管总长L", TooltipLong=u"变径三通主管总长，必须大于0", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"支管中心高H", TooltipLong=u"主管中心至支管端面高度，必须大于0")
def PE_RK_RED_TEE(s, DN=65.0, DN1=50.0, ID_D=65.0, WT=11.0, OD=86.5, ID_D1=50.0, WT1=11.0, OD1=71.5, L=320.0, H=160.0, ID="PE_RK_RED_TEE", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    od = float(OD)
    d1_in = float(ID_D1)
    wt1 = float(WT1)
    od1 = float(OD1)
    length = float(L)
    height = float(H)
    if od <= d_in + 2.0:
        od = d_in + 2.0 * max(wt, 2.0)
    if od1 <= d1_in + 2.0:
        od1 = d1_in + 2.0 * max(wt1, 2.0)
    r_in = d_in / 2.0
    r_out = od / 2.0
    r1_in = d1_in / 2.0
    r1_out = od1 / 2.0
    if length < od * 1.5:
        length = od * 1.5
    if height < r_out + 10.0:
        height = r_out + 10.0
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
    s.setLinearDimension("OD1", (-r1_out, 0.0, height), (r1_out, 0.0, height))
