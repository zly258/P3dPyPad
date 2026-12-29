# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"PE承插法兰头", TooltipLong=u"PE给水管承插热熔法兰头，含法兰止口盘与承插颈部，总高L，承口深度H。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称外径dn", TooltipLong=u"承口配合管材公称外径，必须大于0")
@param(L=LENGTH, TooltipShort=u"法兰头总高L", TooltipLong=u"承插法兰头端面到承口端总高度，必须大于0", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"承口深度H", TooltipLong=u"承插端深度尺寸，必须大于0且小于L")
def PE_SF_FLANGE(s, DN=50.0, L=30.0, H=20.0, ID="PE_SF_FLANGE", **kw):
    dn = float(DN)
    length = float(L)
    h_sock = float(H)
    if dn <= 1.0:
        dn = 50.0
    if length <= 4.0:
        length = 30.0
    if h_sock <= 2.0:
        h_sock = length * 0.6
    if h_sock >= length - 2.0:
        h_sock = length - 2.0
    wt = max(4.0, dn * 0.13)
    r_in = dn / 2.0
    r_neck = r_in + wt
    r_bore = max(2.0, r_in - max(3.0, dn * 0.09))
    r_fl = r_neck + max(12.0, dn * 0.22)
    t_fl = max(4.0, length - h_sock)
    disc = CYLINDER(s, R=r_fl, H=t_fl, O=r_bore)
    neck = CYLINDER(s, R=r_neck, H=h_sock + 0.1, O=r_in).translate((0.0, 0.0, t_fl - 0.1))
    disc.uniteWith(neck)
    neck.erase()
    disc.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, length), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (r_fl, 0.0, 0.0), (r_fl, 0.0, length))
    s.setLinearDimension("H", (r_neck, 0.0, t_fl), (r_neck, 0.0, length))
    s.setLinearDimension("DN", (-r_in, 0.0, length), (r_in, 0.0, length))
