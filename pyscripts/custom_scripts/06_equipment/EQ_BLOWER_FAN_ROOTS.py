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
    h_base = max(60.0, min(120.0, D_VOL * 0.09))
    # 电机尺寸按 D_VOL / W_VOL 比例缩放，彻底消除小规格风机与硬编码电机的尺寸倒挂
    r_mot = max(75.0, min(280.0, D_VOL * 0.22))
    l_mot = max(180.0, min(720.0, max(W_VOL * 0.95, D_VOL * 0.48)))
    gap_cpl = max(70.0, min(160.0, r_mot * 0.62))
    l_base = W_VOL + gap_cpl + l_mot + max(140.0, D_VOL * 0.18)

    x_fan = -l_base * 0.22
    x_base_0 = x_fan - W_VOL * 0.5 - max(60.0, D_VOL * 0.08)
    o_skid = CORNERBOX(s, L=l_base, W=D_VOL * 0.92, H=h_base).translate((x_base_0, -D_VOL * 0.46, 0.0))
    o_ped = CORNERBOX(s, L=W_VOL * 0.84, W=D_VOL * 0.68, H=H_CEN - h_base).translate((x_fan - W_VOL * 0.42, -D_VOL * 0.34, h_base))
    o_skid.uniteWith(o_ped)
    o_ped.erase()
    x_mot_0 = x_fan + W_VOL / 2.0 + gap_cpl
    o_mped = CORNERBOX(s, L=l_mot * 0.88, W=r_mot * 1.6, H=max(20.0, H_CEN - h_base - r_mot * 0.4)).translate((x_mot_0 + l_mot * 0.06, -r_mot * 0.8, h_base))
    o_skid.uniteWith(o_mped)
    o_mped.erase()
    o_skid.setColor(252)

    # 1. 蜗壳主体 + 切向出风口 (+Z 顶)（预留法兰厚度 fl_t，消除进出口法兰共面 Z-fighting）
    fl_t = max(16.0, min(32.0, D_IN * 0.06))
    o_main = CYLINDER(s, R=r_vol, H=W_VOL, O=0.0).rotateY(90.0).translate((x_fan - W_VOL / 2.0, 0.0, H_CEN))
    x_in = x_fan - W_VOL / 2.0 - max(120.0, D_VOL * 0.14)
    o_in = CYLINDER(s, R=D_IN / 2.0, H=max(20.0, x_fan - W_VOL / 2.0 - (x_in + fl_t) + 20.0), O=0.0).rotateY(90.0).translate((x_in + fl_t, 0.0, H_CEN))
    o_main.uniteWith(o_in)
    o_in.erase()
    y_out = r_vol * 0.55
    o_out = CORNERBOX(s, L=D_OUT, W=D_OUT, H=max(20.0, H_OUT - H_CEN - fl_t)).translate((x_fan - D_OUT / 2.0, y_out - D_OUT / 2.0, H_CEN))
    o_main.uniteWith(o_out)
    o_out.erase()
    o_main.setColor(155)

    # 2. 比例缩放驱动电机 (+X 侧) + 散热筋环
    o_mot = CYLINDER(s, R=r_mot, H=l_mot, O=0.0).rotateY(90.0).translate((x_mot_0, 0.0, H_CEN))
    for i in range(4):
        fx = x_mot_0 + l_mot * (0.18 + i * 0.18)
        o_fin = CYLINDER(s, R=r_mot * 1.07, H=max(8.0, l_mot * 0.03), O=0.0).rotateY(90.0).translate((fx, 0.0, H_CEN))
        o_mot.uniteWith(o_fin)
        o_fin.erase()
    o_mot.setColor(147)

    # 3. 联轴器安全罩 (ACI 40 暖铜色)
    o_guard = CYLINDER(s, R=max(40.0, r_mot * 0.45), H=gap_cpl + 16.0, O=0.0).rotateY(90.0).translate((x_fan + W_VOL / 2.0 - 8.0, 0.0, H_CEN))
    o_guard.setColor(47)

    # 4. 进出口法兰环 (ACI 253)
    o_fl_in = CYLINDER(s, R=D_IN * 0.62, H=fl_t, O=D_IN * 0.42).rotateY(90.0).translate((x_in, 0.0, H_CEN))
    o_fl_out = CORNERBOX(s, L=D_OUT * 1.24, W=D_OUT * 1.24, H=fl_t).translate((x_fan - D_OUT * 0.62, y_out - D_OUT * 0.62, H_OUT - fl_t))
    o_fl_in.uniteWith(o_fl_out)
    o_fl_out.erase()
    o_fl_in.setColor(253)

    s.setPoint((x_in, 0.0, H_CEN), (-1.0, 0.0, 0.0))
    s.setPoint((x_fan, y_out, H_OUT), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
    s.setLinearDimension('H_OUT', (x_fan, y_out, 0.0), (x_fan, y_out, H_OUT))
