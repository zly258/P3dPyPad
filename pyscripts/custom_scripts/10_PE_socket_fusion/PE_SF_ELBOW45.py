# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Elbow", FirstPortEndtypes="SW", TooltipShort=u"PE承插45度弯头", TooltipLong=u"PE给水管承插热熔45度等径弯头，中心到端面尺寸H，两端承插连接。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称外径dn", TooltipLong=u"一端承口配合管材外径，必须大于0")
@param(DN1=LENGTH, TooltipShort=u"另一端公称外径dn1", TooltipLong=u"另一端承口配合管材外径，必须大于0")
@param(H=LENGTH, TooltipShort=u"中心到端面距离H", TooltipLong=u"45度弯头中心线交点至承口端面距离，必须大于0")
def PE_SF_ELBOW45(s, DN=20.0, DN1=20.0, H=22.0, ID="PE_SF_ELBOW45", **kw):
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
    tan225 = tan(radians(22.5))
    min_h = (r_out + 1.0) * tan225 + 3.0
    if h < min_h:
        h = min_h
    r_bend = (h * 0.65) / tan225
    if r_bend <= r_out + 0.5:
        r_bend = r_out + 0.5
    t_arc = r_bend * tan225
    if t_arc > h - 1.0:
        r_bend = max(r_out + 0.2, (h - 1.0) / tan225)
        t_arc = r_bend * tan225
    t_len = max(1.0, h - t_arc)
    # In XZ plane: origin at intersection of two port axes.
    # Port1 at (-h, 0, 0) dir (-1, 0, 0). Port2 at (h*cos45, 0, h*sin45) dir (cos45, 0, sin45).
    # Arc center at (-t_arc, 0, r_bend). Start at (-t_arc, 0, 0) dir (+1,0,0), sweep 45 deg upward to (-t_arc + r_bend*sin45, 0, r_bend*(1-cos45)).
    # ARC3D in XY: (R,0,0)->(R*cos45, R*sin45, 0), rotateZ(-90) -> (0,-R,0)->(R*sin45, -R*cos45, 0),
    # rotateX(90) -> (0,0,-R)->(R*sin45, 0, -R*cos45), translate(-t_arc, 0, r_bend) -> (-t_arc,0,0) to (-t_arc+R*sin45, 0, R*(1-cos45))!
    c45 = cos(radians(45.0))
    s45 = sin(radians(45.0))
    p2x = h * c45
    p2z = h * s45
    e2x = -t_arc + r_bend * s45
    e2z = r_bend * (1.0 - c45)
    arc_o = ARC3D(s, D=r_out, R=r_bend, A=45.0).rotateZ(-90.0).rotateX(90.0).translate((-t_arc, 0.0, r_bend))
    leg1_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(90.0).translate((-h, 0.0, 0.0))
    leg2_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(45.0).translate((e2x - 0.2 * c45, 0.0, e2z - 0.2 * s45))
    arc_o.uniteWith(leg1_o)
    leg1_o.erase()
    arc_o.uniteWith(leg2_o)
    leg2_o.erase()
    arc_i = ARC3D(s, D=r_in, R=r_bend, A=45.0).rotateZ(-90.0).rotateX(90.0).translate((-t_arc, 0.0, r_bend))
    leg1_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).rotateY(90.0).translate((-h - 0.1, 0.0, 0.0))
    leg2_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).rotateY(45.0).translate((e2x - 0.15 * c45, 0.0, e2z - 0.15 * s45))
    arc_i.uniteWith(leg1_i)
    leg1_i.erase()
    arc_i.uniteWith(leg2_i)
    leg2_i.erase()
    arc_o.subtractFrom(arc_i)
    arc_i.erase()
    s.setPoint((-h, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((p2x, 0.0, p2z), (c45, 0.0, s45))
    s.setLinearDimension("H", (-h, 0.0, -r_out), (0.0, 0.0, -r_out))
    s.setLinearDimension("DN", (-h, 0.0, -r_in), (-h, 0.0, r_in))
