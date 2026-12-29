# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Coupling", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE纯塑电熔套筒", TooltipLong=u"钢骨架塑料复合管用纯塑电熔套筒，熔区内孔d、壁厚e、总长L，含顶部接线柱。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称内径DN", TooltipLong=u"公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"熔区内孔d", TooltipLong=u"电熔套筒内孔基本尺寸，必须大于0")
@param(WT=LENGTH, TooltipShort=u"壁厚e", TooltipLong=u"电熔套筒基本壁厚，必须大于0")
@param(L=LENGTH, TooltipShort=u"总长度L", TooltipLong=u"电熔套筒长度，必须大于0", Ask4Dist=True)
def PE_RK_EF_COUPLING_PLASTIC(s, DN=50.0, ID_D=70.5, WT=15.0, L=148.0, ID="PE_RK_EF_COUPLING_PLASTIC", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    length = float(L)
    if d_in <= 2.0:
        d_in = 70.5
    if wt <= 1.0:
        wt = 15.0
    if length <= 10.0:
        length = 148.0
    r_in = d_in / 2.0
    r_out = r_in + wt
    body = CYLINDER(s, R=r_out, H=length, O=r_in).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    pin_r = max(4.0, min(8.0, wt * 0.45))
    pin_h = max(8.0, wt * 0.8)
    pin_x = length * 0.30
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
