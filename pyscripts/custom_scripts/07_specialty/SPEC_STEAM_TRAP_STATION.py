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


@activate(Group="Valve",
          TooltipShort=u"集成蒸汽疏水阀站 (GB/T 22654 / GB/T 12247)",
          TooltipLong=u"一体化蒸汽疏水阀站总成，含进出口法兰、上下游隔离阀、Y型过滤器、中心疏水阀模块、止回阀及上方带阀旁路与排空检测接口（3 端口 FL）",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"集成蒸汽疏水阀站口径、总长、法兰、旁路高度及疏水阀主体尺寸")
@param(D=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"疏水阀站主进出口管道外径 D (mm)")
@param(L_TOTAL=LENGTH, TooltipShort=u"阀站总长", TooltipLong=u"入口法兰面至出口法兰面总长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"端法兰外径", TooltipLong=u"进出口配对法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"端法兰厚度", TooltipLong=u"进出口配对法兰厚度 (mm)")
@param(H_BYP=LENGTH, TooltipShort=u"旁路中心高", TooltipLong=u"主管中心至上方旁路管及旁路接口法兰面高度 (mm)", Ask4Dist=True)
@param(D_TRAP=LENGTH, TooltipShort=u"疏水阀桶径", TooltipLong=u"中心疏水阀腔体外径 (mm)")
def SPEC_STEAM_TRAP_STATION(
    s,
    D=21.3,
    L_TOTAL=680.0,
    D_FL=95.0,
    C_FL=16.0,
    H_BYP=210.0,
    D_TRAP=95.0,
    ID=u"SPEC_STEAM_TRAP_STATION",
    **kw
):
    u"""集成蒸汽疏水阀站 (Port1 入口 -L_TOTAL/2 朝 -X，Port2 出口 +L_TOTAL/2 朝 +X，Port3 旁路/检测口在 Z=H_BYP 朝 +Z)。"""
    D = max(17.0, float(D))
    R_P = D * 0.5
    L_TOTAL = max(450.0, float(L_TOTAL))
    half_l = L_TOTAL * 0.5
    D_FL = max(D + 50.0, float(D_FL))
    R_FL = D_FL * 0.5
    C_FL = max(14.0, float(C_FL))
    D_TRAP = max(D * 2.2, float(D_TRAP))
    R_TR = D_TRAP * 0.5
    H_BYP = max(R_FL + 85.0, float(H_BYP))

    # 1. 主凝结水通流管道 (-L_TOTAL/2 ~ +L_TOTAL/2) + 两端法兰
    o_main = CYLINDER(s, R=R_P, H=L_TOTAL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))

    o_fl1 = CYLINDER(s, R=R_FL, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_fl2 = CYLINDER(s, R=R_FL, H=C_FL, O=0.0).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    # 2. 上下游隔离截止阀阀体 + 侧向操作手轮（沿 -Y 侧操作，避开上方旁路管）
    def _add_iso_valve(x_v):
        rv = max(R_P * 1.65, 22.0)
        lv = max(L_TOTAL * 0.11, rv * 2.2)
        o_vb = CYLINDER(s, R=rv, H=lv, O=0.0).rotateY(90.0).translate((x_v - lv * 0.5, 0.0, 0.0))
        o_main.uniteWith(o_vb)
        o_vb.erase()
        stem_l = max(55.0, rv * 2.2)
        o_st = CYLINDER(s, R=max(6.0, rv * 0.28), H=stem_l + rv, O=0.0).rotateX(90.0).translate((x_v, 0.0, 0.0))
        o_main.uniteWith(o_st)
        o_st.erase()
        r_hw = max(36.0, min(85.0, rv * 1.6))
        o_hw = CYLINDER(s, R=r_hw, H=10.0, O=0.0).rotateX(90.0).translate((x_v, -(stem_l + rv - 6.0), 0.0))
        o_main.uniteWith(o_hw)
        o_hw.erase()

    x_iso1 = -half_l * 0.62
    x_iso2 = half_l * 0.62
    _add_iso_valve(x_iso1)
    _add_iso_valve(x_iso2)

    # 3. 上游 Y 型过滤器滤网斜筒（位于入口隔离阀与疏水阀之间，斜向下 -Z）
    x_str = -half_l * 0.30
    r_str = max(R_P * 1.35, 18.0)
    h_str = max(58.0, R_TR * 1.15)
    o_str = CYLINDER(s, R=r_str, H=h_str, O=0.0).rotateY(135.0).translate((x_str, 0.0, 0.0))
    o_main.uniteWith(o_str)
    o_str.erase()

    # 4. 中心疏水阀主体模块（立式圆筒腔体 + 上顶盖法兰 + 底部排污堵头）
    h_trap_down = max(95.0, D_TRAP * 1.35)
    h_trap_up = max(36.0, R_P * 1.8)
    o_trap = CYLINDER(s, R=R_TR, H=h_trap_down + h_trap_up, O=0.0).translate((0.0, 0.0, -h_trap_down))
    o_main.uniteWith(o_trap)
    o_trap.erase()
    o_tcap = CYLINDER(s, R=R_TR * 1.16, H=max(16.0, C_FL * 0.9), O=0.0).translate((0.0, 0.0, h_trap_up - 4.0))
    o_main.uniteWith(o_tcap)
    o_tcap.erase()

    # 5. 下游内置止回阀阀体凸台
    x_chk = half_l * 0.30
    o_chk = CYLINDER(s, R=max(R_P * 1.5, 20.0), H=max(48.0, L_TOTAL * 0.09), O=0.0).rotateY(90.0).translate(
        (x_chk - max(24.0, L_TOTAL * 0.045), 0.0, 0.0)
    )
    o_main.uniteWith(o_chk)
    o_chk.erase()

    # 6. 上方旁路回路管 + 旁路截止阀 + 旁路/检测三通法兰出口 (Port 3, Z = H_BYP, dir = (0, 0, 1))
    z_loop = H_BYP * 0.68
    r_byp = max(R_P * 0.85, 10.0)
    x_bl = -half_l * 0.80
    x_br = half_l * 0.80
    for xb in (x_bl, x_br):
        o_ris = CYLINDER(s, R=r_byp, H=z_loop + R_P * 0.5, O=0.0).translate((xb, 0.0, -R_P * 0.25))
        o_main.uniteWith(o_ris)
        o_ris.erase()
    o_btop = CYLINDER(s, R=r_byp, H=(x_br - x_bl) + 2.0 * r_byp, O=0.0).rotateY(90.0).translate(
        (x_bl - r_byp, 0.0, z_loop)
    )
    o_main.uniteWith(o_btop)
    o_btop.erase()

    # 旁路截止阀（位于旁路横管 -X 侧）
    o_bv = CYLINDER(s, R=r_byp * 1.7, H=max(42.0, r_byp * 3.2), O=0.0).rotateY(90.0).translate(
        (-half_l * 0.35 - max(21.0, r_byp * 1.6), 0.0, z_loop)
    )
    o_main.uniteWith(o_bv)
    o_bv.erase()

    # 旁路/排空检测分支接口（位于 X=0，顶面精确位于 Z = H_BYP）
    r_bfl = max(r_byp + 26.0, R_FL * 0.85)
    t_bfl = max(14.0, C_FL * 0.85)
    o_bn = CYLINDER(s, R=r_byp, H=(H_BYP - z_loop) + r_byp * 0.5, O=0.0).translate((0.0, 0.0, z_loop - r_byp * 0.5))
    o_main.uniteWith(o_bn)
    o_bn.erase()
    o_bfl = CYLINDER(s, R=r_bfl, H=t_bfl, O=0.0).translate((0.0, 0.0, H_BYP - t_bfl))
    o_main.uniteWith(o_bfl)
    o_bfl.erase()

    # 3 个法兰端口：Port1 入口(-X)，Port2 出口(+X)，Port3 旁路/检测口(+Z)
    o_main.setColor(155)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, H_BYP), (0.0, 0.0, 1.0))

    s.setLinearDimension('L_TOTAL', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_BYP', (0.0, 0.0, 0.0), (0.0, 0.0, H_BYP))
