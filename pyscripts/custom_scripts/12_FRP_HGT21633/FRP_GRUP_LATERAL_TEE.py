# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Tee", FirstPortEndtypes="BV", TooltipShort=u"玻璃钢GRUP/GRVE开孔45度斜三通", TooltipLong=u"HG/T 21633-2024图5.3.4与表5.3.4-2玻璃钢GRUP与GRVE开孔45度斜三通，含补强厚度T与宽度L1。", LengthUnit="mm", Ports="3")
@group("MainDimensions")
@param(DN=LENGTH, TooltipShort=u"公称直径DN", TooltipLong=u"主管与支管公称内径，必须大于0")
@param(H=LENGTH, TooltipShort=u"支管长度H", TooltipLong=u"交点沿45度支管轴线至支管端面长度，必须大于0")
@param(L=LENGTH, TooltipShort=u"结构长度L", TooltipLong=u"斜三通主管总长，必须大于0", Ask4Dist=True)
@param(T=LENGTH, TooltipShort=u"补强最小厚度t", TooltipLong=u"交界处补强最小厚度，必须大于0")
@param(L1=LENGTH, TooltipShort=u"补强最小宽度L1", TooltipLong=u"补强层延伸最小宽度，必须大于0")
def FRP_GRUP_LATERAL_TEE(s, DN=25.0, H=150.0, L=250.0, T=3.5, L1=50.0, ID="FRP_GRUP_LATERAL_TEE", **kw):
    dn = float(DN)
    height = float(H)
    length = float(L)
    t_rein = float(T)
    l1 = float(L1)
    if dn <= 1.0:
        dn = 25.0
    if t_rein <= 1.0:
        t_rein = 3.5
    wt = max(3.0, t_rein * 0.75)
    r_in = dn / 2.0
    r_out = r_in + wt
    r_rein = r_out + t_rein * 0.6
    if length < dn * 1.8 + 40.0:
        length = dn * 1.8 + 40.0
    if height < dn * 1.4 + 30.0:
        height = dn * 1.4 + 30.0
    c45 = cos(radians(45.0))
    s45 = sin(radians(45.0))
    saddle_l = min(length * 0.75, dn * 1.4 + l1)
    saddle_h = min(height * 0.75, r_out * 1.5 + l1)
    main_o = CYLINDER(s, R=r_out, H=length, O=0.0).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    br_o = CYLINDER(s, R=r_out, H=height, O=0.0).rotateY(45.0)
    sad_m = CYLINDER(s, R=r_rein, H=saddle_l, O=0.0).rotateY(90.0).translate((-saddle_l / 2.0, 0.0, 0.0))
    sad_b = CYLINDER(s, R=r_rein, H=saddle_h, O=0.0).rotateY(45.0)
    main_o.uniteWith(br_o)
    br_o.erase()
    main_o.uniteWith(sad_m)
    sad_m.erase()
    main_o.uniteWith(sad_b)
    sad_b.erase()
    main_i = CYLINDER(s, R=r_in, H=length + 0.4, O=0.0).rotateY(90.0).translate((-length / 2.0 - 0.2, 0.0, 0.0))
    br_i = CYLINDER(s, R=r_in, H=height + 0.3, O=0.0).rotateY(45.0)
    main_i.uniteWith(br_i)
    br_i.erase()
    main_o.subtractFrom(main_i)
    main_i.erase()
    main_o.setColor(97)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((height * s45, 0.0, height * c45), (s45, 0.0, c45))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r_rein), (length / 2.0, 0.0, -r_rein))
    s.setLinearDimension("H", (0.0, 0.0, 0.0), (height * s45, 0.0, height * c45))
    s.setLinearDimension("DN", (-length / 2.0, 0.0, -r_in), (-length / 2.0, 0.0, r_in))
