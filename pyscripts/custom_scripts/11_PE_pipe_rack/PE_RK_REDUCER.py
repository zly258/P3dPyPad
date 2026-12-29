# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Reducer", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE异径管", TooltipLong=u"钢骨架塑料复合管同心异径管（变径直通），大端DN至小端DN1，总长L。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"大端公称内径DN", TooltipLong=u"大端公称通径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"小端公称内径DN1", TooltipLong=u"小端公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"大端内径d1", TooltipLong=u"大端基本内径，必须大于0")
@param(WT=LENGTH, TooltipShort=u"大端壁厚e1", TooltipLong=u"大端壁厚，必须大于0")
@param(OD=LENGTH, TooltipShort=u"大端外径D1", TooltipLong=u"大端外径，大于内径")
@param(ID_D1=LENGTH, TooltipShort=u"小端内径d2", TooltipLong=u"小端基本内径，必须大于0")
@param(WT1=LENGTH, TooltipShort=u"小端壁厚e2", TooltipLong=u"小端壁厚，必须大于0")
@param(OD1=LENGTH, TooltipShort=u"小端外径D2", TooltipLong=u"小端外径，大于内径")
@param(L=LENGTH, TooltipShort=u"总长度L", TooltipLong=u"异径管总长度，必须大于0", Ask4Dist=True)
def PE_RK_REDUCER(s, DN=80.0, DN1=50.0, ID_D=80.0, WT=11.5, OD=102.5, ID_D1=50.0, WT1=11.0, OD1=71.5, L=300.0, ID="PE_RK_REDUCER", **kw):
    d1 = float(ID_D)
    wt1 = float(WT)
    od1 = float(OD)
    d2 = float(ID_D1)
    wt2 = float(WT1)
    od2 = float(OD1)
    length = float(L)
    if od1 <= d1 + 2.0:
        od1 = d1 + 2.0 * max(wt1, 2.0)
    if od2 <= d2 + 2.0:
        od2 = d2 + 2.0 * max(wt2, 2.0)
    r1_in = d1 / 2.0
    r1_out = od1 / 2.0
    r2_in = d2 / 2.0
    r2_out = od2 / 2.0
    if length < 20.0:
        length = 300.0
    l_end = min(length * 0.30, max(25.0, length * 0.25))
    l_cone = max(10.0, length - 2.0 * l_end)
    x0 = -length / 2.0
    x1 = x0 + l_end
    x2 = x1 + l_cone
    c1 = CYLINDER(s, R=r1_out, H=l_end + 0.1, O=0.0).rotateY(90.0).translate((x0, 0.0, 0.0))
    co = CONE(s, R1=r1_out, R2=r2_out, H=l_cone + 0.2, E=0.0).rotateY(90.0).translate((x1 - 0.1, 0.0, 0.0))
    c2 = CYLINDER(s, R=r2_out, H=l_end + 0.1, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
    c1.uniteWith(co)
    co.erase()
    c1.uniteWith(c2)
    c2.erase()
    b1 = CYLINDER(s, R=r1_in, H=l_end + 0.2, O=0.0).rotateY(90.0).translate((x0 - 0.1, 0.0, 0.0))
    bi = CONE(s, R1=r1_in, R2=r2_in, H=l_cone + 0.4, E=0.0).rotateY(90.0).translate((x1 - 0.2, 0.0, 0.0))
    b2 = CYLINDER(s, R=r2_in, H=l_end + 0.2, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
    b1.uniteWith(bi)
    bi.erase()
    b1.uniteWith(b2)
    b2.erase()
    c1.subtractFrom(b1)
    b1.erase()
    c1.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, r1_out), (length / 2.0, 0.0, r1_out))
    s.setLinearDimension("OD", (-length / 2.0, 0.0, -r1_out), (-length / 2.0, 0.0, r1_out))
    s.setLinearDimension("OD1", (length / 2.0, 0.0, -r2_out), (length / 2.0, 0.0, r2_out))
