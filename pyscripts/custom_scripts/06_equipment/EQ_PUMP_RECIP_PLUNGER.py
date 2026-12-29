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
          TooltipShort=u"卧式三柱塞高压往复泵 (API 674)",
          TooltipLong=u"API 674 高压进料用卧式三柱塞往复泵，含公共底座、曲轴箱动力端、三联高压液力端、立式稳压蓄能罐、驱动电机与吸/排法兰",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"往复柱塞泵主要几何参数")
@param(L_BASE=LENGTH, TooltipShort=u"底座长度", TooltipLong=u"撬装底座总长 L_BASE (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底座宽度", TooltipLong=u"撬装底座总宽 W_BASE (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"机组总高", TooltipLong=u"底座底面至稳压罐顶端总高 H_TOT (mm)", Ask4Dist=True)
@param(D_SUC=LENGTH, TooltipShort=u"吸入口外径", TooltipLong=u"低压吸入口接管外径 D_SUC (mm)")
@param(D_DIS=LENGTH, TooltipShort=u"排出口外径", TooltipLong=u"高压排出口接管外径 D_DIS (mm)")
def EQ_PUMP_RECIP_PLUNGER(
    s,
    L_BASE=2200.0,
    W_BASE=1200.0,
    H_TOT=1450.0,
    D_SUC=114.3,
    D_DIS=60.3,
    ID=u"EQ_PUMP_RECIP_PLUNGER",
    **kw
):
    u"""API 674 卧式三柱塞高压往复泵 (底面 Z=0, 中心在 XY 原点)。"""
    L_BASE = max(1200.0, float(L_BASE))
    W_BASE = max(700.0, float(W_BASE))
    H_TOT = max(800.0, float(H_TOT))
    D_SUC = max(32.0, float(D_SUC))
    D_DIS = max(20.0, float(D_DIS))

    h_base = 120.0
    o_main = CORNERBOX(s, L=L_BASE, W=W_BASE, H=h_base).translate((-L_BASE / 2.0, -W_BASE / 2.0, 0.0))

    # 1. 曲轴箱动力端 + 电机（+X 侧）
    o_crank = CORNERBOX(s, L=L_BASE * 0.32, W=W_BASE * 0.62, H=480.0).translate((-L_BASE * 0.12, -W_BASE * 0.31, h_base))
    o_main.uniteWith(o_crank)
    o_crank.erase()

    o_mot = CYLINDER(s, R=210.0, H=L_BASE * 0.28, O=0.0).rotateY(90.0).translate((L_BASE * 0.18, 0.0, h_base + 260.0))
    o_main.uniteWith(o_mot)
    o_mot.erase()
    o_mf = CORNERBOX(s, L=L_BASE * 0.24, W=340.0, H=260.0).translate((L_BASE * 0.20, -170.0, h_base))
    o_main.uniteWith(o_mf)
    o_mf.erase()

    # 2. 高压三联液力端（-X 侧）+ 顶部脉动阻尼稳压罐
    x_flend = -L_BASE * 0.32
    o_flend = CORNERBOX(s, L=L_BASE * 0.24, W=W_BASE * 0.58, H=380.0).translate((x_flend - L_BASE * 0.12, -W_BASE * 0.29, h_base + 60.0))
    o_main.uniteWith(o_flend)
    o_flend.erase()
    o_damp = CYLINDER(s, R=130.0, H=H_TOT - (h_base + 420.0), O=0.0).translate((x_flend, 0.0, h_base + 420.0))
    o_main.uniteWith(o_damp)
    o_damp.erase()

    # 3. 吸入口 (-X 端) 与高压排出口 (+Z 液力端顶)
    x_suc = -L_BASE / 2.0 - 120.0
    z_suc = h_base + 240.0
    o_suc = CYLINDER(s, R=D_SUC / 2.0, H=abs(x_suc - x_flend), O=0.0).rotateY(90.0).translate((x_suc, 0.0, z_suc))
    o_main.uniteWith(o_suc)
    o_suc.erase()

    y_dis = W_BASE * 0.29 + 140.0
    z_dis = h_base + 320.0
    o_dis = CYLINDER(s, R=D_DIS / 2.0, H=y_dis, O=0.0).rotateX(-90.0).translate((x_flend, 0.0, z_dis))
    o_main.uniteWith(o_dis)
    o_dis.erase()

    o_main.setColor(147)
    s.setPoint((x_suc, 0.0, z_suc), (-1.0, 0.0, 0.0))
    s.setPoint((x_flend, y_dis, z_dis), (0.0, 1.0, 0.0))
    s.setLinearDimension('L_BASE', (-L_BASE / 2.0, 0.0, 0.0), (L_BASE / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_BASE', (0.0, -W_BASE / 2.0, 0.0), (0.0, W_BASE / 2.0, 0.0))
    s.setLinearDimension('H_TOT', (x_flend, 0.0, 0.0), (x_flend, 0.0, H_TOT))
