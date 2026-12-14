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

@activate(Group="Valve",
          TooltipShort=u"压力自密封高压闸阀/截止阀 (Class 900~2500)",
          TooltipLong=u"ASME B16.34 / NB/T 47044 电站与加氢装置用 Pressure Seal 压力自紧阀盖高压闸阀/截止阀，含厚壁对焊/RTJ端、无螺栓自紧上阀盖筒体与重型 OS&Y 支架",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"压力自密封高压阀门主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"端面至端面结构长度 L_FACE (mm)", Ask4Dist=True)
@param(D_BODY=LENGTH, TooltipShort=u"阀体颈径", TooltipLong=u"压力自紧阀盖圆筒外径 D_BODY (mm)")
@param(H_OPEN=LENGTH, TooltipShort=u"全开总高", TooltipLong=u"流道中心至明杆顶端全开高度 H_OPEN (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 D_HW (mm)", Ask4Dist=True)
def VALVE_PRESSURE_SEAL_GATE_GLOBE(
    s,
    D=168.3,
    L_FACE=610.0,
    D_BODY=280.0,
    H_OPEN=920.0,
    D_HW=450.0,
    ID=u"VALVE_PRESSURE_SEAL_GATE_GLOBE",
    **kw
):
    u"""Pressure Seal 压力自密封高压闸阀/截止阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(40.0, float(D))
    L_FACE = max(200.0, float(L_FACE))
    D_BODY = max(D + 40.0, float(D_BODY))
    H_OPEN = max(350.0, float(H_OPEN))
    D_HW = max(200.0, float(D_HW))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_body = D_BODY / 2.0
    r_hw = D_HW / 2.0

    # 1. 厚壁流道管体 + 底部圆筒阀体 + 无螺栓压力自紧上阀盖圆筒
    o_main = CYLINDER(s, R=r_p * 1.25, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    z_bot = -max(r_p * 1.6, 120.0)
    z_bon = max(r_p * 2.2, 220.0)
    o_cyl = CYLINDER(s, R=r_body, H=z_bon - z_bot, O=0.0).translate((0.0, 0.0, z_bot))
    o_main.uniteWith(o_cyl)
    o_cyl.erase()

    # 自紧锁紧环（无中法兰螺栓特征）
    o_ring = CYLINDER(s, R=r_body * 1.08, H=28.0, O=0.0).translate((0.0, 0.0, z_bon - 28.0))
    o_main.uniteWith(o_ring)
    o_ring.erase()

    # 2. 重型支架 + 阀杆 + 手轮
    z_hw = H_OPEN - max(80.0, D * 0.5)
    leg_w = max(20.0, r_p * 0.25)
    leg_x = max(40.0, r_body * 0.48)
    for sx in (-1.0, 1.0):
        o_leg = CORNERBOX(s, L=leg_w, W=leg_w * 1.3, H=z_hw - z_bon + 12.0).translate((sx * leg_x - leg_w / 2.0, -leg_w * 0.65, z_bon - 6.0))
        o_main.uniteWith(o_leg)
        o_leg.erase()
    o_top = CORNERBOX(s, L=leg_x * 2.0 + leg_w * 1.6, W=leg_w * 2.0, H=30.0).translate((-leg_x - leg_w * 0.8, -leg_w, z_hw - 15.0))
    o_main.uniteWith(o_top)
    o_top.erase()
    o_stem = CYLINDER(s, R=max(12.0, r_p * 0.18), H=H_OPEN - z_bon, O=0.0).translate((0.0, 0.0, z_bon))
    o_main.uniteWith(o_stem)
    o_stem.erase()

    o_rim = TORUS(s, R1=r_hw, R2=max(10.0, r_hw * 0.065)).translate((0.0, 0.0, z_hw))
    o_main.uniteWith(o_rim)
    o_rim.erase()
    for ang in (0.0, 90.0):
        o_sp = CYLINDER(s, R=max(7.0, r_hw * 0.045), H=r_hw * 2.0, O=0.0).rotateY(90.0).rotateZ(ang).translate((-r_hw * math.cos(math.radians(ang)), -r_hw * math.sin(math.radians(ang)), z_hw))
        o_main.uniteWith(o_sp)
        o_sp.erase()

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_OPEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_OPEN))
    s.setLinearDimension('D_HW', (0.0, -r_hw, z_hw), (0.0, r_hw, z_hw))
