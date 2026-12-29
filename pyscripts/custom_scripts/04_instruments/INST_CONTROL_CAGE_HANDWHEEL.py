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


@activate(Group="Instrument",
          TooltipShort=u"带侧装手轮笼式调节阀 (IEC 60534-3-1 / ASME B16.10)",
          TooltipLong=u"气动薄膜笼式导向调节阀（带侧装手轮机构），含直通球形笼式阀体、双端配对法兰、下底法兰、螺栓上阀盖、双柱支架、侧装手轮离合机构、智能定位器及多弹簧气动膜头",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"笼式调节阀通径、结构长度、端法兰、整阀总高、膜头外径与手轮外径")
@param(D=LENGTH, TooltipShort=u"管道外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"配对端法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"配对端法兰厚度 (mm)")
@param(H_TOTAL=LENGTH, TooltipShort=u"操作总高", TooltipLong=u"管道中心至气动膜头顶面总高 H (mm)", Ask4Dist=True)
@param(D_ACT=LENGTH, TooltipShort=u"膜头直径", TooltipLong=u"顶部气动薄膜执行机构膜盒外径 (mm)")
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"侧装手动操作手轮外径 (mm)")
def INST_CONTROL_CAGE_HANDWHEEL(
    s,
    D=60.3,
    L_FACE=254.0,
    D_FL=152.4,
    C_FL=19.1,
    H_TOTAL=680.0,
    D_ACT=310.0,
    D_HW=250.0,
    ID=u"INST_CONTROL_CAGE_HANDWHEEL",
    **kw
):
    u"""带侧装手轮机构的笼式调节阀 (Port1 入口 -L_FACE/2 朝 -X，Port2 出口 +L_FACE/2 朝 +X)。"""
    D = max(35.0, float(D))
    R_P = D * 0.5
    L_FACE = max(180.0, float(L_FACE))
    half_l = L_FACE * 0.5
    D_FL = max(D + 55.0, float(D_FL))
    R_FL = D_FL * 0.5
    C_FL = max(16.0, float(C_FL))
    D_ACT = max(220.0, float(D_ACT))
    R_ACT = D_ACT * 0.5
    H_TOTAL = max(R_FL + 340.0, float(H_TOTAL))
    D_HW = max(160.0, float(D_HW))
    R_HW = D_HW * 0.5

    # 1. 主流通通道与两端法兰 (-L_FACE/2 ~ +L_FACE/2)
    o_main = CYLINDER(s, R=R_P * 1.15, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl1 = CYLINDER(s, R=R_FL, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()
    o_fl2 = CYLINDER(s, R=R_FL, H=C_FL, O=0.0).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    # 2. 笼式球形阀体主腔体 + 下底盖法兰 + 上阀盖法兰与填料函颈
    r_body = min(half_l - C_FL - 12.0, max(R_P * 1.85, R_FL * 0.72))
    o_sph = SPHERE(s, R=r_body)
    o_main.uniteWith(o_sph)
    o_sph.erase()

    # 底部检修底法兰
    z_bot_fl = -r_body - max(18.0, C_FL * 0.85)
    o_bot = CYLINDER(s, R=r_body * 0.76, H=max(24.0, C_FL * 1.1) + r_body * 0.4, O=0.0).translate((0.0, 0.0, z_bot_fl))
    o_main.uniteWith(o_bot)
    o_bot.erase()

    # 上阀盖螺栓法兰与延长填料函颈
    z_bon_fl = r_body * 0.82
    h_bon_fl = max(24.0, C_FL * 1.15)
    o_bfl = CYLINDER(s, R=r_body * 0.88, H=h_bon_fl + 20.0, O=0.0).translate((0.0, 0.0, z_bon_fl - 20.0))
    o_main.uniteWith(o_bfl)
    o_bfl.erase()

    h_neck = max(75.0, (H_TOTAL - r_body) * 0.20)
    z_yoke_bot = z_bon_fl + h_bon_fl + h_neck
    o_neck = CYLINDER(s, R=max(24.0, r_body * 0.42), H=h_neck + 20.0, O=0.0).translate((0.0, 0.0, z_bon_fl + h_bon_fl - 10.0))
    o_main.uniteWith(o_neck)
    o_neck.erase()

    # 3. 双柱支架 (Yoke) + 中央阀杆
    h_act = max(110.0, min(220.0, D_ACT * 0.36))
    z_act_bot = H_TOTAL - h_act
    h_yoke = max(120.0, z_act_bot - z_yoke_bot)
    yoke_span = max(85.0, min(220.0, D_ACT * 0.44))
    col_r = max(12.0, min(26.0, yoke_span * 0.13))

    o_ybot = CYLINDER(s, R=yoke_span * 0.58, H=22.0, O=0.0).translate((0.0, 0.0, z_yoke_bot - 12.0))
    o_main.uniteWith(o_ybot)
    o_ybot.erase()
    o_ytop = CYLINDER(s, R=yoke_span * 0.62, H=24.0, O=0.0).translate((0.0, 0.0, z_act_bot - 14.0))
    o_main.uniteWith(o_ytop)
    o_ytop.erase()

    for sx in (-1.0, 1.0):
        o_col = CYLINDER(s, R=col_r, H=h_yoke + 16.0, O=0.0).translate((sx * yoke_span * 0.46, 0.0, z_yoke_bot - 8.0))
        o_main.uniteWith(o_col)
        o_col.erase()

    o_stem = CYLINDER(s, R=max(8.0, col_r * 0.68), H=h_yoke + 24.0, O=0.0).translate((0.0, 0.0, z_yoke_bot - 12.0))
    o_main.uniteWith(o_stem)
    o_stem.erase()

    # 4. 侧装手轮机构（沿 +Y 侧装于支架中部：离合齿轮箱 + 手轮轴 + 手轮圆环与辐条）
    z_hw = z_yoke_bot + h_yoke * 0.52
    gb_w = max(75.0, min(150.0, yoke_span * 0.72))
    gb_d = max(70.0, min(135.0, yoke_span * 0.65))
    gb_h = max(75.0, min(140.0, h_yoke * 0.42))
    o_gb = CORNERBOX(s, L=gb_w, W=gb_d + yoke_span * 0.35, H=gb_h).translate(
        (-gb_w * 0.5, -10.0, z_hw - gb_h * 0.5)
    )
    o_main.uniteWith(o_gb)
    o_gb.erase()

    y_hw = gb_d + yoke_span * 0.35 + max(45.0, R_HW * 0.32)
    o_hw_sh = CYLINDER(s, R=max(10.0, gb_h * 0.14), H=y_hw, O=0.0).rotateX(-90.0).translate((0.0, 0.0, z_hw))
    o_main.uniteWith(o_hw_sh)
    o_hw_sh.erase()

    rim_r = max(9.0, min(18.0, D_HW * 0.042))
    o_hw = TORUS(s, R1=R_HW - rim_r, R2=rim_r).rotateX(90.0).translate((0.0, y_hw, z_hw))
    o_main.uniteWith(o_hw)
    o_hw.erase()
    o_hub = CYLINDER(s, R=max(16.0, R_HW * 0.16), H=rim_r * 2.2, O=0.0).rotateX(-90.0).translate(
        (0.0, y_hw - rim_r * 1.1, z_hw)
    )
    o_main.uniteWith(o_hub)
    o_hub.erase()
    o_sp1 = CYLINDER(s, R=rim_r * 0.65, H=2.0 * (R_HW - rim_r), O=0.0).translate((0.0, y_hw, z_hw - (R_HW - rim_r)))
    o_main.uniteWith(o_sp1)
    o_sp1.erase()
    o_sp2 = CYLINDER(s, R=rim_r * 0.65, H=2.0 * (R_HW - rim_r), O=0.0).rotateY(90.0).translate((-(R_HW - rim_r), y_hw, z_hw))
    o_main.uniteWith(o_sp2)
    o_sp2.erase()

    # 5. 对侧 (-Y) 智能阀门定位器
    pos_w = max(85.0, min(145.0, yoke_span * 0.78))
    pos_d = max(70.0, min(115.0, yoke_span * 0.58))
    pos_h = max(95.0, min(155.0, h_yoke * 0.48))
    o_pos = CORNERBOX(s, L=pos_w, W=pos_d + 20.0, H=pos_h).translate(
        (-pos_w * 0.5, -(pos_d + 10.0), z_hw - pos_h * 0.5)
    )
    o_main.uniteWith(o_pos)
    o_pos.erase()

    # 6. 顶部多弹簧气动薄膜执行机构膜头（顶面精确位于 Z = H_TOTAL）
    h_rim = max(32.0, h_act * 0.28)
    z_rim = z_act_bot + h_act * 0.36
    o_act_low = CONE(s, R1=yoke_span * 0.55, R2=R_ACT * 0.94, H=z_rim - z_act_bot + 10.0).translate((0.0, 0.0, z_act_bot))
    o_main.uniteWith(o_act_low)
    o_act_low.erase()
    o_act_rim = CYLINDER(s, R=R_ACT, H=h_rim, O=0.0).translate((0.0, 0.0, z_rim))
    o_main.uniteWith(o_act_rim)
    o_act_rim.erase()
    o_act_top = CONE(s, R1=R_ACT * 0.94, R2=R_ACT * 0.42, H=H_TOTAL - (z_rim + h_rim) + 6.0).translate(
        (0.0, 0.0, z_rim + h_rim - 6.0)
    )
    o_main.uniteWith(o_act_top)
    o_act_top.erase()

    # 2 个法兰端口：入口(-X) 与 出口(+X)
    o_main.setColor(34)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOTAL', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOTAL))
