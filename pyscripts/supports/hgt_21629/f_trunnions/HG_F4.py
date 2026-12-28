# -*- coding: utf-8 -*-
# HG/T 21629-2021 F4 竖直弯头的水平耳轴（图 C.6-4）
# 仅保留补强环、水平伸出的空心圆管耳轴与端盖板（不含假弯头本体，避免与管线真弯头重叠穿模）
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="竖直弯头的水平耳轴", TooltipLong="HG/T 21629-2021 F4 竖直弯头的水平耳轴 图C.6-4", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="母管外径")
@param(SH=LENGTH, TooltipShort="支腿高", TooltipLong="母管中心至底板/耳轴端距离", Ask4Dist=True)
@param(LEG_D=LENGTH, TooltipShort="耳轴外径", TooltipLong="耳轴/支腿圆管外径")
@param(ST=LENGTH, TooltipShort="板厚", TooltipLong="底板/补强板/耳座板厚")
def HG_F4(s, D=114.3, SH=177.2, LEG_D=62.9, ST=8.0, ID=u"F4", **kw):
    D = float(D); SH = float(SH); LEG_D = float(LEG_D); ST = float(ST)
    if D < 25.0: D = 114.3
    if LEG_D < 20.0: LEG_D = max(33.7, D * 0.55)
    if ST < 4.0: ST = 8.0
    R1 = D / 2.0; R_elb = D * 1.5
    if SH < (R1 + 80.0): SH = R1 + 180.0
    R_leg = LEG_D / 2.0; R_leg_in = max(5.0, R_leg - ST)
    off = 0.2929 * R_elb
    # 1. 补强环 + 沿 +X 轴水平伸出的空心圆管耳轴 + 端盖板
    o1 = CYLINDER(s, R=R_leg + ST * 1.8, H=max(ST * 2.5, R1 * 0.55), O=0.0).rotateY(90.0).translate((R1 * 0.72, 0.0, 0.0))
    o_tr = CYLINDER(s, R=R_leg, H=SH, O=0.0).rotateY(90.0)
    o_tr_i = CYLINDER(s, R=R_leg_in, H=SH, O=0.0).rotateY(90.0).translate((R1, 0.0, 0.0))
    o_tr.subtractFrom(o_tr_i); o_tr_i.erase()
    o_cap = BOX(s, L=LEG_D * 1.6, W=LEG_D * 1.6, H=ST * 1.4).translate((SH, 0.0, 0.0))
    for p in (o_tr, o_cap):
        o1.uniteWith(p); p.erase()
    # 2. 用真实弯头外廓切出耳轴根部贴合马鞍面（不保留假弯头实体）
    o_elb_cut = ARC3D(s, D=R1, R=R_elb, A=90.0).rotateZ(90.0).rotateX(90.0).translate((off, 0.0, -off))
    o1.subtractFrom(o_elb_cut); o_elb_cut.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (0.0, 0.0, 0.0), (SH, 0.0, 0.0))
