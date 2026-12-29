# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Reducer", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE变径与抢修电熔套筒", TooltipLong=u"钢骨架塑料复合管变径电熔及抢修电熔套筒，两端熔区内孔ID1与ID2，总长L。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(ID1=LENGTH, TooltipShort=u"大端内孔d1", TooltipLong=u"大端熔区内孔尺寸，必须大于0")
@param(WT1=LENGTH, TooltipShort=u"大端壁厚e1", TooltipLong=u"大端壁厚，必须大于0")
@param(ID2=LENGTH, TooltipShort=u"小端内孔d2", TooltipLong=u"小端熔区内孔尺寸，必须大于0")
@param(WT2=LENGTH, TooltipShort=u"小端壁厚e2", TooltipLong=u"小端壁厚，必须大于0")
@param(L=LENGTH, TooltipShort=u"总长度L", TooltipLong=u"电熔套筒总长，必须大于0", Ask4Dist=True)
def PE_RK_EF_RED_COUPLING(s, ID1=86.0, WT1=15.5, ID2=70.5, WT2=15.0, L=148.0, ID="PE_RK_EF_RED_COUPLING", **kw):
    d1 = float(ID1)
    wt1 = float(WT1)
    d2 = float(ID2)
    wt2 = float(WT2)
    length = float(L)
    if d1 < d2:
        d1, d2 = d2, d1
        wt1, wt2 = wt2, wt1
    r1_in = d1 / 2.0
    r1_out = r1_in + max(wt1, 2.0)
    r2_in = d2 / 2.0
    r2_out = r2_in + max(wt2, 2.0)
    l1 = length * 0.45
    l2 = length * 0.45
    lt = max(4.0, length - l1 - l2)
    x0 = -length / 2.0
    x1 = x0 + l1
    x2 = x1 + lt
    c1 = CYLINDER(s, R=r1_out, H=l1 + 0.1, O=0.0).rotateY(90.0).translate((x0, 0.0, 0.0))
    co = CONE(s, R1=r1_out, R2=r2_out, H=lt + 0.2, E=0.0).rotateY(90.0).translate((x1 - 0.1, 0.0, 0.0))
    c2 = CYLINDER(s, R=r2_out, H=l2 + 0.1, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
    c1.uniteWith(co)
    co.erase()
    c1.uniteWith(c2)
    c2.erase()
    b1 = CYLINDER(s, R=r1_in, H=l1 + 0.2, O=0.0).rotateY(90.0).translate((x0 - 0.1, 0.0, 0.0))
    bi = CONE(s, R1=r1_in, R2=r2_in, H=lt + 0.4, E=0.0).rotateY(90.0).translate((x1 - 0.2, 0.0, 0.0))
    b2 = CYLINDER(s, R=r2_in, H=l2 + 0.2, O=0.0).rotateY(90.0).translate((x2 - 0.1, 0.0, 0.0))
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
    s.setLinearDimension("ID1", (-length / 2.0, 0.0, -r1_in), (-length / 2.0, 0.0, r1_in))
    s.setLinearDimension("ID2", (length / 2.0, 0.0, -r2_in), (length / 2.0, 0.0, r2_in))
