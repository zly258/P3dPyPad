# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Coupling", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE带骨架电熔套筒", TooltipLong=u"钢骨架塑料复合管用短骨架电熔套筒，熔区内孔d、壁厚e、长度L，含加强外环与接线柱。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称内径DN", TooltipLong=u"公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"熔区内孔d", TooltipLong=u"电熔套筒熔区内孔基本尺寸，必须大于0")
@param(WT=LENGTH, TooltipShort=u"壁厚e", TooltipLong=u"套筒壁厚基本尺寸，必须大于0")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"套筒总长度，必须大于0", Ask4Dist=True)
def PE_RK_EF_COUPLING_SKELETON(s, DN=50.0, ID_D=70.5, WT=16.0, L=148.0, ID="PE_RK_EF_COUPLING_SKELETON", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    length = float(L)
    if d_in <= 2.0:
        d_in = 70.5
    if wt <= 1.0:
        wt = 16.0
    if length <= 10.0:
        length = 148.0
    r_in = d_in / 2.0
    r_out = r_in + wt
    rib_w = max(8.0, length * 0.08)
    body = CYLINDER(s, R=r_out, H=length, O=r_in).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    rib = CYLINDER(s, R=r_out + max(2.0, wt * 0.15), H=rib_w, O=r_in).rotateY(90.0).translate((-rib_w / 2.0, 0.0, 0.0))
    body.uniteWith(rib)
    rib.erase()
    pin_r = max(4.5, min(9.0, wt * 0.45))
    pin_h = max(10.0, wt * 0.8)
    pin_x = length * 0.32
    p1 = CYLINDER(s, R=pin_r, H=pin_h, O=0.0).translate((-pin_x, 0.0, r_out - 2.0))
    p2 = CYLINDER(s, R=pin_r, H=pin_h, O=0.0).translate((pin_x, 0.0, r_out - 2.0))
    body.uniteWith(p1)
    p1.erase()
    body.uniteWith(p2)
    p2.erase()
    body.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r_out), (length / 2.0, 0.0, -r_out))
    s.setLinearDimension("ID_D", (length / 2.0, 0.0, -r_in), (length / 2.0, 0.0, r_in))
