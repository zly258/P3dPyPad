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

@activate(
    Group="Valve",
    TooltipShort=u"API 526 平衡波纹管安全阀 (PSV)",
    TooltipLong=u"API 526 平衡波纹管式弹簧全启安全阀（1D2~8T10 系列），含90度底进(-Z)侧出(+X)异径法兰、加粗波纹管导向腔、带侧向排气口的封闭弹簧罩与顶帽",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="FL",
)
@group("MainDimensions", TooltipLong=u"API 526 平衡波纹管安全阀主要外形尺寸")
@param(D_IN=LENGTH, TooltipShort=u"入口管径外径", TooltipLong=u"底部入口连接管外径 (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"出口管径外径", TooltipLong=u"侧面出口连接管外径 (mm)")
@param(H_IN=LENGTH, TooltipShort=u"中心至底口距", TooltipLong=u"出口中心线至底部入口法兰面距离 A (mm)", Ask4Dist=True)
@param(L_OUT=LENGTH, TooltipShort=u"中心至侧口距", TooltipLong=u"入口中心线至右侧出口法兰面距离 B (mm)", Ask4Dist=True)
@param(D_FL_IN=LENGTH, TooltipShort=u"入口法兰外径", TooltipLong=u"底部入口法兰外径 (mm)")
@param(D_FL_OUT=LENGTH, TooltipShort=u"出口法兰外径", TooltipLong=u"侧面出口法兰外径 (mm)")
@param(H_TOP=LENGTH, TooltipShort=u"中心至顶帽高", TooltipLong=u"出口中心线至顶帽顶面高度 (mm)", Ask4Dist=True)
def VALVE_PSV_BELLOWS_API526(
    s,
    D_IN=33.4,
    D_OUT=60.3,
    H_IN=105.0,
    L_OUT=114.0,
    D_FL_IN=108.0,
    D_FL_OUT=152.0,
    H_TOP=395.0,
    ID=u"VALVE_PSV_BELLOWS_API526",
    **kw
):
    d_in = max(21.0, float(D_IN))
    d_out = max(d_in, float(D_OUT))
    h_in = max(60.0, float(H_IN))
    l_out = max(60.0, float(L_OUT))
    d_fl_in = max(d_in + 36.0, float(D_FL_IN))
    d_fl_out = max(d_out + 36.0, float(D_FL_OUT))
    h_top = max(240.0, float(H_TOP))

    r_in = d_in * 0.5
    r_out = d_out * 0.5
    r_fl_in = d_fl_in * 0.5
    r_fl_out = d_fl_out * 0.5
    c_in = max(14.5, min(36.0, r_fl_in * 0.24))
    c_out = max(16.0, min(36.0, r_fl_out * 0.22))
    rf_t = 2.0

    # 1. 底部入口法兰（精确贴合 Z = -H_IN，朝向 -Z）
    o_main = CYLINDER(s, R=r_fl_in * 0.72, H=rf_t + 2.0, O=0.0).translate((0.0, 0.0, -h_in))
    o_fl1 = chamfered_cylinder(s, r=r_fl_in, h=c_in - rf_t, c_bot=min(2.5, (c_in - rf_t) * 0.16), c_top=min(2.5, (c_in - rf_t) * 0.16)).translate((0.0, 0.0, -h_in + rf_t))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()
    o_in_neck = CYLINDER(s, R=r_in * 1.20, H=max(10.0, h_in - c_in + 14.0), O=0.0).translate((0.0, 0.0, -h_in + c_in - 2.0))
    o_main.uniteWith(o_in_neck)
    o_in_neck.erase()

    # 2. 右侧出口异径法兰（精确贴合 X = +L_OUT，朝向 +X）
    o_rf2 = CYLINDER(s, R=r_fl_out * 0.72, H=rf_t + 2.0, O=0.0).rotateY(90.0).translate((l_out - rf_t - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_rf2)
    o_rf2.erase()
    o_fl2 = chamfered_cylinder(s, r=r_fl_out, h=c_out - rf_t, c_bot=min(2.5, (c_out - rf_t) * 0.16), c_top=min(2.5, (c_out - rf_t) * 0.16)).rotateY(90.0).translate((l_out - c_out, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_out_neck = CYLINDER(s, R=r_out * 1.16, H=max(12.0, l_out - c_out + 10.0), O=0.0).rotateY(90.0).translate((-6.0, 0.0, 0.0))
    o_main.uniteWith(o_out_neck)
    o_out_neck.erase()

    # 3. 90 度角式主阀腔与中法兰
    r_body = max(r_out * 1.24, r_in * 1.45, 34.0)
    o_body = CYLINDER(s, R=r_body, H=r_out * 2.15, O=0.0).translate((0.0, 0.0, -r_out * 1.05))
    o_main.uniteWith(o_body)
    o_body.erase()

    z_mf = r_out * 1.02
    mf_t = max(22.0, c_out * 1.25)
    r_mf = r_body * 1.32
    o_mf = CYLINDER(s, R=r_mf, H=mf_t, O=0.0).translate((0.0, 0.0, z_mf))
    o_main.uniteWith(o_mf)
    o_mf.erase()

    # 4. 平衡波纹管专用加粗导向腔（位于中法兰上方）
    z_bel_bot = z_mf + mf_t - 4.0
    h_bel = max(48.0, (h_top - z_bel_bot) * 0.22)
    r_bel = r_mf * 0.78
    o_bel = CYLINDER(s, R=r_bel, H=h_bel + 6.0, O=0.0).translate((0.0, 0.0, z_bel_bot))

    # 波纹管腔侧向 1/2" NPT 阀盖排气口凸台（平衡波纹管 PSV 特征结构）
    vent_r = max(10.0, r_bel * 0.20)
    o_vent = CYLINDER(s, R=vent_r, H=r_bel * 0.72 + 16.0, O=0.0).rotateY(90.0).translate(
        (-r_bel - 18.0, 0.0, z_bel_bot + h_bel * 0.55)
    )
    o_main.uniteWith(o_vent)
    o_vent.erase()

    # 5. 封闭锥形弹簧罩 + 顶帽与外部扳手耳
    z_bon_bot = z_bel_bot + h_bel - 4.0
    cap_h = max(55.0, (h_top - z_bon_bot) * 0.24)
    z_cap_bot = h_top - cap_h
    bon_h = max(70.0, z_cap_bot - z_bon_bot + 6.0)
    r_bon_bot = r_bel * 0.88
    r_bon_top = max(22.0, r_bon_bot * 0.58)
    o_bon = CONE(s, R1=r_bon_bot, R2=r_bon_top, H=bon_h, E=0.0).translate((0.0, 0.0, z_bon_bot))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    o_collar = CYLINDER(s, R=r_bon_top * 1.32, H=16.0, O=0.0).translate((0.0, 0.0, z_cap_bot - 10.0))
    o_main.uniteWith(o_collar)
    o_collar.erase()

    o_cap = CYLINDER(s, R=r_bon_top * 1.08, H=cap_h - 10.0, O=0.0).translate((0.0, 0.0, z_cap_bot))
    o_cap_grp = o_cap
    o_cap_top = CONE(s, R1=r_bon_top * 1.08, R2=r_bon_top * 0.62, H=14.0, E=0.0).translate((0.0, 0.0, h_top - 14.0))
    o_cap_grp.uniteWith(o_cap_top)
    o_cap_top.erase()

    # 端口：Port 1 底部入口 FL(-Z)，Port 2 右侧出口 FL(+X)
    o_main.setColor(155)
    o_bel.setColor(155)
    o_cap_grp.setColor(47)
    s.setPoint((0.0, 0.0, -h_in), (0.0, 0.0, -1.0))
    s.setPoint((l_out, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("H_IN", (0.0, 0.0, 0.0), (0.0, 0.0, -h_in))
    s.setLinearDimension("L_OUT", (0.0, 0.0, 0.0), (l_out, 0.0, 0.0))
    s.setLinearDimension("H_TOP", (0.0, 0.0, 0.0), (0.0, 0.0, h_top))
