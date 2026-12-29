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
          TooltipShort=u"螺杆泵/齿轮泵 (API 676 / GB/T 10886)",
          TooltipLong=u"API 676 / GB/T 10886 卧式双/三螺杆泵与外啮合齿轮泵，含公共槽钢底座、驱动电机、联轴器护罩、卧式泵体及左右吸入口/排出口法兰",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"螺杆泵/齿轮泵主要几何参数")
@param(L_BASE=LENGTH, TooltipShort=u"底座长度", TooltipLong=u"公共钢底座总长 L_BASE (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底座宽度", TooltipLong=u"公共钢底座总宽 W_BASE (mm)", Ask4Dist=True)
@param(H_CEN=LENGTH, TooltipShort=u"泵中心高", TooltipLong=u"底座底面至泵轴中心线高度 H_CEN (mm)", Ask4Dist=True)
@param(D_SUC=LENGTH, TooltipShort=u"吸入口外径", TooltipLong=u"吸入接管公称外径 D_SUC (mm)")
@param(D_DIS=LENGTH, TooltipShort=u"排出口外径", TooltipLong=u"排出接管公称外径 D_DIS (mm)")
@param(D_FL_SUC=LENGTH, TooltipShort=u"吸入法兰外径", TooltipLong=u"吸入口法兰外径 D_FL_SUC (mm)")
@param(D_FL_DIS=LENGTH, TooltipShort=u"排出法兰外径", TooltipLong=u"排出口法兰外径 D_FL_DIS (mm)")
@param(H_NOZ=LENGTH, TooltipShort=u"法兰中心高", TooltipLong=u"底座底面至顶面进出口法兰面高度 H_NOZ (mm)")
def EQ_PUMP_SCREW_GEAR(
    s,
    L_BASE=1450.0,
    W_BASE=520.0,
    H_CEN=280.0,
    D_SUC=114.3,
    D_DIS=88.9,
    D_FL_SUC=220.0,
    D_FL_DIS=200.0,
    H_NOZ=520.0,
    ID=u"EQ_PUMP_SCREW_GEAR",
    **kw
):
    u"""螺杆泵/齿轮泵 (底面 Z=0, 泵组中心沿 X 轴, 泵头在 -X 侧, 电机在 +X 侧)。"""
    L_BASE = max(700.0, float(L_BASE))
    W_BASE = max(300.0, float(W_BASE))
    H_CEN = max(140.0, float(H_CEN))
    D_SUC = max(25.0, float(D_SUC))
    D_DIS = max(25.0, float(D_DIS))
    D_FL_SUC = max(D_SUC + 40.0, float(D_FL_SUC))
    D_FL_DIS = max(D_DIS + 40.0, float(D_FL_DIS))
    H_NOZ = max(H_CEN + 120.0, float(H_NOZ))

    h_base = 80.0
    o_main = CORNERBOX(s, L=L_BASE, W=W_BASE, H=h_base).translate((-L_BASE / 2.0, -W_BASE / 2.0, 0.0))

    # 1. 泵体（含支脚）位于 -X 侧
    pump_x = -L_BASE * 0.25
    pump_l = L_BASE * 0.34
    r_pump = max(85.0, W_BASE * 0.28)
    o_pump = CYLINDER(s, R=r_pump, H=pump_l, O=0.0).rotateY(90.0).translate((pump_x - pump_l / 2.0, 0.0, H_CEN))
    o_main.uniteWith(o_pump)
    o_pump.erase()
    o_pfoot = CORNERBOX(s, L=pump_l * 0.8, W=r_pump * 1.4, H=H_CEN - h_base + 10.0).translate((pump_x - pump_l * 0.4, -r_pump * 0.7, h_base - 5.0))
    o_main.uniteWith(o_pfoot)
    o_pfoot.erase()

    # 2. 联轴器护罩 + 电机位于 +X 侧
    mot_x = L_BASE * 0.22
    mot_l = L_BASE * 0.38
    r_mot = max(100.0, W_BASE * 0.32)
    o_coup = CYLINDER(s, R=r_pump * 0.55, H=L_BASE * 0.16, O=0.0).rotateY(90.0).translate((pump_x + pump_l / 2.0 - 5.0, 0.0, H_CEN))
    o_main.uniteWith(o_coup)
    o_coup.erase()
    o_mot = CYLINDER(s, R=r_mot, H=mot_l, O=0.0).rotateY(90.0).translate((mot_x - mot_l / 2.0, 0.0, H_CEN))
    o_main.uniteWith(o_mot)
    o_mot.erase()
    o_mfoot = CORNERBOX(s, L=mot_l * 0.8, W=r_mot * 1.4, H=H_CEN - h_base + 10.0).translate((mot_x - mot_l * 0.4, -r_mot * 0.7, h_base - 5.0))
    o_main.uniteWith(o_mfoot)
    o_mfoot.erase()

    # 3. 顶部吸入口 & 排出口法兰（沿泵体两侧/前后偏置引出向上）
    x_suc = pump_x - pump_l * 0.24
    x_dis = pump_x + pump_l * 0.24
    for px, d_n, d_fl in ((x_suc, D_SUC, D_FL_SUC), (x_dis, D_DIS, D_FL_DIS)):
        o_noz = CYLINDER(s, R=d_n / 2.0, H=H_NOZ - H_CEN, O=0.0).translate((px, 0.0, H_CEN))
        o_main.uniteWith(o_noz)
        o_noz.erase()
        o_fl = CYLINDER(s, R=d_fl / 2.0, H=20.0, O=0.0).translate((px, 0.0, H_NOZ - 20.0))
        o_main.uniteWith(o_fl)
        o_fl.erase()

    o_main.setColor(147)
    s.setPoint((x_suc, 0.0, H_NOZ), (0.0, 0.0, 1.0))
    s.setPoint((x_dis, 0.0, H_NOZ), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_BASE', (-L_BASE / 2.0, 0.0, 0.0), (L_BASE / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_BASE', (0.0, -W_BASE / 2.0, 0.0), (0.0, W_BASE / 2.0, 0.0))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
