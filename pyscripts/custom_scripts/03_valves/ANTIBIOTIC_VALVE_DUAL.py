# -*- coding: utf-8 -*-
import sys
if sys.version_info[0] < 3:
    reload(sys)
    sys.setdefaultencoding('utf-8')

from varmain.primitiv import *
from varmain.var_basic import *
from aqa.math import *
from varmain.custom import *
import math


@activate(
    Group="Valve",
    TooltipShort=u"双排气阀抗生素阀",
    TooltipLong=u"氨基酸发酵行业专用双排气阀抗生素截止阀（法兰连接PN16），阀体下部与侧部各配1台耐温不锈钢排气球阀，用于高温蒸汽在线灭菌（SIP），规格DN15-DN300",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="FL",
)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort=u"连接法兰外径 D (mm)")
@param(D1=LENGTH, TooltipShort=u"管道连接外径 D1 (mm)")
@param(L=LENGTH, TooltipShort=u"阀门结构长度 L (mm)")
@param(H=LENGTH, TooltipShort=u"阀体中心至手轮顶高 H (mm)")
@param(HW=LENGTH, TooltipShort=u"手轮外径 HW (mm)")
@param(VL=LENGTH, TooltipShort=u"排气球阀伸出长度 VL (mm)")
@param(VD=LENGTH, TooltipShort=u"排气球阀公称外径 VD (mm)")
def ANTIBIOTIC_VALVE_DUAL(
    s,
    D=165.0,
    D1=60.3,
    L=230.0,
    H=248.0,
    HW=240.0,
    VL=102.1,
    VD=21.3,
    ID="ANTIBIOTIC_VALVE_DUAL",
    **kw
):
    # Safe positive bounds
    d_fl = max(float(D), 75.0)
    d_pipe = min(max(float(D1), 18.0), d_fl * 0.72)
    f2f = max(float(L), d_fl * 1.15)
    h_tot = max(float(H), d_fl * 1.25)
    hw_d = max(float(HW), d_fl * 0.95)
    v_len = max(float(VL), d_fl * 0.48)
    v_od = max(float(VD), 14.0)

    r_fl = d_fl * 0.5
    r_pipe = d_pipe * 0.5
    r_hw = hw_d * 0.5
    half_l = f2f * 0.5

    # ACI colors: 253 = stainless steel body, 250 = dark steel bolts/handwheel, 1 = red ball-valve lever
    col_ss = 253
    col_dark = 250
    col_red = 1

    # =========================================================================
    # 1. MAIN FLANGED GLOBE VALVE BODY (ALONG X AXIS, -L/2 TO +L/2)
    # =========================================================================
    fl_thk = max(min(d_fl * 0.115, 32.0), 12.0)
    rf_r = d_fl * 0.31
    rf_thk = 2.0

    # Left & right PN16 raised-face flanges
    fl_l = CYLINDER(s, R=r_fl, H=fl_thk, O=0.0).rotateY(90.0).translate((-half_l + rf_thk, 0.0, 0.0))
    rf_l = CYLINDER(s, R=rf_r, H=rf_thk + 2.0, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    fl_r = CYLINDER(s, R=r_fl, H=fl_thk, O=0.0).rotateY(90.0).translate((half_l - fl_thk - rf_thk, 0.0, 0.0))
    rf_r = CYLINDER(s, R=rf_r, H=rf_thk + 2.0, O=0.0).rotateY(90.0).translate((half_l - rf_thk - 2.0, 0.0, 0.0))

    # Horizontal flow barrel connecting flanges
    barrel_r = max(r_pipe * 1.08, d_fl * 0.21)
    barrel = CYLINDER(s, R=barrel_r, H=f2f - fl_thk * 1.4, O=0.0).rotateY(90.0).translate((-half_l + fl_thk * 0.7, 0.0, 0.0))

    # Tapered cast-steel flange necks
    neck_l = CONE(s, R1=min(r_fl * 0.62, barrel_r * 1.38), R2=barrel_r, H=fl_thk * 0.9, E=0.0).rotateY(90.0).translate((-half_l + fl_thk, 0.0, 0.0))
    neck_r = CONE(s, R1=barrel_r, R2=min(r_fl * 0.62, barrel_r * 1.38), H=fl_thk * 0.9, E=0.0).rotateY(90.0).translate((half_l - fl_thk * 1.9, 0.0, 0.0))

    # Bulbous spherical globe valve central chamber
    r_sphere = max(min(f2f * 0.23, d_fl * 0.34), barrel_r * 1.32)
    globe_mid = SPHERE(s, R=r_sphere)

    body = fl_l
    for p in (rf_l, fl_r, rf_r, barrel, neck_l, neck_r, globe_mid):
        body.uniteWith(p)
        p.erase()

    # =========================================================================
    # 2. BOLTED BONNET, YOKE NECK & PACKING GLAND (ALONG +Z)
    # =========================================================================
    z_bfl = r_sphere * 0.84
    bfl_r = r_sphere * 0.98
    bfl_thk = max(fl_thk * 0.82, 10.0)
    # Lower body bonnet neck & upper bolted bonnet flange
    b_neck_low = CYLINDER(s, R=r_sphere * 0.78, H=z_bfl + 4.0, O=0.0).translate((0.0, 0.0, 0.0))
    b_fl_low = CYLINDER(s, R=bfl_r, H=bfl_thk, O=0.0).translate((0.0, 0.0, z_bfl))
    b_fl_up = CYLINDER(s, R=bfl_r, H=bfl_thk, O=0.0).translate((0.0, 0.0, z_bfl + bfl_thk + 1.0))

    # Tapered bonnet dome & upper packing gland tower
    z_dome_top = h_tot * 0.68
    dome_h = max(z_dome_top - (z_bfl + bfl_thk * 2.0), bfl_thk * 1.6)
    b_dome = CONE(s, R1=bfl_r * 0.72, R2=bfl_r * 0.42, H=dome_h, E=0.0).translate((0.0, 0.0, z_bfl + bfl_thk * 1.8))

    z_gland_top = h_tot * 0.80
    gland_h = max(z_gland_top - z_dome_top + 6.0, 14.0)
    gland_r = max(bfl_r * 0.36, 12.0)
    b_gland = CYLINDER(s, R=gland_r, H=gland_h, O=0.0).translate((0.0, 0.0, z_dome_top - 4.0))
    b_gland_fl = CYLINDER(s, R=gland_r * 1.42, H=max(bfl_thk * 0.55, 7.0), O=0.0).translate((0.0, 0.0, z_gland_top - 6.0))

    for p in (b_neck_low, b_fl_low, b_fl_up, b_dome, b_gland, b_gland_fl):
        body.uniteWith(p)
        p.erase()

    # =========================================================================
    # 3. RISING STEM + 5-SPOKE HANDWHEEL (DARK STEEL / CAST IRON)
    # =========================================================================
    stem_r = max(gland_r * 0.44, 6.0)
    stem_h = max(h_tot - z_gland_top + 18.0, 24.0)
    stem = CYLINDER(s, R=stem_r, H=stem_h, O=0.0).translate((0.0, 0.0, z_gland_top - 10.0))
    body.uniteWith(stem)
    stem.erase()

    # Handwheel at Z = h_tot - rim_r
    rim_r = max(min(hw_d * 0.042, 13.0), 6.5)
    hw_z = h_tot - rim_r
    hw_major = max(r_hw - rim_r, 32.0)
    hw = TORUS(s, R1=hw_major, R2=rim_r).translate((0.0, 0.0, hw_z))

    hub_r = max(stem_r * 2.1, rim_r * 1.9)
    hub_h = max(rim_r * 2.8, 18.0)
    hw_hub = CYLINDER(s, R=hub_r, H=hub_h, O=0.0).translate((0.0, 0.0, hw_z - hub_h * 0.5))
    hw.uniteWith(hw_hub)
    hw_hub.erase()

    # 5 radial spokes
    sp_r = max(rim_r * 0.62, 4.0)
    sp_l = max(hw_major - hub_r * 0.5, 10.0)
    for i in range(5):
        ang = i * 72.0
        sp = CYLINDER(s, R=sp_r, H=sp_l, O=0.0).rotateY(90.0).translate((hub_r * 0.55, 0.0, 0.0)).rotateZ(ang).translate((0.0, 0.0, hw_z))
        hw.uniteWith(sp)
        sp.erase()

    # Bonnet bolts (6 around bonnet flange)
    b_bolt_r = max(bfl_r * 0.085, 3.8)
    b_bolt_h = bfl_thk * 2.6
    b_pcd = bfl_r * 0.80
    for i in range(6):
        ang = math.radians(i * 60.0 + 30.0)
        bx = b_pcd * math.cos(ang)
        by = b_pcd * math.sin(ang)
        bb = CYLINDER(s, R=b_bolt_r, H=b_bolt_h, O=0.0).translate((bx, by, z_bfl - bfl_thk * 0.25))
        hw.uniteWith(bb)
        bb.erase()

    hw.setColor(col_dark)

    # =========================================================================
    # 4. VENT BALL VALVE #1 (BOTTOM -Z LOWER CHAMBER STEAM VENT — ALWAYS PRESENT)
    # =========================================================================
    v_pipe_r = max(v_od * 0.5, 7.0)
    v_ball_r = max(v_pipe_r * 1.48, 12.0)
    v_hex_r = v_ball_r * 0.92
    v_body_l = max(v_ball_r * 3.4, 44.0)
    v_x1 = -f2f * 0.135

    # Welded bottom branch stub extending along -Z from lower body
    v1_z0 = -r_sphere * 0.62
    v1_stub_l = max(v_len - abs(v1_z0) - v_body_l * 0.65, v_pipe_r * 1.4)
    v1_stub = CYLINDER(s, R=v_pipe_r, H=v1_stub_l, O=0.0).translate((v_x1, 0.0, v1_z0 - v1_stub_l))
    body.uniteWith(v1_stub)
    v1_stub.erase()

    # Ball valve #1 body along -Z
    v1_cz = v1_z0 - v1_stub_l - v_body_l * 0.45
    v1_ball = SPHERE(s, R=v_ball_r).translate((v_x1, 0.0, v1_cz))
    v1_in = CYLINDER(s, R=v_hex_r, H=v_body_l * 0.96, O=0.0).translate((v_x1, 0.0, v1_cz - v_body_l * 0.48))
    v1_out_nozz = CYLINDER(s, R=v_pipe_r * 1.05, H=v_body_l * 0.35, O=0.0).translate((v_x1, 0.0, v1_cz - v_body_l * 0.72))
    v1_gland = CYLINDER(s, R=v_ball_r * 0.45, H=v_ball_r * 1.35, O=0.0).rotateY(90.0).translate((v_x1 + v_ball_r * 0.35, 0.0, v1_cz))
    for p in (v1_ball, v1_in, v1_out_nozz, v1_gland):
        body.uniteWith(p)
        p.erase()

    # Quarter-turn red lever handle #1 (protruding on +X side of bottom ball valve, extending downward along -Z)
    v_lever_l = max(v_body_l * 1.15, 52.0)
    v_lever_w = max(v_ball_r * 0.42, 6.0)
    v_lever_thk = max(v_ball_r * 0.20, 3.0)
    v1_stem_x = v_x1 + v_ball_r * 1.65

    lever_red = CYLINDER(s, R=v_ball_r * 0.36, H=v_lever_thk * 1.6, O=0.0).rotateY(90.0).translate((v1_stem_x - v_lever_thk * 0.5, 0.0, v1_cz))
    v1_arm = BOX(s, L=v_lever_w, W=v_lever_l, H=v_lever_thk).translate((v1_stem_x, 0.0, v1_cz - v_lever_l * 0.42))
    v1_grip = CYLINDER(s, R=v_lever_w * 0.58, H=v_lever_l * 0.55, O=0.0).translate((v1_stem_x, 0.0, v1_cz - v_lever_l * 0.90))
    lever_red.uniteWith(v1_arm); v1_arm.erase()
    lever_red.uniteWith(v1_grip); v1_grip.erase()

    # =========================================================================
    # 5. VENT BALL VALVE #2 (LATERAL -Y CHAMBER STEAM VENT — DUAL TYPE ONLY)
    # =========================================================================
    # Welded side branch stub along -Y at X = 0, Z = 0 (foreground side for clear visual identification)
    v2_y0 = -r_sphere * 0.62
    v2_stub_l = max(v_len - abs(v2_y0) - v_body_l * 0.65, v_pipe_r * 1.4)
    v2_stub = CYLINDER(s, R=v_pipe_r, H=v2_stub_l, O=0.0).rotateX(90.0).translate((0.0, v2_y0, 0.0))
    body.uniteWith(v2_stub)
    v2_stub.erase()

    # Ball valve #2 body along -Y (rotateX(90) maps +Z -> -Y)
    v2_cy = v2_y0 - v2_stub_l - v_body_l * 0.45
    v2_ball = SPHERE(s, R=v_ball_r).translate((0.0, v2_cy, 0.0))
    v2_in = CYLINDER(s, R=v_hex_r, H=v_body_l * 0.96, O=0.0).rotateX(90.0).translate((0.0, v2_cy + v_body_l * 0.48, 0.0))
    v2_out_nozz = CYLINDER(s, R=v_pipe_r * 1.05, H=v_body_l * 0.35, O=0.0).rotateX(90.0).translate((0.0, v2_cy - v_body_l * 0.42, 0.0))
    v2_gland = CYLINDER(s, R=v_ball_r * 0.45, H=v_ball_r * 1.35, O=0.0).translate((0.0, v2_cy, v_ball_r * 0.35))
    body.uniteWith(v2_ball); v2_ball.erase()
    body.uniteWith(v2_in); v2_in.erase()
    body.uniteWith(v2_out_nozz); v2_out_nozz.erase()
    body.uniteWith(v2_gland); v2_gland.erase()

    # Quarter-turn lever handle #2 (on +Z side of lateral ball valve, extending along -Y)
    v2_stem_top_z = v_ball_r * 1.65
    v2_hub = CYLINDER(s, R=v_ball_r * 0.36, H=v_lever_thk * 1.6, O=0.0).translate((0.0, v2_cy, v2_stem_top_z - v_lever_thk * 0.5))
    v2_arm = BOX(s, L=v_lever_l, W=v_lever_thk, H=v_lever_w).translate((0.0, v2_cy - v_lever_l * 0.42, v2_stem_top_z))
    v2_grip = CYLINDER(s, R=v_lever_w * 0.58, H=v_lever_l * 0.55, O=0.0).rotateX(90.0).translate((0.0, v2_cy - v_lever_l * 0.38, v2_stem_top_z))
    lever_red.uniteWith(v2_hub); v2_hub.erase()
    lever_red.uniteWith(v2_arm); v2_arm.erase()
    lever_red.uniteWith(v2_grip); v2_grip.erase()

    body.setColor(col_ss)
    lever_red.setColor(col_red)

    # =========================================================================
    # 6. PORTS & PARAMETRIC DIMENSIONS
    # =========================================================================
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))

    s.setLinearDimension("L", (-half_l, 0.0, -v_len - 35.0), (half_l, 0.0, -v_len - 35.0))
    s.setLinearDimension("H", (half_l + 35.0, 0.0, 0.0), (half_l + 35.0, 0.0, h_tot))
    s.setLinearDimension("HW", (-r_hw, 0.0, h_tot + 25.0), (r_hw, 0.0, h_tot + 25.0))
    s.setLinearDimension("D", (-half_l - 28.0, 0.0, -r_fl), (-half_l - 28.0, 0.0, r_fl))
    s.setLinearDimension("VL", (v_x1 - 35.0, 0.0, 0.0), (v_x1 - 35.0, 0.0, -v_len))
