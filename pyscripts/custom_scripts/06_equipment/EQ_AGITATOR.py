# -*- coding: utf-8 -*-
import math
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

@activate(Group="Equipment",
          TooltipShort=u"搅拌器桨型 (HG/T 3796)",
          TooltipLong=u"HG/T 3796 系列搅拌器桨型总成：桨式/推进式/涡轮式/锚式/螺带式，含搅拌轴与桨叶，按 P_TYPE 选择桨型",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"搅拌器桨型主要尺寸参数")
@param(D=LENGTH, TooltipShort=u"桨叶直径", TooltipLong=u"搅拌桨叶外径 Dj (mm)，一般取容器内径的 0.3~0.7 倍")
@param(L_SHAFT=LENGTH, TooltipShort=u"轴长", TooltipLong=u"搅拌轴露出长度（安装面至桨叶中心） L (mm)", Ask4Dist=True)
@param(D_SHAFT=LENGTH, TooltipShort=u"轴径", TooltipLong=u"搅拌轴直径 ds (mm)")
@param(N_BLADE=INT, TooltipShort=u"桨叶数", TooltipLong=u"桨叶数量：桨式 2，推进式 3，涡轮式 6，锚式 2，螺带式 2")
@param(BLADE_W=LENGTH, TooltipShort=u"桨叶宽", TooltipLong=u"单只桨叶宽度 b (mm)")
@param(P_TYPE=ENUM, TooltipShort=u"桨型", TooltipLong=u"搅拌器桨型代号")
@enum(0, u"桨式 (Paddle)")
@enum(1, u"推进式 (Propeller)")
@enum(2, u"涡轮式 (Turbine)")
@enum(3, u"锚式 (Anchor)")
@enum(4, u"螺带式 (Ribbon)")
def EQ_AGITATOR(
    s,
    D=600.0,
    L_SHAFT=1800.0,
    D_SHAFT=65.0,
    N_BLADE=2,
    BLADE_W=80.0,
    P_TYPE=0,
    ID=u"EQ_AGITATOR",
    **kw
):
    u"""HG/T 3796 搅拌器桨型 (安装面在 Z=0，桨叶在 Z=-L_SHAFT，轴向沿 -Z 向下)。"""
    D = max(60.0, float(D))
    R = D / 2.0
    L_SHAFT = max(100.0, float(L_SHAFT))
    D_SHAFT = max(15.0, float(D_SHAFT))
    r_shaft = D_SHAFT / 2.0
    N_BLADE = int(N_BLADE)
    if N_BLADE < 1:
        N_BLADE = 1
    if N_BLADE > 8:
        N_BLADE = 8
    BLADE_W = max(20.0, float(BLADE_W))
    P_TYPE = int(P_TYPE)
    if P_TYPE < 0 or P_TYPE > 4:
        P_TYPE = 0

    z_blade = -L_SHAFT
    thickness = max(6.0, D_SHAFT * 0.14)

    # 1. 搅拌轴（安装面 Z=0 向下至桨叶下方）
    #    先按 +Z 方向建在原点正下方区间 [shaft_bottom, 0]，避免 rotateX(180) 改变包围盒
    shaft_bottom = z_blade - max(thickness * 2.0, R * 0.12)
    shaft_len = abs(shaft_bottom)
    o_main = CYLINDER(s, R=r_shaft, H=shaft_len, O=0.0).translate((0.0, 0.0, shaft_bottom))

    # 2. 联轴器法兰（安装面）
    cpl_h = max(30.0, D_SHAFT * 0.6)
    o_cpl = CYLINDER(s, R=max(r_shaft * 2.4, r_shaft + 30.0), H=cpl_h, O=0.0).translate((0.0, 0.0, -cpl_h))
    o_main.uniteWith(o_cpl)
    o_cpl.erase()

    if P_TYPE == 0:
        # 桨式：扁平矩形桨叶，水平径向伸出
        blade_l = R - r_shaft * 0.4
        for i in range(N_BLADE):
            ang = 360.0 / N_BLADE * i
            o_bl = CORNERBOX(s, L=blade_l, W=BLADE_W, H=thickness).translate((0.0, -BLADE_W / 2.0, z_blade - thickness / 2.0))
            o_bl.rotateZ(ang)
            o_main.uniteWith(o_bl)
            o_bl.erase()
        # 桨毂
        o_hub = CYLINDER(s, R=r_shaft * 1.9, H=BLADE_W * 1.15, O=0.0).rotateX(180.0).translate((0.0, 0.0, z_blade + BLADE_W * 0.575))
        o_main.uniteWith(o_hub)
        o_hub.erase()

    elif P_TYPE == 1:
        # 推进式：小直径多叶，桨叶绕径向 X 轴带螺旋倾角，内端插入轮毂确保连通
        hub_h = max(56.0, D_SHAFT * 1.25)
        o_hub = CYLINDER(s, R=r_shaft * 1.9, H=hub_h, O=0.0).rotateX(180.0).translate((0.0, 0.0, z_blade + hub_h / 2.0))
        o_main.uniteWith(o_hub)
        o_hub.erase()
        blade_l = max(20.0, R - r_shaft * 0.4)
        for i in range(N_BLADE):
            ang = 360.0 / N_BLADE * i
            # 先沿径向 +X 伸出（内端压入轮毂），绕径向 X 轴旋转 35° 形成桨叶倾角，再绕 Z 均布
            o_bl = CORNERBOX(s, L=blade_l, W=BLADE_W, H=thickness).translate((r_shaft * 0.4, -BLADE_W / 2.0, -thickness / 2.0))
            o_bl.rotateX(35.0)
            o_bl.rotateZ(ang)
            o_bl.translate((0.0, 0.0, z_blade))
            o_main.uniteWith(o_bl)
            o_bl.erase()

    elif P_TYPE == 2:
        # 涡轮式：中心圆盘（约 0.72R）+ 伸出圆盘外缘的竖直平直叶片
        disc_r = R * 0.72
        disc_t = max(8.0, thickness * 0.9)
        o_disc = CYLINDER(s, R=disc_r, H=disc_t, O=0.0).rotateX(180.0).translate((0.0, 0.0, z_blade + disc_t / 2.0))
        o_main.uniteWith(o_disc)
        o_disc.erase()
        o_hub = CYLINDER(s, R=r_shaft * 1.9, H=BLADE_W * 0.9, O=0.0).rotateX(180.0).translate((0.0, 0.0, z_blade + BLADE_W * 0.45))
        o_main.uniteWith(o_hub)
        o_hub.erase()
        blade_l = R * 0.50
        blade_h = BLADE_W * 0.85
        for i in range(N_BLADE):
            ang = 360.0 / N_BLADE * i
            o_bl = CORNERBOX(s, L=blade_l, W=thickness, H=blade_h).translate((R - blade_l, -thickness / 2.0, z_blade - blade_h / 2.0))
            o_bl.rotateZ(ang)
            o_main.uniteWith(o_bl)
            o_bl.erase()

    elif P_TYPE == 3:
        # 锚式：沿容器内壁的 U 形锚框（两根高竖直桨臂 + 底部横板 + 顶部连接臂）
        wall_gap = max(thickness * 1.5, 20.0)
        r_anchor = R - wall_gap
        arm_w = max(30.0, min(D_SHAFT * 0.9, BLADE_W * 0.6))
        arm_h = min(L_SHAFT * 0.75, max(D * 0.75, BLADE_W * 3.0))
        z_bot = z_blade - BLADE_W * 0.6
        # 两根竖直桨臂（从底部横板向上延伸 arm_h）
        for sx in (-1.0, 1.0):
            o_arm = CORNERBOX(s, L=arm_w, W=thickness, H=arm_h).translate(
                (sx * r_anchor - arm_w / 2.0, -thickness / 2.0, z_bot))
            o_main.uniteWith(o_arm)
            o_arm.erase()
        # 底部横板（连接左右桨臂与搅拌轴底端）
        o_bot = CORNERBOX(s, L=r_anchor * 2.0 + arm_w * 0.5, W=thickness, H=BLADE_W * 0.6).translate(
            (-r_anchor - arm_w * 0.25, -thickness / 2.0, z_bot))
        o_main.uniteWith(o_bot)
        o_bot.erase()
        # 顶部连接臂与轴套（从桨臂顶端水平连回搅拌轴）
        z_top_arm = z_bot + arm_h - thickness
        o_link = CORNERBOX(s, L=r_anchor * 2.0, W=thickness, H=thickness).translate(
            (-r_anchor, -thickness / 2.0, z_top_arm))
        o_main.uniteWith(o_link)
        o_link.erase()
        o_hub = CYLINDER(s, R=r_shaft * 1.8, H=thickness * 2.5, O=0.0).translate((0.0, 0.0, z_top_arm - thickness * 0.75))
        o_main.uniteWith(o_hub)
        o_hub.erase()

    else:
        # 螺带式：连续双螺旋钢带（多段切向斜板首尾叠合形成连续螺旋）+ 对应角度的支撑臂
        band_h = min(L_SHAFT * 0.65, max(D * 1.15, 450.0))
        n_turns = 1.5
        n_seg = 36
        band_gap = max(thickness * 1.5, 15.0)
        r_band = R - band_gap
        band_w = max(24.0, BLADE_W * 0.55)
        dz = band_h / n_seg
        seg_arc = (2.0 * math.pi * r_band * n_turns) / n_seg
        seg_len = math.sqrt(seg_arc * seg_arc + dz * dz) * 1.25
        pitch_deg = math.degrees(math.atan2(dz, seg_arc))
        z_bot_band = z_blade

        n_helix = 2 if N_BLADE >= 2 else 1
        for ih in range(n_helix):
            ang_off = 360.0 / n_helix * ih
            for i in range(n_seg):
                ang = ang_off + 360.0 * n_turns * (float(i) + 0.5) / float(n_seg)
                z_seg = z_bot_band + dz * (i + 0.5)
                # 切向长 seg_len（沿 Y），径向厚 band_w（沿 X），带高 thickness（沿 Z），绕 X 轴倾角爬升
                o_seg = CORNERBOX(s, L=band_w, W=seg_len, H=thickness).translate(
                    (-band_w / 2.0, -seg_len / 2.0, -thickness / 2.0))
                o_seg.rotateX(pitch_deg)
                o_seg.translate((r_band, 0.0, 0.0))
                o_seg.rotateZ(ang)
                o_seg.translate((0.0, 0.0, z_seg))
                o_main.uniteWith(o_seg)
                o_seg.erase()
            # 每条螺旋带配 3 根径向支撑臂，角度与该高度螺旋带精确对齐
            for k in (0.15, 0.50, 0.85):
                ang_arm = ang_off + 360.0 * n_turns * k
                z_arm = z_bot_band + band_h * k
                o_arm = CORNERBOX(s, L=r_band + band_w * 0.2, W=thickness, H=thickness).translate(
                    (0.0, -thickness / 2.0, -thickness / 2.0))
                o_arm.rotateZ(ang_arm)
                o_arm.translate((0.0, 0.0, z_arm))
                o_main.uniteWith(o_arm)
                o_arm.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_SHAFT', (0.0, 0.0, 0.0), (0.0, 0.0, z_blade))
    s.setLinearDimension('D', (-R, 0.0, z_blade), (R, 0.0, z_blade))
