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
          TooltipShort=u"平板闸阀（带导流孔 API 6D）",
          TooltipLong=u"API 6D / GB/T 19672 长输管线与清管系统通径平板闸阀，含突面端法兰、深下垂底部排污腔、方形/矩形平板阀体、OS/Y 支架与操作手轮",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"API 6D 平板闸阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(H_BOT=LENGTH, TooltipShort=u"下部深腔高", TooltipLong=u"管道中心至底部排污口底面距离 H_BOT (mm)", Ask4Dist=True)
@param(H_OPEN=LENGTH, TooltipShort=u"全开总高", TooltipLong=u"管道中心至明杆顶端全开高度 H_OPEN (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 D_HW (mm)", Ask4Dist=True)
def VALVE_GATE_SLAB_API6D(
    s,
    D=168.3,
    L_FACE=406.0,
    D_FL=280.0,
    C_FL=25.5,
    H_BOT=240.0,
    H_OPEN=680.0,
    D_HW=350.0,
    ID=u"VALVE_GATE_SLAB_API6D",
    **kw
):
    u"""API 6D 平板闸阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(50.0, float(D))
    L_FACE = max(180.0, float(L_FACE))
    D_FL = max(D + 45.0, float(D_FL))
    C_FL = max(14.0, float(C_FL))
    H_BOT = max(D * 1.1, float(H_BOT))
    H_OPEN = max(D * 2.5, float(H_OPEN))
    D_HW = max(160.0, float(D_HW))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_hw = D_HW / 2.0

    # 1. 左右端法兰 + 通径管道
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.15, H=L_FACE - C_FL, O=0.0).rotateY(90.0).translate((-half_l + C_FL * 0.5, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 平板闸阀特征：较窄的 X 向厚度、宽阔的 Y 向平板中腔与深下垂底部排污腔
    cav_x = max(70.0, L_FACE * 0.34)
    cav_y = max(D * 1.35, 160.0)
    z_mid = max(r_p * 1.35, D * 0.80)
    z_bot = -H_BOT + 18.0
    o_cav = CORNERBOX(s, L=cav_x, W=cav_y, H=z_mid - z_bot).translate((-cav_x / 2.0, -cav_y / 2.0, z_bot))
    o_main.uniteWith(o_cav)
    o_cav.erase()
    # 底部排污接管嘴
    o_drn = CYLINDER(s, R=20.0, H=22.0, O=0.0).translate((0.0, 0.0, -H_BOT))

    # 3. 螺栓中法兰 + 阀盖 + 支架 + 明杆手轮
    mf_x = cav_x + 36.0
    mf_y = cav_y + 36.0
    mf_t = max(24.0, C_FL * 1.1)
    o_mf = CORNERBOX(s, L=mf_x, W=mf_y, H=mf_t).translate((-mf_x / 2.0, -mf_y / 2.0, z_mid - 2.0))
    o_main.uniteWith(o_mf)
    o_mf.erase()

    z_bon = z_mid + mf_t + max(45.0, r_p * 0.7)
    o_bon = CYLINDER(s, R=max(32.0, r_p * 0.50), H=z_bon - z_mid, O=0.0).translate((0.0, 0.0, z_mid))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    z_hw = H_OPEN - max(65.0, D * 0.55)
    leg_w = max(16.0, r_p * 0.22)
    leg_x = max(36.0, r_p * 0.58)
    for sx in (-1.0, 1.0):
        o_leg = CORNERBOX(s, L=leg_w, W=leg_w * 1.2, H=z_hw - z_bon + 10.0).translate((sx * leg_x - leg_w / 2.0, -leg_w * 0.6, z_bon - 4.0))
        o_main.uniteWith(o_leg)
        o_leg.erase()
    o_top = CORNERBOX(s, L=leg_x * 2.0 + leg_w * 1.5, W=leg_w * 1.8, H=24.0).translate((-leg_x - leg_w * 0.75, -leg_w * 0.9, z_hw - 12.0))
    o_main.uniteWith(o_top)
    o_top.erase()

    o_stem = CYLINDER(s, R=max(10.0, r_p * 0.16), H=H_OPEN - z_bon, O=0.0).translate((0.0, 0.0, z_bon))

    o_rim = TORUS(s, R1=r_hw, R2=max(9.0, r_hw * 0.065)).translate((0.0, 0.0, z_hw))
    o_hw_grp = o_rim
    for ang in (0.0, 90.0):
        o_sp = CYLINDER(s, R=max(7.0, r_hw * 0.04), H=r_hw * 2.0, O=0.0).rotateY(90.0).rotateZ(ang).translate((-r_hw * math.cos(math.radians(ang)), -r_hw * math.sin(math.radians(ang)), z_hw))
        o_hw_grp.uniteWith(o_sp)
        o_sp.erase()

    o_main.setColor(155)
    o_drn.setColor(43)
    o_stem.setColor(254)
    o_hw_grp.setColor(12)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_BOT', (0.0, 0.0, 0.0), (0.0, 0.0, -H_BOT))
    s.setLinearDimension('H_OPEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_OPEN))
    s.setLinearDimension('D_HW', (0.0, -r_hw, z_hw), (0.0, r_hw, z_hw))
