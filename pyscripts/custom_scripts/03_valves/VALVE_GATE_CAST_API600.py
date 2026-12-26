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

from p3d_cad_ext import chamfered_cylinder

@activate(Group="Valve",
          TooltipShort=u"铸钢明杆楔式闸阀 (API 600 / ASME B16.10)",
          TooltipLong=u"API 600 法兰螺栓阀盖明杆支架式(OS/Y)铸钢楔式闸阀，含突面端法兰、重型闸板中腔、螺栓中法兰、锥形阀盖、填料压盖、双柱支架、明杆与辐条手轮",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"API 600 铸钢明杆闸阀结构长度、法兰、全开高度与手轮尺寸")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道外径 D (mm, ASME B36.10M)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L (mm, ASME B16.10)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 (mm, ASME B16.5)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰总厚度含突面 (mm, ASME B16.5)")
@param(H_OPEN=LENGTH, TooltipShort=u"全开总高", TooltipLong=u"管道中心至明杆顶端全开高度 H (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 (mm)", Ask4Dist=True)
def VALVE_GATE_CAST_API600(
    s,
    D=60.3,
    L_FACE=178.0,
    D_FL=150.0,
    C_FL=17.5,
    H_OPEN=395.0,
    D_HW=200.0,
    ID=u"VALVE_GATE_CAST_API600",
    **kw
):
    u"""API 600 铸钢明杆楔式闸阀 (中心在原点, Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = float(L_FACE)
    if L_FACE < 40.0:
        L_FACE = 40.0
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_OPEN = float(H_OPEN)
    if H_OPEN < D_FL * 1.2:
        H_OPEN = D_FL * 1.2
    D_HW = max(120.0, float(D_HW))

    half_l = L_FACE / 2.0
    r_pipe = D / 2.0
    r_fl = D_FL / 2.0
    rf_t = 2.0
    r_rf = max(r_pipe + 8.0, r_fl * 0.72)
    fl_t = max(10.0, C_FL - rf_t)

    # 1. 左右突面端法兰 (端面实心，确保端口点精确贴合端面)
    o_main = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl1 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=min(2.5, (fl_t) * 0.16), c_top=min(2.5, (fl_t) * 0.16)).rotateY(90.0).translate((-half_l + rf_t, 0.0, 0.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_rf2 = CYLINDER(s, R=r_rf, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((half_l - rf_t - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_rf2)
    o_rf2.erase()
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=fl_t, c_bot=min(2.5, (fl_t) * 0.16), c_top=min(2.5, (fl_t) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    # 2. 流道颈 + 铸钢闸板中腔
    neck_len = max(10.0, L_FACE - 2.0 * C_FL + 6.0)
    o_pipe = CYLINDER(s, R=r_pipe * 1.15, H=neck_len, O=0.0).rotateY(90.0).translate((-neck_len / 2.0, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    cav_x = min(max(36.0, neck_len * 0.56), max(r_pipe * 1.35, 52.0))
    cav_y = max(r_pipe * 1.60, 62.0)
    z_bot = -max(r_pipe * 1.30, 38.0)
    z_mid_fl = max(r_pipe * 1.42, 48.0)
    o_cav = CORNERBOX(s, L=cav_x, W=cav_y, H=z_mid_fl - z_bot).translate((-cav_x / 2.0, -cav_y / 2.0, z_bot))
    o_main.uniteWith(o_cav)
    o_cav.erase()
    for sy in (-1.0, 1.0):
        o_rib = CYLINDER(s, R=cav_x * 0.48, H=z_mid_fl - z_bot, O=0.0).translate((0.0, sy * (cav_y * 0.45), z_bot))
        o_main.uniteWith(o_rib)
        o_rib.erase()

    # 3. 螺栓连接重型圆形/跑道中法兰
    mf_t = max(22.0, C_FL * 1.40)
    mf_r = max(cav_x * 0.68, cav_y * 0.58)
    o_mf = CYLINDER(s, R=mf_r, H=mf_t, O=0.0).translate((0.0, 0.0, z_mid_fl - 2.0))
    o_main.uniteWith(o_mf)
    o_mf.erase()

    # 4. 铸钢锥形上阀盖 + 填料函 + 双螺栓压盖法兰
    z_bon_bot = z_mid_fl + mf_t - 4.0
    z_bon_top = z_mid_fl + mf_t + max(42.0, r_pipe * 0.90)
    o_bon = CONE(s, R1=mf_r * 0.78, R2=max(22.0, r_pipe * 0.48), H=z_bon_top - z_bon_bot, E=0.0).translate((0.0, 0.0, z_bon_bot))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    z_gland_top = z_bon_top + max(26.0, r_pipe * 0.42)
    o_gland = CYLINDER(s, R=max(20.0, r_pipe * 0.42), H=z_gland_top - z_bon_top + 6.0, O=0.0).translate((0.0, 0.0, z_bon_top - 4.0))
    o_main.uniteWith(o_gland)
    o_gland.erase()
    gl_l = max(56.0, r_pipe * 1.05)
    gl_w = max(28.0, r_pipe * 0.52)
    o_gfl = CORNERBOX(s, L=gl_l, W=gl_w, H=10.0).translate((-gl_l / 2.0, -gl_w / 2.0, z_gland_top - 8.0))
    o_main.uniteWith(o_gfl)
    o_gfl.erase()

    # 5. OS&Y 明杆支架双立柱 + 顶横梁 + 阀杆螺母
    stem_rise = max(55.0, min(H_OPEN * 0.22, D * 0.95))
    z_hw = max(z_gland_top + 56.0, H_OPEN - stem_rise)
    yoke_h = z_hw - z_bon_top
    leg_w = max(14.0, r_pipe * 0.22)
    leg_x = max(26.0, r_pipe * 0.56)
    for sx in (-1.0, 1.0):
        o_leg = CORNERBOX(s, L=leg_w, W=leg_w * 1.2, H=yoke_h + 8.0).translate((sx * leg_x - leg_w / 2.0, -leg_w * 0.6, z_bon_top - 4.0))
        o_main.uniteWith(o_leg)
        o_leg.erase()

    o_ytop = CORNERBOX(s, L=leg_x * 2.0 + leg_w * 1.4, W=leg_w * 1.6, H=max(22.0, leg_w * 1.4)).translate((-(leg_x + leg_w * 0.7), -leg_w * 0.8, z_hw - max(22.0, leg_w * 1.4)))
    o_main.uniteWith(o_ytop)
    o_ytop.erase()

    o_nut = CYLINDER(s, R=max(18.0, leg_w * 1.15), H=26.0, O=0.0).translate((0.0, 0.0, z_hw - 12.0))

    # 6. 明杆 + 辐条手轮
    stem_r = max(9.0, r_pipe * 0.16)
    o_stem = CYLINDER(s, R=stem_r, H=H_OPEN - z_gland_top + 8.0, O=0.0).translate((0.0, 0.0, z_gland_top - 4.0))

    r_hw = D_HW / 2.0
    rim_r = max(8.0, min(16.0, r_hw * 0.085))
    o_rim = TORUS(s, R1=max(20.0, r_hw - rim_r), R2=rim_r).translate((0.0, 0.0, z_hw))
    o_hw_grp = o_rim

    spoke_r = max(5.0, rim_r * 0.65)
    spoke_len = max(20.0, (r_hw - rim_r) * 2.0)
    o_sp1 = CYLINDER(s, R=spoke_r, H=spoke_len, O=0.0).rotateY(90.0).translate((-spoke_len / 2.0, 0.0, z_hw))
    o_hw_grp.uniteWith(o_sp1)
    o_sp1.erase()
    o_sp2 = CYLINDER(s, R=spoke_r, H=spoke_len, O=0.0).rotateX(-90.0).translate((0.0, -spoke_len / 2.0, z_hw))
    o_hw_grp.uniteWith(o_sp2)
    o_sp2.erase()

    o_main.setColor(155)
    o_nut.setColor(43)
    o_stem.setColor(254)
    o_hw_grp.setColor(12)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_OPEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_OPEN))
    s.setLinearDimension('D_HW', (-r_hw, 0.0, z_hw), (r_hw, 0.0, z_hw))
