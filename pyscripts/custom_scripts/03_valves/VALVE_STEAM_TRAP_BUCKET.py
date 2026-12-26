# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

import math
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

from p3d_cad_ext import chamfered_cylinder

@activate(
    Group="Valve",
    TooltipShort=u"倒吊桶式蒸汽疏水阀 (GB/T 22654)",
    TooltipLong=u"法兰连接倒吊桶式蒸汽疏水阀，含水平进出突面法兰、下沉式重型倒吊桶筒体、顶部螺栓检修盖法兰、入口Y型排污滤腔与底部排污螺塞（标准依据 GB/T 22654 / GB/T 12247，外形按公开样本包络）",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="FL",
)
@group("MainDimensions", TooltipLong=u"倒吊桶式蒸汽疏水阀主要外形尺寸")
@param(D=LENGTH, TooltipShort=u"公称管径外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"端法兰面至端法兰面结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"配对端法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"配对端法兰厚度 (mm)")
@param(D_BUCKET=LENGTH, TooltipShort=u"桶体外径", TooltipLong=u"倒吊桶圆柱腔体外径 (mm)")
@param(H_TOTAL=LENGTH, TooltipShort=u"整阀总高", TooltipLong=u"疏水阀底部排污塞至顶部阀盖总高 H (mm)", Ask4Dist=True)
def VALVE_STEAM_TRAP_BUCKET(
    s,
    D=21.3,
    L_FACE=150.0,
    D_FL=95.0,
    C_FL=14.0,
    D_BUCKET=115.0,
    H_TOTAL=210.0,
    ID=u"VALVE_STEAM_TRAP_BUCKET",
    **kw
):
    d_pipe = max(16.0, float(D))
    l_face = max(110.0, float(L_FACE))
    d_fl = max(d_pipe + 36.0, float(D_FL))
    c_fl = max(12.0, float(C_FL))
    d_bkt = max(d_pipe * 2.0, float(D_BUCKET))
    h_tot = max(d_fl + 45.0, float(H_TOTAL))

    half_l = l_face * 0.5
    r_pipe = d_pipe * 0.5
    r_fl = d_fl * 0.5
    r_bkt = d_bkt * 0.5
    rf_t = 2.0
    r_rf = max(r_pipe + 5.0, r_fl * 0.70)
    fl_t = max(10.0, c_fl - rf_t)

    # 1. 左右突面端法兰（精确贴合 -L_FACE/2 与 +L_FACE/2）及水平过流通道
    o_main = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl1 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=min(2.5, (fl_t) * 0.16), c_top=min(2.5, (fl_t) * 0.16)).rotateY(90.0).translate((-half_l + rf_t, 0.0, 0.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_rf2 = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((half_l - rf_t - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_rf2)
    o_rf2.erase()
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=min(2.5, (fl_t) * 0.16), c_top=min(2.5, (fl_t) * 0.16)).rotateY(90.0).translate((half_l - c_fl, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    o_pipe = CYLINDER(s, R=r_pipe * 1.28, H=l_face - 2.0 * c_fl + 8.0, O=0.0).rotateY(90.0).translate(
        (-(half_l - c_fl + 4.0), 0.0, 0.0)
    )
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 倒吊桶式疏水阀垂直分布：顶部螺栓盖位于 +Z（约占 32%），下沉式重型倒吊桶腔体位于 -Z（约占 68%）
    z_top = max(r_fl * 0.78, h_tot * 0.32)
    z_bot = z_top - h_tot

    # 顶部法兰盖（带圆周 6 颗螺栓凸台，体现倒吊桶顶盖可拆维护特征）
    cap_t = max(18.0, min(36.0, h_tot * 0.11))
    z_cap_bot = z_top - cap_t - 10.0
    r_cap = r_bkt * 1.16
    o_cap = CYLINDER(s, R=r_cap, H=cap_t, O=0.0).translate((0.0, 0.0, z_cap_bot))

    # 顶盖中心密封凸台与测试螺塞（顶面位于 Z = z_top）
    o_boss = CYLINDER(s, R=r_bkt * 0.42, H=14.0, O=0.0).translate((0.0, 0.0, z_top - 14.0))
    o_main.uniteWith(o_boss)
    o_boss.erase()

    bolt_r = max(5.5, r_bkt * 0.075)
    r_bolt_c = r_cap * 0.86
    for i in range(6):
        ang = math.pi * i / 3.0
        o_bt = CYLINDER(s, R=bolt_r, H=cap_t + 10.0, O=0.0).translate(
            (r_bolt_c * math.cos(ang), r_bolt_c * math.sin(ang), z_cap_bot - 4.0)
        )
        o_main.uniteWith(o_bt)
        o_bt.erase()

    # 3. 倒吊桶重型圆柱主腔体与下封头、底部排污螺塞（底面位于 Z = z_bot）
    plug_h = max(14.0, h_tot * 0.07)
    bot_cone_h = max(14.0, r_bkt * 0.22)
    z_bkt_bot = z_bot + plug_h + bot_cone_h - 4.0
    o_bkt = CYLINDER(s, R=r_bkt, H=z_cap_bot - z_bkt_bot + 6.0, O=0.0).translate((0.0, 0.0, z_bkt_bot))
    o_main.uniteWith(o_bkt)
    o_bkt.erase()

    o_bcone = CONE(s, R1=r_bkt * 0.62, R2=r_bkt, H=bot_cone_h, E=0.0).translate((0.0, 0.0, z_bot + plug_h - 2.0))
    o_main.uniteWith(o_bcone)
    o_bcone.erase()

    o_plug = CYLINDER(s, R=max(10.0, r_bkt * 0.22), H=plug_h + 6.0, O=0.0).translate((0.0, 0.0, z_bot))
    o_main.uniteWith(o_plug)
    o_plug.erase()

    # 端口：Port 1 入口(-X) / Port 2 出口(+X)
    o_main.setColor(155)
    o_cap.setColor(43)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L_FACE", (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension("H_TOTAL", (0.0, 0.0, z_bot), (0.0, 0.0, z_top))
