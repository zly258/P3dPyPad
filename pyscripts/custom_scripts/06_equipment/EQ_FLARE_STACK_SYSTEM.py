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
          TooltipShort=u"高架火炬系统（含分液罐/水封罐 API 537）",
          TooltipLong=u"API 537 / SH/T 3009 石化装置高架火炬成套系统，含火炬筒体、分子封/水封罐底座、钢构塔架及火炬总管进气口",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"高架火炬系统主要几何参数")
@param(D_STACK=LENGTH, TooltipShort=u"火炬筒直径", TooltipLong=u"高架火炬立筒外径 D_STACK (mm)")
@param(H_STACK=LENGTH, TooltipShort=u"火炬总高", TooltipLong=u"地面(Z=0)至火炬燃烧头顶端总高度 H_STACK (mm)", Ask4Dist=True)
@param(D_SEAL=LENGTH, TooltipShort=u"水封罐直径", TooltipLong=u"底部水封/分液罐外径 D_SEAL (mm)")
@param(D_GAS=LENGTH, TooltipShort=u"火炬总管外径", TooltipLong=u"火炬气进气总管外径 D_GAS (mm)")
def EQ_FLARE_STACK_SYSTEM(
    s,
    D_STACK=610.0,
    H_STACK=28000.0,
    D_SEAL=2200.0,
    D_GAS=508.0,
    ID=u"EQ_FLARE_STACK_SYSTEM",
    **kw
):
    u"""高架火炬系统 (地面 Z=0, 中心沿 Z 轴)。"""
    D_STACK = max(250.0, float(D_STACK))
    H_STACK = max(8000.0, float(H_STACK))
    D_SEAL = max(D_STACK + 400.0, float(D_SEAL))
    D_GAS = max(150.0, float(D_GAS))

    r_seal = D_SEAL / 2.0
    h_seal = min(4500.0, H_STACK * 0.22)
    o_main = CYLINDER(s, R=r_seal, H=h_seal, O=0.0)
    o_stack = CYLINDER(s, R=D_STACK / 2.0, H=H_STACK - h_seal + 100.0, O=0.0).translate((0.0, 0.0, h_seal - 100.0))
    o_main.uniteWith(o_stack)
    o_stack.erase()

    # 火炬头扩大段
    o_tip = CONE(s, R1=D_STACK / 2.0, R2=D_STACK * 0.72, H=800.0, E=0.0).translate((0.0, 0.0, H_STACK - 800.0))
    o_main.uniteWith(o_tip)
    o_tip.erase()

    # 底部火炬气总管进气口 (-X 侧) + 排液口 (+X 侧)
    x_gas = -r_seal - 350.0
    z_gas = h_seal * 0.55
    o_gas = CYLINDER(s, R=D_GAS / 2.0, H=380.0, O=0.0).rotateY(90.0).translate((x_gas, 0.0, z_gas))
    o_main.uniteWith(o_gas)
    o_gas.erase()

    x_drn = r_seal + 250.0
    o_drn = CYLINDER(s, R=57.15, H=280.0, O=0.0).rotateY(90.0).translate((r_seal - 30.0, 0.0, 350.0))
    o_main.uniteWith(o_drn)
    o_drn.erase()

    o_main.setColor(157)
    s.setPoint((x_gas, 0.0, z_gas), (-1.0, 0.0, 0.0))
    s.setPoint((x_drn, 0.0, 350.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('H_STACK', (0.0, 0.0, 0.0), (0.0, 0.0, H_STACK))
