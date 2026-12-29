# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"玻璃钢GRUP/GRVE整体法兰", TooltipLong=u"HG/T 21633-2024图5.5.1(a)与表5.5.2-1玻璃钢PN系列整体法兰，含法兰短管高度H、法兰盘厚度T与外径OD_F。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"法兰通孔公称内径，必须大于0")
@param(H=LENGTH, TooltipShort=u"短管高度H", TooltipLong=u"法兰面至短管端总高，必须大于T", Ask4Dist=True)
@param(T=LENGTH, TooltipShort=u"法兰盘厚度T", TooltipLong=u"法兰盘最小厚度，必须大于0")
@param(OD_F=LENGTH, TooltipShort=u"法兰外径OD_F", TooltipLong=u"按HG/T 20592配对的法兰盘外径，必须大于DN")
def FRP_GRUP_FLANGE_PN(s, DN=25.0, H=150.0, T=14.0, OD_F=115.0, ID="FRP_GRUP_FLANGE_PN", **kw):
    dn = float(DN)
    height = float(H)
    thk = float(T)
    od_f = float(OD_F)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 2.0:
        thk = 14.0
    if height <= thk + 10.0:
        height = thk + 50.0
    wt = max(4.0, min(thk * 0.45, dn * 0.06 + 3.0))
    r_in = dn / 2.0
    r_pipe = r_in + wt
    r_fl = max(od_f / 2.0, r_pipe + 20.0)
    r_hub = min(r_fl - 8.0, r_pipe + max(6.0, wt * 0.9))
    h_hub = min(height - thk - 2.0, max(10.0, thk * 1.1))
    disc = CYLINDER(s, R=r_fl, H=thk, O=0.0)
    hub = CONE(s, R1=r_hub, R2=r_pipe, H=h_hub + 0.1, E=0.0).translate((0.0, 0.0, thk - 0.1))
    pipe = CYLINDER(s, R=r_pipe, H=height - thk + 0.1, O=0.0).translate((0.0, 0.0, thk - 0.1))
    disc.uniteWith(hub)
    hub.erase()
    disc.uniteWith(pipe)
    pipe.erase()
    bore = CYLINDER(s, R=r_in, H=height + 0.4, O=0.0).translate((0.0, 0.0, -0.2))
    disc.subtractFrom(bore)
    bore.erase()
    disc.setColor(97)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, height), (0.0, 0.0, 1.0))
    s.setLinearDimension("H", (r_fl, 0.0, 0.0), (r_fl, 0.0, height))
    s.setLinearDimension("OD_F", (-r_fl, 0.0, 0.0), (r_fl, 0.0, 0.0))
    s.setLinearDimension("DN", (-r_in, 0.0, height), (r_in, 0.0, height))
