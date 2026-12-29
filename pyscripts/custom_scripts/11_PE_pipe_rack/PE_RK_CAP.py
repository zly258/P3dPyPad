# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Cap", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE管帽", TooltipLong=u"钢骨架塑料复合管封堵管帽，规格覆盖DN100至DN300，平口端电熔连接。", LengthUnit="mm", Ports="1")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称内径DN", TooltipLong=u"管帽公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"内径d", TooltipLong=u"管帽内径，必须大于0")
@param(WT=LENGTH, TooltipShort=u"壁厚e", TooltipLong=u"管帽壁厚，必须大于0")
@param(OD=LENGTH, TooltipShort=u"外径D", TooltipLong=u"管帽外径，大于内径")
@param(L=LENGTH, TooltipShort=u"管帽总长L", TooltipLong=u"管帽端面至盲板顶面总长，必须大于WT", Ask4Dist=True)
def PE_RK_CAP(s, DN=100.0, ID_D=100.0, WT=11.5, OD=122.5, L=160.0, ID="PE_RK_CAP", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    od = float(OD)
    length = float(L)
    if od <= d_in + 2.0:
        od = d_in + 2.0 * max(wt, 2.0)
    r_in = d_in / 2.0
    r_out = od / 2.0
    end_t = max(wt * 1.4, 14.0)
    if length <= end_t + 10.0:
        length = end_t + 40.0
    body = CYLINDER(s, R=r_out, H=length, O=0.0)
    cav = CYLINDER(s, R=r_in, H=length - end_t + 0.1, O=0.0).translate((0.0, 0.0, -0.1))
    body.subtractFrom(cav)
    cav.erase()
    body.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension("L", (r_out, 0.0, 0.0), (r_out, 0.0, length))
    s.setLinearDimension("OD", (-r_out, 0.0, length), (r_out, 0.0, length))
