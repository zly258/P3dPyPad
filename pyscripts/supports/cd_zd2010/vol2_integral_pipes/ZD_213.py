# -*- coding: utf-8 -*-
# CD-ZD2010 213 弯头支座（仅保留竖直圆管支腿托座、方形底板与十字加劲肋；不含假弯头本体，避免与管线真弯头重叠）
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="213热压弯头支座", TooltipLong="CD-ZD2010 213/216 弯头支座（竖直圆管支腿+马鞍口+底板加劲肋）", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="弯头外径 OD")
@param(R_bend=LENGTH, TooltipShort="弯曲半径", TooltipLong="90度弯头曲率半径 R")
@param(SH=LENGTH, TooltipShort="底高", TooltipLong="弯头水平端中心线至底板高度 H", Ask4Dist=True)
@param(SW=LENGTH, TooltipShort="底板宽", TooltipLong="方形底座宽度 B")
def ZD_213(s, D=219.0, R_bend=305.0, SH=300.0, SW=210.0, ID=u"ZD_213", **kw):
    D = float(D); R_bend = float(R_bend); SH = float(SH); SW = float(SW)
    if D < 25.0: D = 25.0
    R1 = D / 2.0
    if R_bend <= R1 * 1.15: R_bend = R1 * 1.45
    if SH <= R1 + 40.0: SH = R1 + 90.0
    if SW <= D * 0.75: SW = D * 0.95 + 30.0
    ST = max(12.0, min(24.0, D * 0.07))
    wall_t = max(5.0, min(14.0, R1 * 0.14))

    # 1. 竖直圆管支腿托座（位于 X = -R_bend * 0.62，上端伸至弯头中心线以下，切出真实马鞍口且不穿顶留浮片）
    leg_r = R1 * 0.68
    x_leg = -(R_bend * 0.62)
    z_elb_center = R_bend - (max(R_bend * R_bend - x_leg * x_leg, 0.0) ** 0.5)
    z_top_leg = z_elb_center - R1 * 0.15
    leg_h = max(SH - ST + z_top_leg, 60.0)
    o1 = CYLINDER(s, R=leg_r, H=leg_h, O=0.0).translate((x_leg, 0.0, -(SH - ST)))
    o_leg_in = CYLINDER(s, R=leg_r - wall_t * 0.85, H=leg_h + 4.0, O=0.0).translate((x_leg, 0.0, -(SH - ST + 2.0)))
    o1.subtractFrom(o_leg_in); o_leg_in.erase()

    # 2. 底部方形底板 (□B = SW x SW) + 支腿根部十字 4 块加劲肋板
    o_base = BOX(s, L=SW, W=ST, H=SW).translate((x_leg, 0.0, -(SH - ST / 2.0)))
    o1.uniteWith(o_base); o_base.erase()

    rib_h = min(SH * 0.42, SW * 0.55)
    rib_w = SW * 0.92
    for rot_z in (0.0, 90.0):
        o_rib = BOX(s, L=wall_t, W=rib_h, H=rib_w).rotateZ(rot_z).translate((x_leg, 0.0, -(SH - ST - rib_h / 2.0)))
        o1.uniteWith(o_rib); o_rib.erase()

    # 3. 清除伸入支腿内孔的肋板，并用真实弯头外廓切出顶部贴合马鞍面（不保留假弯头实体）
    o_leg_clean = CYLINDER(s, R=leg_r - wall_t * 0.85, H=leg_h, O=0.0).translate((x_leg, 0.0, -(SH - ST)))
    o1.subtractFrom(o_leg_clean); o_leg_clean.erase()
    o_elb_cut = ARC3D(s, D=R1, R=R_bend, A=90.0).rotateZ(90.0).rotateX(90.0)
    o1.subtractFrom(o_elb_cut); o_elb_cut.erase()

    # 单端口与弯头参考中心对齐（放置后可按现场弯头角度旋转微调）
    s.setPoint((-R_bend, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (x_leg, 0.0, 0.0), (x_leg, 0.0, -SH))
