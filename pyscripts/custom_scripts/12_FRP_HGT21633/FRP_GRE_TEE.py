# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Tee", FirstPortEndtypes="BV", TooltipShort=u"玻璃钢GRE整体缠绕三通", TooltipLong=u"HG/T 21633-2024图5.3.6与表5.3.6玻璃钢GRE整体缠绕三通，含最小有效长度L、高度H与壁厚T。", LengthUnit="mm", Ports="3")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"GRE三通公称内径，必须大于0")
@param(L=LENGTH, TooltipShort=u"最小有效长度L", TooltipLong=u"主管端到端最小有效长度，必须大于0", Ask4Dist=True)
@param(H=LENGTH, TooltipShort=u"最小有效高度H", TooltipLong=u"主管中心至支管端面最小有效高度，必须大于0")
@param(T=LENGTH, TooltipShort=u"最小厚度T", TooltipLong=u"对应公称压力下的最小壁厚，必须大于0")
def FRP_GRE_TEE(s, DN=25.0, L=125.0, H=62.5, T=5.0, ID="FRP_GRE_TEE", **kw):
    dn = float(DN)
    length = float(L)
    height = float(H)
    thk = float(T)
    if dn <= 1.0:
        dn = 25.0
    if thk <= 1.0:
        thk = 5.0
    r_in = dn / 2.0
    r_out = r_in + thk
    if length < r_out * 2.4:
        length = r_out * 2.4
    if height < r_out + 10.0:
        height = r_out + 10.0
    main_o = CYLINDER(s, R=r_out, H=length, O=0.0).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    br_o = CYLINDER(s, R=r_out, H=height, O=0.0)
    main_o.uniteWith(br_o)
    br_o.erase()
    main_i = CYLINDER(s, R=r_in, H=length + 0.4, O=0.0).rotateY(90.0).translate((-length / 2.0 - 0.2, 0.0, 0.0))
    br_i = CYLINDER(s, R=r_in, H=height + 0.2, O=0.0)
    main_i.uniteWith(br_i)
    br_i.erase()
    main_o.subtractFrom(main_i)
    main_i.erase()
    main_o.setColor(97)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, height), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r_out), (length / 2.0, 0.0, -r_out))
    s.setLinearDimension("H", (r_out, 0.0, 0.0), (r_out, 0.0, height))
    s.setLinearDimension("DN", (-length / 2.0, 0.0, -r_in), (-length / 2.0, 0.0, r_in))
