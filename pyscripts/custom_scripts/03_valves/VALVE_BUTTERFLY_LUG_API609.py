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

@activate(
    Group="Valve",
    TooltipShort=u"API 609 支耳式高性能蝶阀 (Category B)",
    TooltipLong=u"API 609 Category B 支耳式高性能偏心蝶阀，含圆周全支耳阀体、突面密封面、底部轴端封盖、加长阀颈、ISO 5211 安装台及蜗轮箱手轮操作机构",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="FL",
)
@group("MainDimensions", TooltipLong=u"API 609 支耳式蝶阀主要外形尺寸")
@param(D=LENGTH, TooltipShort=u"公称管径外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"阀体端面至端面结构长度 L (mm)", Ask4Dist=True)
@param(D_BODY=LENGTH, TooltipShort=u"支耳外径", TooltipLong=u"支耳式阀体外包络直径 (mm)")
@param(N_LUGS=INT, TooltipShort=u"支耳数量", TooltipLong=u"圆周螺纹支耳孔数量")
@param(H_OPER=LENGTH, TooltipShort=u"操作总高", TooltipLong=u"管道中心至蜗轮箱顶面高度 H (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"蜗轮箱操作手轮外径 (mm)")
def VALVE_BUTTERFLY_LUG_API609(
    s,
    D=60.3,
    L_FACE=43.0,
    D_BODY=152.0,
    N_LUGS=4,
    H_OPER=245.0,
    D_HW=200.0,
    ID=u"VALVE_BUTTERFLY_LUG_API609",
    **kw
):
    d_pipe = max(35.0, float(D))
    l_face = max(32.0, float(L_FACE))
    d_body = max(d_pipe + 45.0, float(D_BODY))
    n_lugs = max(4, int(round(N_LUGS)))
    h_oper = max(d_body * 0.65 + 75.0, float(H_OPER))
    d_hw = max(120.0, float(D_HW))

    half_l = l_face * 0.5
    r_pipe = d_pipe * 0.5
    r_outer = d_body * 0.5
    r_core = max(r_pipe * 1.18, r_outer * 0.78)
    rf_t = min(3.2, l_face * 0.08)

    # 1. 主阀体与两侧突面密封面（精确位于 -L_FACE/2 ~ +L_FACE/2）
    o_main = CYLINDER(s, R=r_core, H=l_face - 2.0 * rf_t, O=0.0).rotateY(90.0).translate((-(half_l - rf_t), 0.0, 0.0))
    o_rf = CYLINDER(s, R=min(r_core * 0.94, r_pipe * 1.24), H=l_face, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_rf)
    o_rf.erase()

    # 2. 圆周全支耳（对于大口径支耳数 >24 按等角度均匀分布，保证实体造型与布尔效率兼顾）
    n_vis = min(n_lugs, 24)
    lug_r = max(11.0, min(30.0, (r_outer - r_core) * 0.68 + 6.0))
    r_bc = max(r_core, r_outer - lug_r)
    lug_len = max(l_face - 2.0 * rf_t, l_face * 0.80)
    for i in range(n_vis):
        ang = 2.0 * math.pi * (i + 0.5) / float(n_vis)
        ly = r_bc * math.cos(ang)
        lz = r_bc * math.sin(ang)
        o_lug = CYLINDER(s, R=lug_r, H=lug_len, O=0.0).rotateY(90.0).translate((-lug_len * 0.5, ly, lz))
        o_main.uniteWith(o_lug)
        o_lug.erase()
        br_len = max(10.0, r_bc - r_core * 0.80)
        o_br = BOX(s, L=lug_len * 0.85, W=br_len, H=lug_r * 1.45).rotateX(math.degrees(ang)).translate(
            (0.0, (r_core * 0.80 + br_len * 0.5) * math.cos(ang), (r_core * 0.80 + br_len * 0.5) * math.sin(ang))
        )
        o_main.uniteWith(o_br)
        o_br.erase()

    # 3. 底部阀轴封盖
    bot_r = max(16.0, min(55.0, r_pipe * 0.34))
    bot_h = max(24.0, r_outer * 0.14)
    o_bot = CYLINDER(s, R=bot_r, H=bot_h + 16.0, O=0.0).translate((0.0, 0.0, -r_core - bot_h))
    o_main.uniteWith(o_bot)
    o_bot.erase()

    # 4. 上部加长阀颈 + ISO 5211 法兰安装台
    gb_h = max(55.0, min(140.0, (h_oper - r_outer) * 0.42))
    z_gb_bot = h_oper - gb_h
    neck_r = max(18.0, min(68.0, r_pipe * 0.36))
    o_neck = CYLINDER(s, R=neck_r, H=z_gb_bot - r_core * 0.72 + 10.0, O=0.0).translate((0.0, 0.0, r_core * 0.72))
    o_main.uniteWith(o_neck)
    o_neck.erase()

    pad_r = max(neck_r * 1.65, 38.0)
    o_pad = CYLINDER(s, R=pad_r, H=16.0, O=0.0).translate((0.0, 0.0, z_gb_bot - 14.0))
    o_main.uniteWith(o_pad)
    o_pad.erase()
    # 主阀体与支耳设为工业天蓝 (152)
    o_main.setColor(155)

    # 5. 蜗轮蜗杆减速箱体 (独立实体，镀锌亮灰 253)
    gb_w = max(85.0, min(260.0, d_hw * 0.48))
    gb_d = max(75.0, min(220.0, d_hw * 0.42))
    o_gb = BOX(s, L=gb_w, W=gb_d, H=gb_h).translate((0.0, 0.0, z_gb_bot + gb_h * 0.5))
    o_gb.setColor(253)

    # 蜗杆输入轴 (独立实体，亮不锈钢银白 254)
    z_hw = z_gb_bot + gb_h * 0.5
    shaft_len = max(55.0, gb_d * 0.55)
    o_sh = CYLINDER(s, R=max(10.0, gb_h * 0.14), H=shaft_len + 12.0, O=0.0).rotateX(-90.0).translate((0.0, gb_d * 0.5 - 8.0, z_hw))
    o_sh.setColor(254)

    # 侧向操作手轮 (独立实体，经典安全亮红 10)
    y_hw = gb_d * 0.5 + shaft_len
    r_hw = d_hw * 0.5
    rim_r = max(8.0, min(18.0, d_hw * 0.045))
    o_hw = TORUS(s, R1=r_hw - rim_r, R2=rim_r).rotateX(90.0).translate((0.0, y_hw, z_hw))

    # 手轮轮毂与 4 根辐条（径向深入轮缘内部，避免相切布尔问题）
    o_hub = CYLINDER(s, R=max(16.0, r_hw * 0.16), H=rim_r * 2.2, O=0.0).rotateX(-90.0).translate((0.0, y_hw - rim_r * 1.1, z_hw))
    o_hw.uniteWith(o_hub)
    o_hub.erase()
    for ang_deg in (0.0, 90.0):
        if ang_deg == 90.0:
            o_sp = CYLINDER(s, R=rim_r * 0.65, H=2.0 * (r_hw - rim_r), O=0.0).translate((0.0, y_hw, z_hw - (r_hw - rim_r)))
        else:
            o_sp = CYLINDER(s, R=rim_r * 0.65, H=2.0 * (r_hw - rim_r), O=0.0).rotateY(90.0).translate((-(r_hw - rim_r), y_hw, z_hw))
        o_hw.uniteWith(o_sp)
        o_sp.erase()
    o_hw.setColor(12)

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L_FACE", (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension("H_OPER", (0.0, 0.0, 0.0), (0.0, 0.0, h_oper))
