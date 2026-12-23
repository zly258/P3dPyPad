# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Elbow", FirstPortEndtypes="SW", TooltipShort=u"PE承插90度弯头", TooltipLong=u"PE给水管承插热熔90度等径弯头，中心到端面尺寸H，两端承插连接。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称外径dn", TooltipLong=u"一端承口配合管材外径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"另一端公称外径dn1", TooltipLong=u"另一端承口配合管材外径，必须大于0")
@param(H=LENGTH, TooltipShort=u"中心到端面距离H", TooltipLong=u"90度弯头中心线交点到承口端面距离，必须大于0")
def PE_SF_ELBOW90(s, DN=20.0, DN1=20.0, H=24.0, ID="PE_SF_ELBOW90", **kw):
    dn = float(DN)
    dn1 = float(DN1)
    h = float(H)
    if dn <= 1.0:
        dn = 20.0
    if dn1 <= 1.0:
        dn1 = dn
    wt = max(3.0, dn * 0.13)
    r_in = dn / 2.0
    r_out = r_in + wt
    if h <= r_out + 1.0:
        h = r_out + 2.0
    r_bend = h * 0.68
    if r_bend <= r_out + 0.5:
        r_bend = r_out + 0.5
    if r_bend > h - 1.0:
        r_bend = max(r_out + 0.1, h - 1.0)
    t_len = max(1.0, h - r_bend)
    # Build in XZ plane: Port1 at (-h, 0, 0) dir (-1,0,0), Port2 at (0, 0, h) dir (0,0,1)
    # Bend center at (-r_bend, 0, r_bend): ARC3D in XY from (R,0,0) CCW 90 to (0,R,0), rotateX(90) -> XZ
    # Wait: rotateX(90) maps (x,y,z)->(x,-z,y), so (R,0,0)->(R,0,0) and (0,R,0)->(0,0,R)
    # Better: center at (-r_bend, 0, r_bend) -> arc from (-r_bend, 0, 0) to (0, 0, r_bend):
    # Start in XY at (R,0,0), sweep 90 to (0,R,0), rotateZ(-90) -> (0,-R,0) to (R,0,0), rotateX(90) -> (0,0,-R) to (R,0,0), translate(-r_bend,0,r_bend) -> (-r_bend,0,0) to (0,0,r_bend)!
    arc_o = ARC3D(s, D=r_out, R=r_bend, A=90.0).rotateZ(-90.0).rotateX(90.0).translate((-r_bend, 0.0, r_bend))
    leg1_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(90.0).translate((-h, 0.0, 0.0))
    leg2_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).translate((0.0, 0.0, r_bend - 0.2))
    arc_o.uniteWith(leg1_o)
    leg1_o.erase()
    arc_o.uniteWith(leg2_o)
    leg2_o.erase()
    arc_i = ARC3D(s, D=r_in, R=r_bend, A=90.0).rotateZ(-90.0).rotateX(90.0).translate((-r_bend, 0.0, r_bend))
    leg1_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).rotateY(90.0).translate((-h - 0.1, 0.0, 0.0))
    leg2_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).translate((0.0, 0.0, r_bend - 0.2))
    arc_i.uniteWith(leg1_i)
    leg1_i.erase()
    arc_i.uniteWith(leg2_i)
    leg2_i.erase()
    arc_o.subtractFrom(arc_i)
    arc_i.erase()
    s.setPoint((-h, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, h), (0.0, 0.0, 1.0))
    s.setLinearDimension("H", (-h, 0.0, -r_out), (0.0, 0.0, -r_out))
    s.setLinearDimension("DN", (-h, 0.0, -r_in), (-h, 0.0, r_in))
