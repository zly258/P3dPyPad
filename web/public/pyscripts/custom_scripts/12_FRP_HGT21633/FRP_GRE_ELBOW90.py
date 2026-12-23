# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Elbow", FirstPortEndtypes="BV", TooltipShort=u"玻璃钢GRE 90度弯头", TooltipLong=u"HG/T 21633-2024表5.2.5玻璃钢GRE 90度弯头(R等于1.0D)，含最小有效长度L与最小壁厚T。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"GRE弯头公称内径，必须大于0")
@param(L=LENGTH, TooltipShort=u"最小有效长度L", TooltipLong=u"中心到端面最小有效长度，必须大于0")
@param(T=LENGTH, TooltipShort=u"最小壁厚T", TooltipLong=u"弯头最小壁厚，必须大于0")
def FRP_GRE_ELBOW90(s, DN=25.0, L=25.0, T=5.0, ID="FRP_GRE_ELBOW90", **kw):
    dn = float(DN)
    length = float(L)
    thk = float(T)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 0.5:
        thk = 5.0
    r_in = dn / 2.0
    r_out = r_in + thk
    r_bend = max(dn, r_out + 1.0)
    if length < r_bend:
        length = r_bend
    t_len = length - r_bend
    arc_o = ARC3D(s, D=r_out, R=r_bend, A=90.0).rotateZ(-90.0).rotateX(90.0).translate((-r_bend, 0.0, r_bend))
    if t_len > 0.2:
        l1o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).rotateY(90.0).translate((-length, 0.0, 0.0))
        l2o = CYLINDER(s, R=r_out, H=t_len + 0.2, O=0.0).translate((0.0, 0.0, r_bend - 0.2))
        arc_o.uniteWith(l1o)
        l1o.erase()
        arc_o.uniteWith(l2o)
        l2o.erase()
    arc_i = ARC3D(s, D=r_in, R=r_bend, A=90.0).rotateZ(-90.0).rotateX(90.0).translate((-r_bend, 0.0, r_bend))
    c1 = CYLINDER(s, R=r_in, H=t_len + 1.0, O=0.0).rotateY(90.0).translate((-length - 0.5, 0.0, 0.0))
    c2 = CYLINDER(s, R=r_in, H=t_len + 1.0, O=0.0).translate((0.0, 0.0, r_bend - 0.5))
    arc_i.uniteWith(c1)
    c1.erase()
    arc_i.uniteWith(c2)
    c2.erase()
    arc_o.subtractFrom(arc_i)
    arc_i.erase()
    s.setPoint((-length, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, length), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (-length, 0.0, -r_out), (0.0, 0.0, -r_out))
    s.setLinearDimension("DN", (-length, 0.0, -r_in), (-length, 0.0, r_in))
