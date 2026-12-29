# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Elbow", FirstPortEndtypes="BV", TooltipShort=u"玻璃钢GRUP/GRVE 45度弯头", TooltipLong=u"HG/T 21633-2024图5.2.1与表5.2.4玻璃钢GRUP与GRVE 45度弯头，含曲率半径R与最小壁厚T。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"玻璃钢弯头公称内径，必须大于0")
@param(R=LENGTH, TooltipShort=u"曲率半径R", TooltipLong=u"弯头中心线曲率半径，必须大于管外半径", Ask4Dist=True)
@param(T=LENGTH, TooltipShort=u"最小壁厚T", TooltipLong=u"对应公称压力下的最小壁厚，必须大于0")
def FRP_GRUP_ELBOW45(s, DN=25.0, R=37.5, T=3.5, ID="FRP_GRUP_ELBOW45", **kw):
    dn = float(DN)
    r_bend = float(R)
    thk = float(T)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 0.5:
        thk = 3.5
    r_in = dn / 2.0
    r_out = r_in + thk
    if r_bend <= r_out + 1.0:
        r_bend = r_out + 1.0
    tan225 = tan(radians(22.5))
    t_arc = r_bend * tan225
    c45 = cos(radians(45.0))
    s45 = sin(radians(45.0))
    p2x = t_arc * c45
    p2z = t_arc * s45
    arc_o = ARC3D(s, D=r_out, R=r_bend, A=45.0).rotateZ(180.0).rotateX(-90.0)
    arc_i = ARC3D(s, D=r_in, R=r_bend, A=45.0).rotateZ(180.0).rotateX(-90.0)
    cap1 = CYLINDER(s, R=r_in, H=1.0, O=0.0).rotateY(90.0).translate((-t_arc - 0.5, 0.0, 0.0))
    cap2 = CYLINDER(s, R=r_in, H=1.0, O=0.0).rotateY(45.0).translate((p2x - 0.5 * c45, 0.0, p2z - 0.5 * s45))
    arc_i.uniteWith(cap1)
    cap1.erase()
    arc_i.uniteWith(cap2)
    cap2.erase()
    arc_o.subtractFrom(arc_i)
    arc_i.erase()
    arc_o.setColor(97)
    s.setPoint((-t_arc, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((p2x, 0.0, p2z), (c45, 0.0, s45))
    s.setLinearDimension("R", (-t_arc, 0.0, 0.0), (-t_arc, 0.0, r_bend))
    s.setLinearDimension("DN", (-t_arc, 0.0, -r_in), (-t_arc, 0.0, r_in))
