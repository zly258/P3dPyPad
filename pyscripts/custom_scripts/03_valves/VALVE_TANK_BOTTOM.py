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

from p3d_cad_ext import chamfered_cylinder

@activate(Group="Valve",
          TooltipShort=u"罐底放料阀 (HG/T 3156 / JB/T 7746)",
          TooltipLong=u"HG/T 3156 / JB/T 7746 反应釜与储罐底部放料阀（支持上展/下展式结构、45°/60° 斜向出口法兰、罐底连接法兰与手轮）",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"罐底放料阀主要几何参数")
@param(D_IN=LENGTH, TooltipShort=u"进口通径外径", TooltipLong=u"罐底进口接管外径 D_IN (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"出口管外径", TooltipLong=u"斜向放料出口管外径 D_OUT (mm)")
@param(D_FL_IN=LENGTH, TooltipShort=u"进口法兰外径", TooltipLong=u"罐底连接法兰外径 D_FL_IN (mm)")
@param(D_FL_OUT=LENGTH, TooltipShort=u"出口法兰外径", TooltipLong=u"放料出口法兰外径 D_FL_OUT (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"法兰厚度 C_FL (mm)")
@param(H_DROP=LENGTH, TooltipShort=u"阀体中心降高", TooltipLong=u"罐底法兰面至阀杆手轮底端总高 H_DROP (mm)", Ask4Dist=True)
@param(L_OUT=LENGTH, TooltipShort=u"斜出口长度", TooltipLong=u"主轴线至斜向出口法兰面距离 L_OUT (mm)", Ask4Dist=True)
@param(ANG_OUT=ANGLE, TooltipShort=u"出口倾角", TooltipLong=u"出口接管与竖直向下方向夹角 (度, 常用 45/60)")
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 D_HW (mm)", Ask4Dist=True)
def VALVE_TANK_BOTTOM(
    s,
    D_IN=114.3,
    D_OUT=88.9,
    D_FL_IN=220.0,
    D_FL_OUT=200.0,
    C_FL=20.0,
    H_DROP=420.0,
    L_OUT=220.0,
    ANG_OUT=45.0,
    D_HW=250.0,
    ID=u"VALVE_TANK_BOTTOM",
    **kw
):
    u"""罐底放料阀 (Port 1 在 (0,0,0) 朝 +Z 接釜底, 阀体沿 -Z 向下, Port 2 沿 +X/-Z 斜向引出)。"""
    D_IN = max(25.0, float(D_IN))
    D_OUT = max(20.0, float(D_OUT))
    D_FL_IN = max(D_IN + 40.0, float(D_FL_IN))
    D_FL_OUT = max(D_OUT + 40.0, float(D_FL_OUT))
    C_FL = max(12.0, float(C_FL))
    H_DROP = max(220.0, float(H_DROP))
    L_OUT = max(120.0, float(L_OUT))
    ANG_OUT = max(30.0, min(75.0, float(ANG_OUT)))
    D_HW = max(120.0, float(D_HW))

    r_in = D_IN / 2.0
    r_out = D_OUT / 2.0
    r_fl_in = D_FL_IN / 2.0
    r_fl_out = D_FL_OUT / 2.0
    r_hw = D_HW / 2.0
    z_cen = -max(C_FL + r_out + 25.0, H_DROP * 0.34)
    z_yoke = z_cen - max(60.0, H_DROP * 0.25)
    z_hw = -H_DROP + 15.0

    # 1. 罐底法兰 + 主立筒体
    o_main = CYLINDER(s, R=r_fl_in, H=C_FL, O=0.0).translate((0.0, 0.0, -C_FL))
    o_body = CYLINDER(s, R=r_in * 1.25, H=abs(z_cen) + r_out * 1.3, O=0.0).translate((0.0, 0.0, z_cen - r_out * 1.3))
    o_main.uniteWith(o_body)
    o_body.erase()

    # 2. 斜向放料支管 + 出口法兰 (从 (0, 0, z_cen) 沿与 -Z 夹角 ANG_OUT 指向 +X/-Z)
    rad = math.radians(ANG_OUT)
    ux, uz = math.sin(rad), -math.cos(rad)
    # 旋转角度：将 +Z 轴转到 (ux, 0, uz)，即绕 Y 轴旋转 (180 - ANG_OUT) 度
    rot_y = 180.0 - ANG_OUT
    o_br = CYLINDER(s, R=r_out * 1.18, H=L_OUT, O=0.0).rotateY(rot_y).translate((0.0, 0.0, z_cen))
    o_main.uniteWith(o_br)
    o_br.erase()

    fl_px = (L_OUT - C_FL) * ux
    fl_pz = z_cen + (L_OUT - C_FL) * uz
    o_fl_out = chamfered_cylinder(s, r=r_fl_out, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(rot_y).translate((fl_px, 0.0, fl_pz))
    o_main.uniteWith(o_fl_out)
    o_fl_out.erase()

    # 3. 阀盖支架 + 阀杆 + 底部手轮
    o_bon = CONE(s, R1=r_in * 1.25, R2=r_in * 0.65, H=abs(z_yoke - (z_cen - r_out * 1.2)), E=0.0).rotateX(180.0).translate((0.0, 0.0, z_cen - r_out * 1.2))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    leg_r = max(8.0, r_in * 0.14)
    leg_off = max(24.0, r_in * 0.55)
    for sy in (-1.0, 1.0):
        o_leg = CYLINDER(s, R=leg_r, H=abs(z_hw - z_yoke) + 12.0, O=0.0).translate((0.0, sy * leg_off, z_hw))
        o_main.uniteWith(o_leg)
        o_leg.erase()

    o_yoke_top = CYLINDER(s, R=leg_off + leg_r * 1.5, H=16.0, O=0.0).translate((0.0, 0.0, z_hw - 6.0))
    o_main.uniteWith(o_yoke_top)
    o_yoke_top.erase()

    o_stem = CYLINDER(s, R=max(8.0, r_in * 0.18), H=abs(z_hw - z_yoke) + 30.0, O=0.0).translate((0.0, 0.0, -H_DROP))

    o_rim = TORUS(s, R1=r_hw, R2=max(8.0, r_hw * 0.07)).translate((0.0, 0.0, z_hw))
    o_hw_grp = o_rim
    o_hub = CYLINDER(s, R=max(16.0, r_hw * 0.16), H=16.0, O=0.0).translate((0.0, 0.0, z_hw - 8.0))
    o_hw_grp.uniteWith(o_hub)
    o_hub.erase()
    for ang in (0.0, 90.0):
        o_sp = CYLINDER(s, R=max(6.0, r_hw * 0.045), H=r_hw * 2.0, O=0.0).rotateY(90.0).rotateZ(ang).translate((-r_hw * math.cos(math.radians(ang)), -r_hw * math.sin(math.radians(ang)), z_hw))
        o_hw_grp.uniteWith(o_sp)
        o_sp.erase()

    p2_x = L_OUT * ux
    p2_z = z_cen + L_OUT * uz
    o_main.setColor(155)
    o_stem.setColor(253)
    o_hw_grp.setColor(14)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setPoint((p2_x, 0.0, p2_z), (ux, 0.0, uz))
    s.setLinearDimension('H_DROP', (0.0, 0.0, 0.0), (0.0, 0.0, -H_DROP))
    s.setLinearDimension('L_OUT', (0.0, 0.0, z_cen), (p2_x, 0.0, p2_z))
    s.setLinearDimension('D_HW', (0.0, -r_hw, z_hw), (0.0, r_hw, z_hw))
