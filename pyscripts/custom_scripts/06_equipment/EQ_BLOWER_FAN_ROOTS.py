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
          TooltipShort=u"离心通风机与三叶罗茨鼓风机 (GB/T 1236 / JB/T 8941)",
          TooltipLong=u"GB/T 1236 蜗壳式离心通风机与 JB/T 8941 三叶罗茨鼓风机（含消音器、公共底座、电机与吸/排风口）",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"风机与鼓风机主要几何参数")
@param(D_VOL=LENGTH, TooltipShort=u"蜗壳/机壳直径", TooltipLong=u"蜗壳或风机机壳包络直径 D_VOL (mm)")
@param(W_VOL=LENGTH, TooltipShort=u"风机宽度", TooltipLong=u"风机轴向宽度 W_VOL (mm)")
@param(H_CEN=LENGTH, TooltipShort=u"主轴中心高", TooltipLong=u"底座底面至风机叶轮轴心高度 H_CEN (mm)", Ask4Dist=True)
@param(D_IN=LENGTH, TooltipShort=u"进风口直径", TooltipLong=u"侧向轴向进风口外径 D_IN (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"出风口直径", TooltipLong=u"切向顶部出风口直径/当量边长 D_OUT (mm)")
@param(H_OUT=LENGTH, TooltipShort=u"出风口高度", TooltipLong=u"底座底面至出风口法兰面总高 H_OUT (mm)", Ask4Dist=True)
def EQ_BLOWER_FAN_ROOTS(
    s,
    D_VOL=1100.0,
    W_VOL=520.0,
    H_CEN=720.0,
    D_IN=450.0,
    D_OUT=400.0,
    H_OUT=1450.0,
    ID=u"EQ_BLOWER_FAN_ROOTS",
    **kw
):
    u"""离心通风机/罗茨鼓风机 (底面 Z=0, 进风口朝 -X, 电机在 +X, 出风口朝 +Z)。"""
    D_VOL = max(400.0, float(D_VOL))
    W_VOL = max(200.0, float(W_VOL))
    H_CEN = max(D_VOL * 0.55, float(H_CEN))
    D_IN = max(150.0, min(D_VOL * 0.75, float(D_IN)))
    D_OUT = max(120.0, min(D_VOL * 0.75, float(D_OUT)))
    H_OUT = max(H_CEN + D_VOL * 0.55, float(H_OUT))

    r_vol = D_VOL / 2.0
    h_base = 100.0
    l_base = W_VOL + 850.0
    o_main = CORNERBOX(s, L=l_base, W=D_VOL * 0.95, H=h_base).translate((-W_VOL * 0.6, -D_VOL * 0.475, 0.0))

    # 1. 蜗壳主体 + 支撑架
    x_fan = -W_VOL * 0.1
    o_vol = CYLINDER(s, R=r_vol, H=W_VOL, O=0.0).rotateY(90.0).translate((x_fan - W_VOL / 2.0, 0.0, H_CEN))
    o_main.uniteWith(o_vol)
    o_vol.erase()
    o_ped = CORNERBOX(s, L=W_VOL * 0.85, W=D_VOL * 0.7, H=H_CEN - h_base).translate((x_fan - W_VOL * 0.425, -D_VOL * 0.35, h_base))
    o_main.uniteWith(o_ped)
    o_ped.erase()

    # 2. 驱动电机 (+X 侧)
    o_mot = CYLINDER(s, R=210.0, H=520.0, O=0.0).rotateY(90.0).translate((x_fan + W_VOL / 2.0 + 120.0, 0.0, H_CEN))
    o_main.uniteWith(o_mot)
    o_mot.erase()
    o_mped = CORNERBOX(s, L=480.0, W=360.0, H=H_CEN - h_base).translate((x_fan + W_VOL / 2.0 + 140.0, -180.0, h_base))
    o_main.uniteWith(o_mped)
    o_mped.erase()

    # 3. 进风口 (-X 侧) + 切向出风口 (+Z 顶)
    x_in = x_fan - W_VOL / 2.0 - 160.0
    o_in = CYLINDER(s, R=D_IN / 2.0, H=180.0, O=0.0).rotateY(90.0).translate((x_in, 0.0, H_CEN))
    o_main.uniteWith(o_in)
    o_in.erase()

    y_out = r_vol * 0.55
    o_out = CORNERBOX(s, L=D_OUT, W=D_OUT, H=H_OUT - H_CEN).translate((x_fan - D_OUT / 2.0, y_out - D_OUT / 2.0, H_CEN))
    o_main.uniteWith(o_out)
    o_out.erase()

    s.setPoint((x_in, 0.0, H_CEN), (-1.0, 0.0, 0.0))
    s.setPoint((x_fan, y_out, H_OUT), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
    s.setLinearDimension('H_OUT', (x_fan, y_out, 0.0), (x_fan, y_out, H_OUT))
