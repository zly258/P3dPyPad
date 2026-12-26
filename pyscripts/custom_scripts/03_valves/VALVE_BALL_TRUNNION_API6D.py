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
          TooltipShort=u"固定轴球阀 (API 6D / ASME B16.10)",
          TooltipLong=u"API 6D 三片式法兰固定轴球阀，含突面端法兰、双侧合箱法兰环、底部耳轴支承盖与排污凸台、顶部安装台及蜗轮蜗杆减速箱手轮",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"固定轴球阀结构长度、法兰、操作高度及底盖外形尺寸")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道外径 D (mm, ASME B36.10M)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L (mm, ASME B16.10)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 (mm, ASME B16.5)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰总厚度含突面 (mm, ASME B16.5)")
@param(H_OPER=LENGTH, TooltipShort=u"操作总高", TooltipLong=u"管道中心至蜗轮箱顶面高度 H (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"蜗轮减速箱操作手轮外径 (mm)", Ask4Dist=True)
@param(H_BOT=LENGTH, TooltipShort=u"底盖深度", TooltipLong=u"管道中心至底部耳轴支承盖底面距离 (mm)")
def VALVE_BALL_TRUNNION_API6D(
    s,
    D=60.3,
    L_FACE=178.0,
    D_FL=150.0,
    C_FL=17.5,
    H_OPER=265.0,
    D_HW=200.0,
    H_BOT=110.0,
    ID=u"VALVE_BALL_TRUNNION_API6D",
    **kw
):
    u"""API 6D 固定轴球阀 (中心在原点, Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = float(L_FACE)
    if L_FACE < 40.0:
        L_FACE = 40.0
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_OPER = float(H_OPER)
    if H_OPER < D_FL * 0.65:
        H_OPER = D_FL * 0.65
    D_HW = max(100.0, float(D_HW))
    H_BOT = max(D * 0.85, float(H_BOT))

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

    # 2. 流道颈 + 重型三片式固定球阀体 + 对称合箱法兰环
    neck_len = max(10.0, L_FACE - 2.0 * C_FL + 6.0)
    o_neck = CYLINDER(s, R=r_pipe * 1.18, H=neck_len, O=0.0).rotateY(90.0).translate((-neck_len / 2.0, 0.0, 0.0))
    o_main.uniteWith(o_neck)
    o_neck.erase()

    r_body = min(r_fl * 0.88, max(r_pipe * 1.55, 48.0))
    body_len = min(neck_len * 0.72, r_body * 1.35)
    o_body = CYLINDER(s, R=r_body, H=body_len, O=0.0).rotateY(90.0).translate((-body_len / 2.0, 0.0, 0.0))
    o_main.uniteWith(o_body)
    o_body.erase()

    o_sph = SPHERE(s, R=r_body * 0.98)
    o_main.uniteWith(o_sph)
    o_sph.erase()

    ring_t = max(12.0, min(28.0, body_len * 0.20))
    ring_r = min(r_fl * 0.94, r_body * 1.10)
    ring_x = max(ring_t * 0.6, body_len * 0.34)
    for sx in (-1.0, 1.0):
        o_ring = CYLINDER(s, R=ring_r, H=ring_t, O=0.0).rotateY(90.0).translate((sx * ring_x - ring_t / 2.0, 0.0, 0.0))
        o_main.uniteWith(o_ring)
        o_ring.erase()

    # 3. 底部固定耳轴支承盖 + 排污凸台 (-Z 特征)
    bot_r = max(24.0, r_body * 0.56)
    o_trun = CYLINDER(s, R=bot_r, H=H_BOT - 8.0, O=0.0).translate((0.0, 0.0, -(H_BOT - 8.0)))
    o_main.uniteWith(o_trun)
    o_trun.erase()
    o_bcap = CYLINDER(s, R=bot_r * 1.15, H=14.0, O=0.0).translate((0.0, 0.0, -H_BOT))
    o_main.uniteWith(o_bcap)
    o_bcap.erase()

    # 4. 顶部阀杆填料函 + ISO 5211 驱动法兰台
    gb_h = max(46.0, min(110.0, H_OPER * 0.24))
    z_gb_bot = H_OPER - gb_h
    z_pad = z_gb_bot - 10.0
    o_bon = CYLINDER(s, R=max(22.0, r_body * 0.45), H=z_gb_bot + 12.0, O=0.0)
    o_main.uniteWith(o_bon)
    o_bon.erase()

    pad_w = max(68.0, r_body * 1.15)
    o_pad = CORNERBOX(s, L=pad_w, W=pad_w, H=16.0).translate((-pad_w / 2.0, -pad_w / 2.0, z_pad))
    o_main.uniteWith(o_pad)
    o_pad.erase()

    # 5. 蜗轮蜗杆减速箱 + 侧向手轮轴 + 辐条手轮
    gb_r = max(36.0, r_body * 0.62)
    o_gb = CYLINDER(s, R=gb_r, H=gb_h, O=0.0).translate((0.0, 0.0, z_gb_bot))
    o_gb_grp = o_gb

    gb_w = gb_r * 1.35
    gb_l = gb_r * 1.65
    o_gbox = CORNERBOX(s, L=gb_w, W=gb_l, H=gb_h * 0.82).translate((-gb_w / 2.0, -gb_r * 0.65, z_gb_bot + gb_h * 0.09))
    o_gb_grp.uniteWith(o_gbox)
    o_gbox.erase()

    z_hw_c = z_gb_bot + gb_h * 0.50
    y_hw = gb_r + max(52.0, D_HW * 0.26)
    r_hw = D_HW / 2.0
    rim_r = max(8.0, min(16.0, r_hw * 0.09))
    o_shaft = CYLINDER(s, R=max(10.0, rim_r * 1.15), H=y_hw + 8.0, O=0.0).rotateX(-90.0).translate((0.0, 0.0, z_hw_c))
    o_main.uniteWith(o_shaft)
    o_shaft.erase()

    o_hub = CYLINDER(s, R=max(16.0, rim_r * 1.8), H=20.0, O=0.0).rotateX(-90.0).translate((0.0, y_hw - 10.0, z_hw_c))
    o_hw_grp = o_hub

    o_rim = TORUS(s, R1=max(20.0, r_hw - rim_r), R2=rim_r).rotateX(90.0).translate((0.0, y_hw, z_hw_c))
    o_hw_grp.uniteWith(o_rim)
    o_rim.erase()

    spoke_r = max(5.0, rim_r * 0.65)
    spoke_len = max(20.0, (r_hw - rim_r) * 2.0)
    o_sp1 = CYLINDER(s, R=spoke_r, H=spoke_len, O=0.0).rotateY(90.0).translate((-spoke_len / 2.0, y_hw, z_hw_c))
    o_hw_grp.uniteWith(o_sp1)
    o_sp1.erase()
    o_sp2 = CYLINDER(s, R=spoke_r, H=spoke_len, O=0.0).translate((0.0, y_hw, z_hw_c - spoke_len / 2.0))
    o_hw_grp.uniteWith(o_sp2)
    o_sp2.erase()

    o_main.setColor(155)
    o_gb_grp.setColor(253)
    o_hw_grp.setColor(12)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_OPER', (0.0, 0.0, 0.0), (0.0, 0.0, H_OPER))
    s.setLinearDimension('D_HW', (-r_hw, y_hw, z_hw_c), (r_hw, y_hw, z_hw_c))
