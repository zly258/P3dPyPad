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

_HGT20592_PN16_A = {
    10: (17.2, 90.0, 16.0), 15: (21.3, 95.0, 16.0), 20: (26.9, 105.0, 18.0),
    25: (33.7, 115.0, 18.0), 32: (42.4, 140.0, 18.0), 40: (48.3, 150.0, 18.0),
    50: (60.3, 165.0, 18.0), 65: (76.1, 185.0, 18.0), 80: (88.9, 200.0, 20.0),
    100: (114.3, 220.0, 20.0), 125: (139.7, 250.0, 22.0), 150: (168.3, 285.0, 22.0),
    200: (219.1, 340.0, 24.0), 250: (273.0, 405.0, 26.0), 300: (323.9, 460.0, 28.0),
    350: (355.6, 520.0, 30.0), 400: (406.4, 580.0, 32.0), 450: (457.0, 640.0, 40.0),
    500: (508.0, 715.0, 44.0), 600: (610.0, 840.0, 54.0),
}

def _std_noz_dims(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od / 2.0, d_fl / 2.0, t_fl
    od = float(dn_val) * 1.05
    return od / 2.0, (od + 120.0) / 2.0, 24.0

@activate(Group="Equipment",
          TooltipShort=u"U形管式换热器 (GB/T 151 BEU)",
          TooltipLong=u"GB/T 151 BEU 型卧式 U 形管式热交换器，一端固定管板、U 形管束可自由膨胀并从后端整体抽出，适用于管壳温差大的工况",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"BEU 型 U 形管换热器主要几何尺寸参数")
@param(D_SHELL=LENGTH, TooltipShort=u"壳体公称直径", TooltipLong=u"换热器壳体直径 DN (mm)")
@param(L_TUBE=LENGTH, TooltipShort=u"换热管直段长", TooltipLong=u"U 形管直段长度 L (mm)", Ask4Dist=True)
@param(L_BOX=LENGTH, TooltipShort=u"管箱筒节长", TooltipLong=u"前端管箱直段长度 (mm)")
@param(D_COVER=LENGTH, TooltipShort=u"后端封头直径", TooltipLong=u"可拆卸后端平盖直径 (mm)")
@param(H_SADDLE=LENGTH, TooltipShort=u"中心高", TooltipLong=u"鞍座底板至壳体中心线高度 H (mm)", Ask4Dist=True)
@param(A_SADDLE=LENGTH, TooltipShort=u"鞍座间距", TooltipLong=u"双鞍座中心距 A (mm)", Ask4Dist=True)
@param(NOZ_S=LENGTH, TooltipShort=u"壳程接管口径", TooltipLong=u"壳程进出口接管公称通径 DN (mm)")
@param(NOZ_T=LENGTH, TooltipShort=u"管程接管口径", TooltipLong=u"管程进出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出高", TooltipLong=u"接管法兰面距壳体外壁高度 (mm)")
def EQ_HEAT_EXCHANGER_BEU(
    s,
    D_SHELL=800.0,
    L_TUBE=4500.0,
    L_BOX=520.0,
    D_COVER=850.0,
    H_SADDLE=750.0,
    A_SADDLE=3200.0,
    NOZ_S=150.0,
    NOZ_T=150.0,
    NOZ_EXT=260.0,
    ID=u"EQ_HEAT_EXCHANGER_BEU",
    **kw
):
    u"""BEU 型卧式 U 形管换热器 (前端管箱 + 后端可拆平盖，U 形管束侧无管箱)。"""
    D_SHELL = max(300.0, float(D_SHELL))
    R_S = D_SHELL / 2.0
    L_TUBE = float(L_TUBE)
    if L_TUBE < 600.0:
        L_TUBE = 600.0
    L_BOX = max(200.0, float(L_BOX))
    D_COVER = max(D_SHELL + 60.0, float(D_COVER))
    R_CV = D_COVER / 2.0
    H_SADDLE = float(H_SADDLE)
    if H_SADDLE < 1.0:
        H_SADDLE = 1.0
    A_SADDLE = min(L_TUBE - 400.0, max(600.0, float(A_SADDLE)))
    NOZ_S = max(50.0, float(NOZ_S))
    NOZ_T = max(50.0, float(NOZ_T))
    NOZ_EXT = max(150.0, float(NOZ_EXT))

    # 壳体中心线沿 X，壳体从 x=0 到 x=L_TUBE
    x_fl = -46.0          # 前端设备法兰厚度
    t_fl = 46.0
    t_cover = 40.0        # 后端平盖厚度
    r_fl_main = R_S + 55.0

    # 1. 主壳体
    o_main = CYLINDER(s, R=R_S, H=L_TUBE, O=0.0).rotateY(90.0)

    # 2. 前端设备法兰 + 管箱筒节 + 管箱封头
    o_flf = CYLINDER(s, R=r_fl_main, H=t_fl, O=0.0).rotateY(90.0).translate((x_fl, 0.0, 0.0))
    o_main.uniteWith(o_flf)
    o_flf.erase()

    o_box = CYLINDER(s, R=R_S, H=L_BOX, O=0.0).rotateY(90.0).translate((x_fl - L_BOX, 0.0, 0.0))
    o_main.uniteWith(o_box)
    o_box.erase()

    o_hd = ELLIPSOIDHEAD(s, R=R_S).rotateY(-90.0).translate((x_fl - L_BOX, 0.0, 0.0))
    o_main.uniteWith(o_hd)
    o_hd.erase()

    # 3. 后端：U 形管侧可拆卸平盖（螺栓连接），比壳体大一圈
    o_flr = CYLINDER(s, R=r_fl_main, H=t_fl, O=0.0).rotateY(90.0).translate((L_TUBE - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_flr)
    o_flr.erase()

    o_cv = CYLINDER(s, R=R_CV, H=t_cover, O=0.0).rotateY(90.0).translate((L_TUBE + t_fl - 4.0, 0.0, 0.0))
    o_main.uniteWith(o_cv)
    o_cv.erase()

    # 平盖外缘凸环（便于吊装，区分于管箱封头）
    o_cv_rim = CYLINDER(s, R=R_CV + 25.0, H=16.0, O=0.0).rotateY(90.0).translate((L_TUBE + t_fl + t_cover - 18.0, 0.0, 0.0))
    o_main.uniteWith(o_cv_rim)
    o_cv_rim.erase()

    # 4. 双鞍座
    half_a = A_SADDLE / 2.0
    sad_w = max(160.0, D_SHELL * 0.30)
    sad_l = max(200.0, D_SHELL * 0.32)
    base_t = max(16.0, D_SHELL * 0.025)
    for xc in (L_TUBE * 0.5 - half_a, L_TUBE * 0.5 + half_a):
        web_h = max(10.0, H_SADDLE - base_t - R_S * 0.72)
        o_web = CORNERBOX(s, L=sad_l * 0.55, W=sad_w * 0.82, H=web_h).translate(
            (xc - sad_l * 0.275, -sad_w * 0.41, -H_SADDLE + base_t))
        o_main.uniteWith(o_web)
        o_web.erase()
        o_base = CORNERBOX(s, L=sad_l, W=sad_w, H=base_t).translate((xc - sad_l / 2.0, -sad_w / 2.0, -H_SADDLE))
        o_main.uniteWith(o_base)
        o_base.erase()

    # 5. 接管
    ports = []

    # 壳程上下接管
    r_ns, r_nsf, t_nsf = _std_noz_dims(NOZ_S)
    for x_pos, up in ((L_TUBE * 0.18, True), (L_TUBE * 0.82, False)):
        if up:
            pipe_h = R_S * 0.35 + NOZ_EXT
            z_face = R_S + NOZ_EXT
            o_p = CYLINDER(s, R=r_ns, H=pipe_h, O=0.0).translate((x_pos, 0.0, R_S * 0.65))
            o_f = CYLINDER(s, R=r_nsf, H=t_nsf, O=0.0).translate((x_pos, 0.0, z_face - t_nsf))
            ports.append(((x_pos, 0.0, z_face), (0.0, 0.0, 1.0)))
        else:
            pipe_h = R_S * 0.35 + NOZ_EXT
            z_face = -(R_S + NOZ_EXT)
            o_p = CYLINDER(s, R=r_ns, H=pipe_h, O=0.0).rotateX(180.0).translate((x_pos, 0.0, -R_S * 0.65))
            o_f = CYLINDER(s, R=r_nsf, H=t_nsf, O=0.0).rotateX(180.0).translate((x_pos, 0.0, z_face + t_nsf))
            ports.append(((x_pos, 0.0, z_face), (0.0, 0.0, -1.0)))
        o_main.uniteWith(o_p)
        o_p.erase()
        o_main.uniteWith(o_f)
        o_f.erase()

    # 管程进出口：前端管箱侧面两只（U 形管结构管程进出都在同一端）
    r_nt, r_ntf, t_ntf = _std_noz_dims(NOZ_T)
    x_nt_center = x_fl - L_BOX * 0.55
    for dz, up in ((0.55, True), (0.55, False)):
        if up:
            z_face = R_S + NOZ_EXT
            pipe_h = R_S * 0.35 + NOZ_EXT
            o_p = CYLINDER(s, R=r_nt, H=pipe_h, O=0.0).translate((x_nt_center, 0.0, R_S * 0.65))
            o_f = CYLINDER(s, R=r_ntf, H=t_ntf, O=0.0).translate((x_nt_center, 0.0, z_face - t_ntf))
            ports.append(((x_nt_center, 0.0, z_face), (0.0, 0.0, 1.0)))
        else:
            z_face = -(R_S + NOZ_EXT)
            pipe_h = R_S * 0.35 + NOZ_EXT
            o_p = CYLINDER(s, R=r_nt, H=pipe_h, O=0.0).rotateX(180.0).translate((x_nt_center, 0.0, -R_S * 0.65))
            o_f = CYLINDER(s, R=r_ntf, H=t_ntf, O=0.0).rotateX(180.0).translate((x_nt_center, 0.0, z_face + t_ntf))
            ports.append(((x_nt_center, 0.0, z_face), (0.0, 0.0, -1.0)))
        o_main.uniteWith(o_p)
        o_p.erase()
        o_main.uniteWith(o_f)
        o_f.erase()

    for p, v in ports:
        o_main.setColor(155)
        s.setPoint(p, v)

    s.setLinearDimension('L_TUBE', (0.0, 0.0, 0.0), (L_TUBE, 0.0, 0.0))
    s.setLinearDimension('A_SADDLE', (L_TUBE * 0.5 - half_a, -sad_w * 0.5, -H_SADDLE), (L_TUBE * 0.5 + half_a, -sad_w * 0.5, -H_SADDLE))
