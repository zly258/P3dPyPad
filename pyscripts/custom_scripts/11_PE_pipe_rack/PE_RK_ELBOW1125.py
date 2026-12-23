# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Elbow", FirstPortEndtypes="EF", TooltipShort=u"管骨架PE 11.25度弯头", TooltipLong=u"钢骨架塑料复合管11.25度弯头，中心至端面轴向长度L1。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称内径DN", TooltipLong=u"公称通径，必须大于0")
@param(ID_D=LENGTH, TooltipShort=u"内径d", TooltipLong=u"弯头内径基本尺寸，必须大于0")
@param(WT=LENGTH, TooltipShort=u"壁厚e", TooltipLong=u"弯头公称壁厚，必须大于0")
@param(OD=LENGTH, TooltipShort=u"外径D", TooltipLong=u"弯头外径，大于内径")
@param(L1=LENGTH, TooltipShort=u"轴向长度L1", TooltipLong=u"弯头中心线交点至端面长度，必须大于0")
def PE_RK_ELBOW1125(s, DN=400.0, ID_D=394.0, WT=18.0, OD=430.0, L1=340.0, ID="PE_RK_ELBOW1125", **kw):
    d_in = float(ID_D)
    wt = float(WT)
    od = float(OD)
    l1 = float(L1)
    ang = 11.25
    if d_in <= 1.0:
        d_in = 394.0
    if wt <= 1.0:
        wt = 18.0
    if od <= d_in + 2.0:
        od = d_in + 2.0 * wt
    r_in = d_in / 2.0
    r_out = od / 2.0
    tan_h = tan(radians(ang / 2.0))
    r_bend = max(r_out + 2.0, (l1 * 0.55) / tan_h)
    t_arc = r_bend * tan_h
    if t_arc > l1 - 2.0:
        r_bend = max(r_out + 0.5, (l1 - 2.0) / tan_h)
        t_arc = r_bend * tan_h
        if t_arc >= l1 - 0.5:
            l1 = t_arc + 2.0
    t_len = max(1.0, l1 - t_arc)
    ca = cos(radians(ang))
    sa = sin(radians(ang))
    p2x = l1 * ca
    p2z = l1 * sa
    e2x = -t_arc + r_bend * sa
    e2z = r_bend * (1.0 - ca)
    arc_o = ARC3D(s, D=r_out, R=r_bend, A=ang).rotateZ(-90.0).rotateX(90.0).translate((-t_arc, 0.0, r_bend))
    leg1_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(90.0).translate((-l1, 0.0, 0.0))
    leg2_o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(90.0 - ang).translate((e2x - 0.2 * ca, 0.0, e2z - 0.2 * sa))
    arc_o.uniteWith(leg1_o)
    leg1_o.erase()
    arc_o.uniteWith(leg2_o)
    leg2_o.erase()
    arc_i = ARC3D(s, D=r_in, R=r_bend, A=ang).rotateZ(-90.0).rotateX(90.0).translate((-t_arc, 0.0, r_bend))
    leg1_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).rotateY(90.0).translate((-l1 - 0.1, 0.0, 0.0))
    leg2_i = CYLINDER(s, R=r_in, H=t_len + 0.3, O=0.0).rotateY(90.0 - ang).translate((e2x - 0.15 * ca, 0.0, e2z - 0.15 * sa))
    arc_i.uniteWith(leg1_i)
    leg1_i.erase()
    arc_i.uniteWith(leg2_i)
    leg2_i.erase()
    arc_o.subtractFrom(arc_i)
    arc_i.erase()
    s.setPoint((-l1, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((p2x, 0.0, p2z), (ca, 0.0, sa))
    s.setLinearDimension("L1", (-l1, 0.0, -r_out), (0.0, 0.0, -r_out))
    s.setLinearDimension("OD", (-l1, 0.0, -r_out), (-l1, 0.0, r_out))
