# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"玻璃钢GRE承插胶结法兰", TooltipLong=u"HG/T 21633-2024图5.5.4与表5.5.4玻璃钢GRE承插胶结法兰，含法兰盘最小厚度T与外径OD_F。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"承插孔公称直径，必须大于0")
@param(T=LENGTH, TooltipShort=u"法兰盘厚度T", TooltipLong=u"承插法兰盘最小厚度，必须大于0", Ask4Dist=True)
@param(OD_F=LENGTH, TooltipShort=u"法兰外径OD_F", TooltipLong=u"法兰盘外径，必须大于DN")
def FRP_GRE_SOCKET_FLANGE(s, DN=25.0, T=30.0, OD_F=115.0, ID="FRP_GRE_SOCKET_FLANGE", **kw):
    dn = float(DN)
    thk = float(T)
    od_f = float(OD_F)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 5.0:
        thk = 30.0
    r_in = dn / 2.0
    r_fl = max(od_f / 2.0, r_in + 22.0)
    r_sock = r_in + max(2.0, min(6.0, dn * 0.02 + 2.0))
    body = CYLINDER(s, R=r_fl, H=thk, O=0.0)
    # Tapered adhesive socket cavity per Fig 5.5.4
    bore = CONE(s, R1=r_in, R2=r_sock, H=thk + 0.4, E=0.0).translate((0.0, 0.0, -0.2))
    body.subtractFrom(bore)
    bore.erase()
    body.setColor(97)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, thk), (0.0, 0.0, 1.0))
    s.setLinearDimension("T", (r_fl, 0.0, 0.0), (r_fl, 0.0, thk))
    s.setLinearDimension("OD_F", (-r_fl, 0.0, thk), (r_fl, 0.0, thk))
    s.setLinearDimension("DN", (-r_in, 0.0, 0.0), (r_in, 0.0, 0.0))
