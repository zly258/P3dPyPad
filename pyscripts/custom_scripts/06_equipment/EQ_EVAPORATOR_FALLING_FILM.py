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

@activate(Group="Equipment",
          TooltipShort=u"立式降膜蒸发器与强制循环蒸发器",
          TooltipLong=u"《化工工艺设计手册》立式降膜蒸发器与强制循环蒸发器成套单元，含立式加热室、旁侧汽液分离室、底部循环连通管及 4 个工艺接口",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"蒸发器主要几何参数")
@param(D_HEAT=LENGTH, TooltipShort=u"加热室直径", TooltipLong=u"立式管壳加热室外径 D_HEAT (mm)")
@param(D_SEP=LENGTH, TooltipShort=u"分离室直径", TooltipLong=u"汽液分离室外径 D_SEP (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"设备总高", TooltipLong=u"地面(Z=0)至顶部二次蒸汽出口总高 H_TOT (mm)", Ask4Dist=True)
@param(W_SPAN=LENGTH, TooltipShort=u"双筒中心距", TooltipLong=u"加热室与分离室中心距 W_SPAN (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"工艺口外径", TooltipLong=u"主要进出料/蒸汽接口外径 D_NOZ (mm)")
def EQ_EVAPORATOR_FALLING_FILM(
    s,
    D_HEAT=900.0,
    D_SEP=1400.0,
    H_TOT=7500.0,
    W_SPAN=1650.0,
    D_NOZ=273.0,
    ID=u"EQ_EVAPORATOR_FALLING_FILM",
    **kw
):
    u"""立式降膜/强制循环蒸发器 (地面 Z=0, 加热室在 -X, 分离室在 +X)。"""
    D_HEAT = max(400.0, float(D_HEAT))
    D_SEP = max(500.0, float(D_SEP))
    H_TOT = max(3500.0, float(H_TOT))
    W_SPAN = max((D_HEAT + D_SEP) * 0.65, float(W_SPAN))
    D_NOZ = max(80.0, float(D_NOZ))

    x_h = -W_SPAN * 0.5
    x_s = W_SPAN * 0.5

    # 1. 加热室（-X 侧）+ 支撑裙/腿
    o_main = CYLINDER(s, R=D_HEAT / 2.0, H=H_TOT * 0.68, O=0.0).translate((x_h, 0.0, 1200.0))
    o_hleg = CYLINDER(s, R=D_HEAT * 0.42, H=1220.0, O=0.0).translate((x_h, 0.0, 0.0))
    o_main.uniteWith(o_hleg)
    o_hleg.erase()

    # 2. 分离室（+X 侧）+ 封头 + 支撑腿
    z_s_bot = 1400.0
    h_sep = H_TOT - z_s_bot - 400.0
    o_sep = CYLINDER(s, R=D_SEP / 2.0, H=h_sep, O=0.0).translate((x_s, 0.0, z_s_bot))
    o_main.uniteWith(o_sep)
    o_sep.erase()
    o_sh = ELLIPSOIDHEAD(s, R=D_SEP / 2.0).translate((x_s, 0.0, z_s_bot + h_sep - 2.0))
    o_main.uniteWith(o_sh)
    o_sh.erase()
    o_sleg = CYLINDER(s, R=D_SEP * 0.42, H=z_s_bot + 20.0, O=0.0).translate((x_s, 0.0, 0.0))
    o_main.uniteWith(o_sleg)
    o_sleg.erase()

    # 3. 顶部与底部循环连通管
    o_tie1 = CYLINDER(s, R=D_NOZ * 0.65, H=W_SPAN, O=0.0).rotateY(90.0).translate((x_h, 0.0, 2200.0))
    o_main.uniteWith(o_tie1)
    o_tie1.erase()
    o_tie2 = CYLINDER(s, R=D_NOZ * 0.65, H=W_SPAN, O=0.0).rotateY(90.0).translate((x_h, 0.0, H_TOT * 0.65))
    o_main.uniteWith(o_tie2)
    o_tie2.erase()

    # 4. 4 个接口（加热室进料、加热蒸汽、分离室二次蒸汽顶口、底部浓缩液出口）
    # o_in 顶部端面在 1200 + H_TOT*0.68 - 20 + 250 = ... + 230，
    # 端口原值 +200 比端面低 30 mm（在接管里），改到端面高度
    z_in = 1200.0 + H_TOT * 0.68 + 230.0
    o_in = CYLINDER(s, R=D_NOZ / 2.0, H=250.0, O=0.0).translate((x_h, 0.0, 1200.0 + H_TOT * 0.68 - 20.0))
    o_main.uniteWith(o_in)
    o_in.erase()

    x_stm = x_h - D_HEAT / 2.0 - 220.0
    o_stm = CYLINDER(s, R=D_NOZ / 2.0, H=240.0, O=0.0).rotateY(90.0).translate((x_stm, 0.0, H_TOT * 0.58))
    o_main.uniteWith(o_stm)
    o_stm.erase()

    o_vap = CYLINDER(s, R=D_NOZ * 0.75, H=450.0, O=0.0).translate((x_s, 0.0, H_TOT - 450.0))
    o_main.uniteWith(o_vap)
    o_vap.erase()

    x_out = x_s + D_SEP / 2.0 + 220.0
    o_out = CYLINDER(s, R=D_NOZ * 0.42, H=240.0, O=0.0).rotateY(90.0).translate((x_s + D_SEP / 2.0 - 20.0, 0.0, z_s_bot + 260.0))
    o_main.uniteWith(o_out)
    o_out.erase()

    o_main.setColor(155)

    # v3 refinement: falling-film column stiffening bands
    _v3_er = D_HEAT * 0.5
    _v3_er2 = D_SEP * 0.5
    _v3_b = CYLINDER(s, R=_v3_er * 1.06, H=max(32.0, H_TOT * 0.008), O=_v3_er * 0.98).translate((-W_SPAN * 0.5, 0.0, H_TOT * 0.42))
    _v3_b2 = CYLINDER(s, R=_v3_er2 * 1.05, H=max(36.0, H_TOT * 0.009), O=_v3_er2 * 0.98).translate((W_SPAN * 0.5, 0.0, H_TOT * 0.62))
    _v3_b.uniteWith(_v3_b2); _v3_b2.erase()
    _v3_b.setColor(252)

    s.setPoint((x_h, 0.0, z_in), (0.0, 0.0, 1.0))
    s.setPoint((x_stm, 0.0, H_TOT * 0.58), (-1.0, 0.0, 0.0))
    s.setPoint((x_s, 0.0, H_TOT), (0.0, 0.0, 1.0))
    s.setPoint((x_out, 0.0, z_s_bot + 260.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (x_s, 0.0, 0.0), (x_s, 0.0, H_TOT))
    s.setLinearDimension('W_SPAN', (x_h, 0.0, 2200.0), (x_s, 0.0, 2200.0))
