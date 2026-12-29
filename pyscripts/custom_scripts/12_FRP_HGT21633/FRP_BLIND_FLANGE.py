# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"玻璃钢平面盲法兰", TooltipLong=u"HG/T 21633-2024图5.5.5与表5.5.5玻璃钢GRUP、GRVE与GRE平面盲法兰，含最小厚度T、外径OD_F与均布螺栓孔。", LengthUnit="mm", Ports="1")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"配对管道公称直径，必须大于0")
@param(T=LENGTH, TooltipShort=u"盲法兰厚度T", TooltipLong=u"平面盲法兰最小厚度，必须大于0")
@param(OD_F=LENGTH, TooltipShort=u"法兰外径OD_F", TooltipLong=u"平面盲法兰外径，必须大于DN", Ask4Dist=True)
def FRP_BLIND_FLANGE(s, DN=25.0, T=25.0, OD_F=115.0, ID="FRP_BLIND_FLANGE", **kw):
    dn = float(DN)
    thk = float(T)
    od_f = float(OD_F)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 2.0:
        thk = 25.0
    r_fl = max(od_f / 2.0, dn / 2.0 + 20.0)
    disc = CYLINDER(s, R=r_fl, H=thk, O=0.0)
    n_bolt = 4 if dn <= 65.0 else (8 if dn <= 150.0 else (12 if dn <= 300.0 else (16 if dn <= 600.0 else 20)))
    r_bc = r_fl - max(14.0, (r_fl - dn / 2.0) * 0.42)
    r_hole = max(5.0, min(18.0, (r_fl - r_bc) * 0.42))
    if r_bc > dn / 2.0 * 0.6 and r_bc + r_hole < r_fl - 2.0:
        holes = CYLINDER(s, R=r_hole, H=thk + 0.4, O=0.0).translate((r_bc, 0.0, -0.2))
        for i in range(1, n_bolt):
            ang = 2.0 * pi * float(i) / float(n_bolt)
            h = CYLINDER(s, R=r_hole, H=thk + 0.4, O=0.0).translate((r_bc * cos(ang), r_bc * sin(ang), -0.2))
            holes.uniteWith(h)
            h.erase()
        disc.subtractFrom(holes)
        holes.erase()
    disc.setColor(97)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension("OD_F", (-r_fl, 0.0, thk), (r_fl, 0.0, thk))
    s.setLinearDimension("T", (r_fl, 0.0, 0.0), (r_fl, 0.0, thk))
