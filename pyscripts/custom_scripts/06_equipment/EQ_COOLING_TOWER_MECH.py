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
          TooltipShort=u"机械通风冷却塔 (GB/T 7190 逆流/横流)",
          TooltipLong=u"GB/T 7190 工业循环水机械通风逆流/横流冷却塔，含集水池底座、百叶窗进风段、填料塔体、风机风筒及循环水上水/回水接口",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"机械通风冷却塔主要几何参数")
@param(L_TOWER=LENGTH, TooltipShort=u"塔体长度", TooltipLong=u"冷却塔单格/组合长度 L_TOWER (mm)", Ask4Dist=True)
@param(W_TOWER=LENGTH, TooltipShort=u"塔体宽度", TooltipLong=u"冷却塔宽度 W_TOWER (mm)", Ask4Dist=True)
@param(H_TOWER=LENGTH, TooltipShort=u"冷却塔总高", TooltipLong=u"水池底面至风机风筒顶端总高度 H_TOWER (mm)", Ask4Dist=True)
@param(D_PIPE=LENGTH, TooltipShort=u"循环水管径", TooltipLong=u"进水/回水接管外径 D_PIPE (mm)")
def EQ_COOLING_TOWER_MECH(
    s,
    L_TOWER=6000.0,
    W_TOWER=5200.0,
    H_TOWER=6800.0,
    D_PIPE=323.9,
    ID=u"EQ_COOLING_TOWER_MECH",
    **kw
):
    u"""机械通风冷却塔 (底面 Z=0, 中心在 XY 原点)。"""
    L_TOWER = max(2200.0, float(L_TOWER))
    W_TOWER = max(2200.0, float(W_TOWER))
    H_TOWER = max(3000.0, float(H_TOWER))
    D_PIPE = max(100.0, float(D_PIPE))

    h_basin = 800.0
    h_stack = min(1400.0, H_TOWER * 0.22)
    h_body = H_TOWER - h_basin - h_stack

    # 1. 集水池 + 塔体主体 + 顶部风机风筒
    o_main = CORNERBOX(s, L=L_TOWER, W=W_TOWER, H=h_basin).translate((-L_TOWER / 2.0, -W_TOWER / 2.0, 0.0))
    o_body = CORNERBOX(s, L=L_TOWER * 0.94, W=W_TOWER * 0.94, H=h_body + 20.0).translate((-L_TOWER * 0.47, -W_TOWER * 0.47, h_basin - 10.0))
    o_main.uniteWith(o_body)
    o_body.erase()

    r_fan = min(L_TOWER, W_TOWER) * 0.34
    o_fan = CYLINDER(s, R=r_fan, H=h_stack + 20.0, O=r_fan * 0.88).translate((0.0, 0.0, h_basin + h_body - 20.0))
    o_main.uniteWith(o_fan)
    o_fan.erase()

    # 2. 循环水上水口（上部 +X 侧）+ 底部回水口（下部 +X 侧）
    x_p = L_TOWER * 0.47 + 280.0
    z_in = h_basin + h_body * 0.72
    z_out = h_basin * 0.5
    o_in = CYLINDER(s, R=D_PIPE / 2.0, H=300.0, O=0.0).rotateY(90.0).translate((L_TOWER * 0.47 - 20.0, 0.0, z_in))
    o_main.uniteWith(o_in)
    o_in.erase()
    o_out = CYLINDER(s, R=D_PIPE / 2.0, H=300.0, O=0.0).rotateY(90.0).translate((L_TOWER * 0.5 - 20.0, 0.0, z_out))
    o_main.uniteWith(o_out)
    o_out.erase()

    s.setPoint((x_p, 0.0, z_in), (1.0, 0.0, 0.0))
    s.setPoint((L_TOWER * 0.5 + 280.0, 0.0, z_out), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_TOWER', (-L_TOWER / 2.0, 0.0, 0.0), (L_TOWER / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_TOWER', (0.0, -W_TOWER / 2.0, 0.0), (0.0, W_TOWER / 2.0, 0.0))
    s.setLinearDimension('H_TOWER', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOWER))
