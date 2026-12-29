# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Coupling", FirstPortEndtypes="SW", TooltipShort=u"PE承插等径直通", TooltipLong=u"PE给水管承插热熔等径直通，两端承口插接，壁厚按承插热熔标准自适应。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称外径dn", TooltipLong=u"承口配合管材公称外径，必须大于0")
@param(L=LENGTH, TooltipShort=u"管件总长L", TooltipLong=u"承插等径直通总长度，必须大于0", Ask4Dist=True)
def PE_SF_COUPLING(s, DN=20.0, L=22.0, ID="PE_SF_COUPLING", **kw):
    dn = float(DN)
    if dn <= 1.0:
        dn = 20.0
    length = float(L)
    if length <= 2.0:
        length = 22.0
    wt = max(3.0, dn * 0.13)
    r_in = dn / 2.0
    r_out = r_in + wt
    r_bore = max(1.0, r_in - max(1.8, dn * 0.08))
    stop_h = max(2.0, min(length * 0.14, 6.0))
    body = CYLINDER(s, R=r_out, H=length, O=r_in).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    stop = CYLINDER(s, R=r_in + 0.2, H=stop_h, O=0.0).rotateY(90.0).translate((-stop_h / 2.0, 0.0, 0.0))
    stop_bore = CYLINDER(s, R=r_bore, H=stop_h + 2.0, O=0.0).rotateY(90.0).translate((-stop_h / 2.0 - 1.0, 0.0, 0.0))
    stop.subtractFrom(stop_bore)
    stop_bore.erase()
    body.uniteWith(stop)
    stop.erase()
    body.setColor(252)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, r_out), (length / 2.0, 0.0, r_out))
    s.setLinearDimension("DN", (length / 2.0, 0.0, -r_in), (length / 2.0, 0.0, r_in))
