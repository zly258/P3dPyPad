# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

from p3d_cad_ext import (
    chamfered_cylinder,
    hex_prism,
    polar_array,
    rounded_box,
)

@activate(Group="Valve",
          TooltipShort=u"法兰钢制球阀 (GB/T 12237)",
          TooltipLong=u"两片式法兰钢制浮动球阀，含突面端法兰、球形阀腔与中分合箱法兰、ISO 5211 顶台及长扳手柄",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"法兰钢制球阀外形尺寸")
@param(D=LENGTH, TooltipShort=u"公称管径外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰总厚度含突面 (mm)")
@param(H_LEVER=LENGTH, TooltipShort=u"手柄高度", TooltipLong=u"管道中心至手柄顶面高度 H (mm)", Ask4Dist=True)
@param(L_LEVER=LENGTH, TooltipShort=u"手柄长度", TooltipLong=u"阀杆中心至手柄末端长度 (mm)", Ask4Dist=True)
def VALVE_BALL_GBT12237(
    s,
    D=114.3,
    L_FACE=229.0,
    D_FL=230.0,
    C_FL=23.9,
    H_LEVER=218.0,
    L_LEVER=334.0,
    ID=u"VALVE_BALL_GBT12237",
    **kw
):

    # ---- 连接端型几何参数 (FL/SW/BW/TH) ----

    D = max(25.0, float(D))
    L_FACE = float(L_FACE)
    if L_FACE < 1.0:
        L_FACE = 1.0
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(14.0, float(C_FL))
    H_LEVER = float(H_LEVER)
    if H_LEVER < 1.0:
        H_LEVER = 1.0
    L_LEVER = float(L_LEVER)
    if L_LEVER < 1.0:
        L_LEVER = 1.0

    half_l = L_FACE / 2.0
    r_pipe = D / 2.0
    r_fl = D_FL / 2.0
    rf_t = 2.5
    r_rf = max(r_pipe + 8.0, r_fl * 0.72)
    fl_t = max(10.0, C_FL - rf_t)

    # 1. 左右突面端法兰 (RF 台阶 + 外缘倒角法兰盘)
    ch_fl = min(2.5, fl_t * 0.16)
    o_main = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl1 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=ch_fl, c_top=ch_fl).rotateY(90.0).translate((-half_l + rf_t, 0.0, 0.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_rf2 = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((half_l - rf_t - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_rf2)
    o_rf2.erase()
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=ch_fl, c_top=ch_fl).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    # 2. 流道颈 + 球形阀腔 + 两片式合箱中环
    o_pipe = CYLINDER(s, R=r_pipe * 1.14, H=L_FACE - 2.0 * C_FL + 6.0, O=0.0).rotateY(90.0).translate((-(half_l - C_FL + 3.0), 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    r_ball = min(r_fl * 0.84, r_pipe * 1.52)
    o_sph = SPHERE(s, R=r_ball)
    o_main.uniteWith(o_sph)
    o_sph.erase()

    # 两片式阀体偏心合箱法兰环 (增强辨识度)
    o_split = CYLINDER(s, R=r_ball * 1.05, H=16.0, O=0.0).rotateY(90.0).translate((r_ball * 0.25, 0.0, 0.0))
    o_main.uniteWith(o_split)
    o_split.erase()

    # 3. ISO 5211 圆角顶台 + 阀杆填料压盖
    z_pad = r_ball + 16.0
    o_neck = CYLINDER(s, R=max(22.0, r_pipe * 0.46), H=z_pad + 4.0, O=0.0)
    o_main.uniteWith(o_neck)
    o_neck.erase()

    pad_w = max(62.0, r_pipe * 1.2)
    o_pad = rounded_box(s, dx=pad_w, dy=pad_w, dz=12.0, r=min(10.0, pad_w * 0.16), anchor="bottom").translate((0.0, 0.0, z_pad - 2.0))
    o_main.uniteWith(o_pad)
    o_pad.erase()
    # 主阀体与两端法兰设为明亮不锈钢银灰 (9)
    o_main.setColor(155)

    # 两片式合箱中法兰圆周螺栓头 (独立实体，亮黄铜 42)
    bolt_af = max(10.0, min(r_ball * 0.22, 18.0))
    bolt_h = max(6.0, bolt_af * 0.55)
    bolt_pcd_r = r_ball * 0.92
    split_x = r_ball * 0.25 + 16.0
    o_bolts = polar_array(
        s,
        lambda h: hex_prism(h, across_flats=bolt_af, h=bolt_h, anchor="bottom").rotateY(90.0),
        count=8,
        radius=bolt_pcd_r,
        start_deg=22.5,
        axis="X",
    )
    if o_bolts is not None:
        o_bolts.translate((split_x, 0.0, 0.0))
        o_bolts.setColor(47)

    # 阀杆 (独立实体，亮不锈钢银白 254)
    z_stem_top = H_LEVER - 14.0
    if z_stem_top < z_pad + 34.0:
        z_stem_top = z_pad + 34.0
    o_stem = CYLINDER(s, R=max(12.0, r_pipe * 0.22), H=z_stem_top - z_pad + 6.0, O=0.0).translate((0.0, 0.0, z_pad + 2.0))
    o_stem.setColor(253)

    # 4. 长扳手柄 (轮毂 + 长柄杆为亮镀锌灰 253，握把套为经典安全亮红 10)
    hub_r = max(18.0, r_pipe * 0.34)
    o_lever = CYLINDER(s, R=hub_r, H=22.0, O=0.0).translate((0.0, 0.0, z_stem_top - 10.0))

    bar_w = max(16.0, r_pipe * 0.28)
    bar_t = max(10.0, r_pipe * 0.16)
    o_arm = CORNERBOX(s, L=L_LEVER * 0.65, W=bar_w, H=bar_t).translate((-hub_r * 0.6, -bar_w / 2.0, H_LEVER - bar_t))
    o_lever.uniteWith(o_arm)
    o_arm.erase()
    o_lever.setColor(253)

    grip_l = L_LEVER * 0.42
    grip_r = max(11.0, bar_w * 0.65)
    o_grip = CYLINDER(s, R=grip_r, H=grip_l, O=0.0).rotateY(90.0).translate((L_LEVER - grip_l, 0.0, H_LEVER - bar_t / 2.0))
    o_grip.setColor(14)

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_LEVER', (0.0, 0.0, 0.0), (0.0, 0.0, H_LEVER))
    s.setLinearDimension('L_LEVER', (0.0, 0.0, H_LEVER), (L_LEVER, 0.0, H_LEVER))
