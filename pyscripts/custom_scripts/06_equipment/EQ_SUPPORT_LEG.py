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
          TooltipShort=u"腿式支座 (NB/T 47065.2)",
          TooltipLong=u"NB/T 47065.2-2018 腿式支座，钢管支腿与垫板、底板组成，用于立式容器（D ≤ 4000 mm）支撑于地面或楼板",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"腿式支座主要几何尺寸参数")
@param(D_SHELL=LENGTH, TooltipShort=u"容器外径", TooltipLong=u"被支撑容器筒体外径 Do (mm)")
@param(N_LEG=INT, TooltipShort=u"支腿数量", TooltipLong=u"支腿均布数量，常用 3 或 4")
@param(D_LEG=LENGTH, TooltipShort=u"支腿外径", TooltipLong=u"钢管支腿外径 Dl (mm)，按 NB/T 47065.2 选型表")
@param(H_LEG=LENGTH, TooltipShort=u"支腿高度", TooltipLong=u"容器下切线至底板底面高度 H (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底板边长", TooltipLong=u"方底板边长 B (mm)")
@param(T_PAD=LENGTH, TooltipShort=u"垫板厚度", TooltipLong=u"容器外壁衬垫板厚度 (mm)")
@param(PCD=LENGTH, TooltipShort=u"分布圆直径", TooltipLong=u"支腿中心分布圆直径 (mm)，默认贴容器外壁")
def EQ_SUPPORT_LEG(
    s,
    D_SHELL=1400.0,
    N_LEG=4,
    D_LEG=160.0,
    H_LEG=1200.0,
    W_BASE=280.0,
    T_PAD=14.0,
    PCD=0.0,
    ID=u"EQ_SUPPORT_LEG",
    **kw
):
    u"""NB/T 47065.2 腿式支座 (EL 0 = 容器下切线，支腿向下延伸至 -H_LEG)。"""
    D_SHELL = max(200.0, float(D_SHELL))
    R_S = D_SHELL / 2.0
    N_LEG = int(N_LEG)
    if N_LEG < 3:
        N_LEG = 3
    if N_LEG > 8:
        N_LEG = 8
    D_LEG = max(40.0, float(D_LEG))
    r_leg = D_LEG / 2.0
    H_LEG = max(200.0, float(H_LEG))
    W_BASE = max(D_LEG * 1.4, float(W_BASE))
    T_PAD = max(6.0, float(T_PAD))

    PCD = float(PCD)
    if PCD <= 0.0:
        # 支腿中心贴在容器外壁上（略内压，保证与筒体焊接）
        PCD = D_SHELL + D_LEG * 0.75
    r_pcd = PCD / 2.0

    z_gnd = -H_LEG
    base_t = max(14.0, W_BASE * 0.07)

    # 1. 容器下切线处的筒体段（实心建模，作为支腿焊接基体）
    #    这里必须用实心筒段而不是薄环：薄环只有一圈壳，支腿顶上去接不到实体，
    #    渲染出来就是"支腿悬在环下面"。
    pad_h = max(180.0, D_LEG * 1.5)
    o_main = CYLINDER(s, R=R_S + T_PAD, H=pad_h, O=0.0).translate((0.0, 0.0, -pad_h))

    for i in range(N_LEG):
        ang = 360.0 / N_LEG * i
        rad = math.radians(ang)
        lx = r_pcd * math.cos(rad)
        ly = r_pcd * math.sin(rad)

        # 2. 钢管支腿：从底板上表面一直伸到容器外壁（略压入，确保与筒段焊合）
        leg_bottom = z_gnd + base_t
        leg_top = T_PAD * 0.5      # 顶到筒壁外侧并略微压入
        leg_h = leg_top - leg_bottom
        if leg_h < 40.0:
            leg_h = 40.0
        o_leg = CYLINDER(s, R=r_leg, H=leg_h, O=0.0).translate((lx, ly, leg_bottom))
        o_main.uniteWith(o_leg)
        o_leg.erase()

        # 3. 支腿顶部与容器焊接的加强垫板（贴在筒壁外侧，随支腿方位角旋转）
        pad_w = max(D_LEG * 1.3, 120.0)
        o_pad = CORNERBOX(s, L=T_PAD * 2.0, W=pad_w, H=D_LEG * 1.2).translate(
            (R_S - T_PAD * 0.5, -pad_w / 2.0, -D_LEG * 0.9))
        o_pad.rotateZ(ang)
        o_main.uniteWith(o_pad)
        o_pad.erase()

        # 4. 方底板
        o_base = CORNERBOX(s, L=W_BASE, W=W_BASE, H=base_t).translate(
            (lx - W_BASE / 2.0, ly - W_BASE / 2.0, z_gnd))
        o_main.uniteWith(o_base)
        o_base.erase()

        # 5. 底板加劲肋（两块，沿支腿径向布置并随支腿方位角旋转）
        rib_h = max(80.0, D_LEG * 0.55)
        for sy in (-1.0, 1.0):
            o_rib = CORNERBOX(s, L=r_leg * 1.8, W=10.0, H=rib_h).translate(
                (r_pcd - r_leg * 0.9, sy * 10.0 - 5.0, z_gnd + base_t))
            o_rib.rotateZ(ang)
            o_main.uniteWith(o_rib)
            o_rib.erase()

    o_main.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('H_LEG', (R_S + T_PAD, 0.0, 0.0), (R_S + T_PAD, 0.0, z_gnd))
