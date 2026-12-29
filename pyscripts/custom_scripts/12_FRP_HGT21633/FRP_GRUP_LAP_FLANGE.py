# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"玻璃钢GRUP/GRVE活套法兰", TooltipLong=u"HG/T 21633-2024图5.5.1(b)与表5.5.3玻璃钢PN系列活套法兰，含翻边短管高度H、翻边厚度T与活套环外径OD_F。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"短管通孔公称内径，必须大于0")
@param(H=LENGTH, TooltipShort=u"短管高度H", TooltipLong=u"活套法兰总高度，必须大于T", Ask4Dist=True)
@param(T=LENGTH, TooltipShort=u"法兰最小厚度T", TooltipLong=u"翻边或活套盘厚度，必须大于0")
@param(OD_F=LENGTH, TooltipShort=u"法兰外径OD_F", TooltipLong=u"活套法兰环外径，必须大于DN")
def FRP_GRUP_LAP_FLANGE(s, DN=50.0, H=150.0, T=10.0, OD_F=165.0, ID="FRP_GRUP_LAP_FLANGE", **kw):
    dn = float(DN)
    height = float(H)
    thk = float(T)
    od_f = float(OD_F)
    if dn <= 1.0:
        dn = 50.0
    if thk <= 2.0:
        thk = 10.0
    if height <= thk * 2.0 + 10.0:
        height = thk * 2.0 + 40.0
    wt = max(4.0, dn * 0.05 + 3.0)
    r_in = dn / 2.0
    r_pipe = r_in + wt
    r_fl = max(od_f / 2.0, r_pipe + 22.0)
    r_stub = min(r_fl - 12.0, r_pipe + max(10.0, (r_fl - r_pipe) * 0.45))
    t_ring = max(10.0, thk * 1.1)
    stub = CYLINDER(s, R=r_stub, H=thk, O=0.0)
    ring = CYLINDER(s, R=r_fl, H=t_ring, O=r_pipe + 1.0).translate((0.0, 0.0, thk))
    pipe = CYLINDER(s, R=r_pipe, H=height - thk + 0.1, O=0.0).translate((0.0, 0.0, thk - 0.1))
    stub.uniteWith(pipe)
    pipe.erase()
    stub.uniteWith(ring)
    ring.erase()
    bore = CYLINDER(s, R=r_in, H=height + 0.4, O=0.0).translate((0.0, 0.0, -0.2))
    stub.subtractFrom(bore)
    bore.erase()
    stub.setColor(97)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, height), (0.0, 0.0, 1.0))
    s.setLinearDimension("H", (r_fl, 0.0, 0.0), (r_fl, 0.0, height))
    s.setLinearDimension("OD_F", (-r_fl, 0.0, thk + t_ring), (r_fl, 0.0, thk + t_ring))
    s.setLinearDimension("DN", (-r_in, 0.0, height), (r_in, 0.0, height))
