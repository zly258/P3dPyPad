# -*- coding: utf-8 -*-
# HG/T 21629-2021 MF1 弯头的竖直耳轴（非金属管）（图 C.12-9）
# 仅保留加厚过渡领、空心竖直耳轴支腿与圆形底板（不含假弯头本体，避免与管线真弯头重叠穿模）
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="弯头的竖直耳轴（非金属管）", TooltipLong="HG/T 21629-2021 MF1 弯头的竖直耳轴（非金属管） 图C.12-9", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="母管外径")
@param(SH=LENGTH, TooltipShort="支腿高", TooltipLong="母管中心至底板/耳轴端距离", Ask4Dist=True)
@param(LEG_D=LENGTH, TooltipShort="耳轴外径", TooltipLong="耳轴/支腿圆管外径")
@param(ST=LENGTH, TooltipShort="板厚", TooltipLong="底板/补强板/耳座板厚")
def HG_MF1(s, D=114.3, SH=177.2, LEG_D=62.9, ST=8.0, ID=u"MF1", **kw):
    D = float(D); SH = float(SH); LEG_D = float(LEG_D); ST = float(ST)
    if D < 25.0: D = 114.3
    if LEG_D < 20.0: LEG_D = max(42.4, D * 0.58)
    if ST < 5.0: ST = 9.0
    R1 = D / 2.0; R_elb = D * 1.5
    if SH < (R1 + 80.0): SH = R1 + 180.0
    R_leg = LEG_D / 2.0; R_leg_in = max(6.0, R_leg - ST)
    off = 0.2929 * R_elb
    # 1. 加厚包覆过渡领（CONE）+ 空心竖直耳轴支腿 + 圆形底板
    o1 = CONE(s, R1=R_leg * 1.35, R2=R1 * 0.95, H=R1 * 1.1, E=0.0).translate((0.0, 0.0, -(R1 * 1.05)))
    leg_h = max(35.0, SH - ST)
    o_leg = CYLINDER(s, R=R_leg, H=leg_h, O=0.0).translate((0.0, 0.0, -(SH - ST)))
    o_leg_i = CYLINDER(s, R=R_leg_in, H=leg_h + 2.0, O=0.0).translate((0.0, 0.0, -(SH - ST + 1.0)))
    o_leg.subtractFrom(o_leg_i); o_leg_i.erase()
    o_base = CYLINDER(s, R=LEG_D * 1.15, H=ST * 1.6, O=0.0).translate((0.0, 0.0, -SH))
    for p in (o_leg, o_base):
        o1.uniteWith(p); p.erase()
    # 2. 用真实弯头外廓切出顶部贴合马鞍面（不保留假弯头实体）
    o_elb_cut = ARC3D(s, D=R1, R=R_elb, A=90.0).rotateZ(90.0).rotateX(90.0).translate((off, 0.0, -off))
    o1.subtractFrom(o_elb_cut); o_elb_cut.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (0.0, 0.0, 0.0), (0.0, 0.0, -SH))
