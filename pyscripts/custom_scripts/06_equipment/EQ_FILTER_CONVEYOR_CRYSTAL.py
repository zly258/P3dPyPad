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
          TooltipShort=u"固液分离/结晶与粉体输送成套设备",
          TooltipLong=u"《化工设备设计全书》带式真空过滤机、烛式密闭过滤器、OSLO/DTB 结晶器及螺旋输送机/星型卸料阀通用成套设备",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"固液分离/结晶/输送设备主要几何参数")
@param(L_UNIT=LENGTH, TooltipShort=u"机身长度", TooltipLong=u"设备机架或螺旋输送总长度 L_UNIT (mm)", Ask4Dist=True)
@param(W_UNIT=LENGTH, TooltipShort=u"机身宽度", TooltipLong=u"设备机架宽度 W_UNIT (mm)", Ask4Dist=True)
@param(H_UNIT=LENGTH, TooltipShort=u"机身高度", TooltipLong=u"地面(Z=0)至设备顶部高度 H_UNIT (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"接管外径", TooltipLong=u"进出料/抽真空接管外径 D_NOZ (mm)")
def EQ_FILTER_CONVEYOR_CRYSTAL(
    s,
    L_UNIT=4500.0,
    W_UNIT=1400.0,
    H_UNIT=1650.0,
    D_NOZ=168.3,
    ID=u"EQ_FILTER_CONVEYOR_CRYSTAL",
    **kw
):
    u"""固液分离/结晶/输送设备 (地面 Z=0, 中心在 XY 原点)。"""
    L_UNIT = max(1200.0, float(L_UNIT))
    W_UNIT = max(500.0, float(W_UNIT))
    H_UNIT = max(800.0, float(H_UNIT))
    D_NOZ = max(50.0, float(D_NOZ))

    h_leg = H_UNIT * 0.48
    h_box = H_UNIT - h_leg - 120.0
    o_main = CORNERBOX(s, L=L_UNIT, W=W_UNIT, H=h_box).translate((-L_UNIT / 2.0, -W_UNIT / 2.0, h_leg))

    for sx in (-0.44, 0.0, 0.44):
        for sy in (-0.42, 0.42):
            o_l = CORNERBOX(s, L=110.0, W=110.0, H=h_leg + 20.0).translate((L_UNIT * sx - 55.0, W_UNIT * sy - 55.0, 0.0))
            o_main.uniteWith(o_l)
            o_l.erase()

    # 顶部进料口 + 侧向抽滤口 + 末端卸料口
    x_in = -L_UNIT * 0.38
    z_top = h_leg + h_box + 150.0
    o_in = CYLINDER(s, R=D_NOZ / 2.0, H=160.0, O=0.0).translate((x_in, 0.0, h_leg + h_box - 10.0))
    o_main.uniteWith(o_in)
    o_in.erase()

    # o_vac 长 160、自 -W_UNIT/2 向 -Y 伸出 → 端面在 -W_UNIT/2 - 160（原来 -150 差 10 mm）
    y_vac = -W_UNIT / 2.0 - 160.0
    z_mid = h_leg + h_box * 0.45
    o_vac = CYLINDER(s, R=D_NOZ * 0.42, H=160.0, O=0.0).rotateX(90.0).translate((0.0, -W_UNIT / 2.0, z_mid))
    o_main.uniteWith(o_vac)
    o_vac.erase()

    x_out = L_UNIT * 0.42
    z_out = h_leg - 150.0
    o_out = CYLINDER(s, R=D_NOZ * 0.55, H=170.0, O=0.0).translate((x_out, 0.0, z_out))
    o_main.uniteWith(o_out)
    o_out.erase()

    o_main.setColor(155)
    s.setPoint((x_in, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setPoint((0.0, y_vac, z_mid), (0.0, -1.0, 0.0))
    s.setPoint((x_out, 0.0, z_out), (0.0, 0.0, -1.0))
    s.setLinearDimension('L_UNIT', (-L_UNIT / 2.0, 0.0, h_leg), (L_UNIT / 2.0, 0.0, h_leg))
    s.setLinearDimension('W_UNIT', (0.0, -W_UNIT / 2.0, h_leg), (0.0, W_UNIT / 2.0, h_leg))
    s.setLinearDimension('H_UNIT', (0.0, 0.0, 0.0), (0.0, 0.0, h_leg + h_box))
