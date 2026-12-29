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
          TooltipShort=u"浮头式换热器 (GB/T 151 BES)",
          TooltipLong=u"GB/T 151 BES 型卧式浮头式换热器，后端浮头可自由膨胀并带外导流筒，壳程进口配防冲板，管束可从后端整体抽出清洗",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"BES 型浮头式换热器主要几何尺寸参数")
@param(D_SHELL=LENGTH, TooltipShort=u"壳体公称直径", TooltipLong=u"换热器壳体直径 DN (mm)")
@param(L_TUBE=LENGTH, TooltipShort=u"换热管长", TooltipLong=u"两管板间壳体公称长度 L (mm)", Ask4Dist=True)
@param(L_BOX=LENGTH, TooltipShort=u"管箱筒节长", TooltipLong=u"前端管箱直段长度 (mm)")
@param(D_FLOAT=LENGTH, TooltipShort=u"浮头盖直径", TooltipLong=u"后端浮头盖外径 (mm)")
@param(L_FLOAT=LENGTH, TooltipShort=u"浮头段长", TooltipLong=u"壳体后端扩径段(浮头腔)长度 (mm)")
@param(H_SADDLE=LENGTH, TooltipShort=u"中心高", TooltipLong=u"鞍座底板至壳体中心线高度 H (mm)", Ask4Dist=True)
@param(A_SADDLE=LENGTH, TooltipShort=u"鞍座间距", TooltipLong=u"双鞍座中心距 A (mm)", Ask4Dist=True)
@param(NOZ_S=LENGTH, TooltipShort=u"壳程接管口径", TooltipLong=u"壳程进出口接管公称通径 DN (mm)")
@param(NOZ_T=LENGTH, TooltipShort=u"管程接管口径", TooltipLong=u"管程进出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出高", TooltipLong=u"接管法兰面距壳体外壁高度 (mm)")
def EQ_HEAT_EXCHANGER_BES(
    s,
    D_SHELL=800.0,
    L_TUBE=4500.0,
    L_BOX=520.0,
    D_FLOAT=900.0,
    L_FLOAT=420.0,
    H_SADDLE=750.0,
    A_SADDLE=3200.0,
    NOZ_S=150.0,
    NOZ_T=150.0,
    NOZ_EXT=260.0,
    ID=u"EQ_HEAT_EXCHANGER_BES",
    **kw
):
    u"""BES 型卧式浮头式换热器 (前端管箱 + 后端扩径浮头腔与浮头盖 + 外导流筒)。"""
    D_SHELL = max(300.0, float(D_SHELL))
    R_S = D_SHELL / 2.0
    L_TUBE = float(L_TUBE)
    if L_TUBE < 800.0:
        L_TUBE = 800.0
    L_BOX = max(200.0, float(L_BOX))
    D_FLOAT = max(D_SHELL + 80.0, float(D_FLOAT))
    R_F = D_FLOAT / 2.0
    L_FLOAT = max(200.0, float(L_FLOAT))
    H_SADDLE = float(H_SADDLE)
    if H_SADDLE < 1.0:
        H_SADDLE = 1.0
    A_SADDLE = min(L_TUBE - 400.0, max(600.0, float(A_SADDLE)))
    NOZ_S = max(50.0, float(NOZ_S))
    NOZ_T = max(50.0, float(NOZ_T))
    NOZ_EXT = max(150.0, float(NOZ_EXT))

    t_fl = 46.0
    x_fl = -t_fl
    r_fl_main = R_S + 55.0

    # 1. 主壳体
    o_main = CYLINDER(s, R=R_S, H=L_TUBE, O=0.0).rotateY(90.0)

    # 2. 前端设备法兰 + 管箱筒节 + 封头
    o_flf = CYLINDER(s, R=r_fl_main, H=t_fl, O=0.0).rotateY(90.0).translate((x_fl, 0.0, 0.0))
    o_main.uniteWith(o_flf)
    o_flf.erase()

    o_box = CYLINDER(s, R=R_S, H=L_BOX, O=0.0).rotateY(90.0).translate((x_fl - L_BOX, 0.0, 0.0))
    o_main.uniteWith(o_box)
    o_box.erase()

    o_hd = ELLIPSOIDHEAD(s, R=R_S).rotateY(-90.0).translate((x_fl - L_BOX, 0.0, 0.0))
    o_main.uniteWith(o_hd)
    o_hd.erase()

    # 3. 后端浮头腔：壳体扩径段 + 过渡锥 + 浮头盖 + 后端平盖
    #    扩径段外径 R_F，长度 L_FLOAT，从 x=L_TUBE 起
    o_ft = CYLINDER(s, R=R_F, H=t_fl, O=0.0).rotateY(90.0).translate((L_TUBE - t_fl, 0.0, 0.0))
    o_main.uniteWith(o_ft)
    o_ft.erase()

    o_fb = CYLINDER(s, R=R_F, H=L_FLOAT, O=0.0).rotateY(90.0).translate((L_TUBE, 0.0, 0.0))
    o_main.uniteWith(o_fb)
    o_fb.erase()

    # 浮头盖：后端可拆平盖，直径略大于浮头腔
    x_fc = L_TUBE + L_FLOAT
    o_fc_fl = CYLINDER(s, R=R_F + 25.0, H=t_fl, O=0.0).rotateY(90.0).translate((x_fc, 0.0, 0.0))
    o_main.uniteWith(o_fc_fl)
    o_fc_fl.erase()

    o_fc = CYLINDER(s, R=R_F, H=t_fl * 1.1, O=0.0).rotateY(90.0).translate((x_fc + t_fl, 0.0, 0.0))
    o_main.uniteWith(o_fc)
    o_fc.erase()

    # 浮头腔顶部的排气/放空短节（浮头式典型附件）
    o_ft_vent = CYLINDER(s, R=max(20.0, R_F * 0.06), H=R_F * 0.30, O=0.0).translate((L_TUBE + L_FLOAT * 0.5, 0.0, R_F * 0.85))
    o_main.uniteWith(o_ft_vent)
    o_ft_vent.erase()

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

    ports = []

    # 5. 壳程接管：进口侧带外导流筒（防冲板），出口侧普通
    r_ns, r_nsf, t_nsf = _std_noz_dims(NOZ_S)
    x_in = L_TUBE * 0.16
    x_out = L_TUBE * 0.84

    # 壳程进口 (上方) + 防冲板
    z_face = R_S + NOZ_EXT
    o_p = CYLINDER(s, R=r_ns, H=R_S * 0.35 + NOZ_EXT, O=0.0).translate((x_in, 0.0, R_S * 0.65))
    o_f = CYLINDER(s, R=r_nsf, H=t_nsf, O=0.0).translate((x_in, 0.0, z_face - t_nsf))
    o_main.uniteWith(o_p)
    o_p.erase()
    o_main.uniteWith(o_f)
    o_f.erase()
    ports.append(((x_in, 0.0, z_face), (0.0, 0.0, 1.0)))

    # 防冲板
    baffle_w = max(260.0, NOZ_S * 2.2)
    baffle_t = 12.0
    o_baf = CORNERBOX(s, L=baffle_w, W=baffle_w * 0.8, H=baffle_t).translate(
        (x_in - baffle_w / 2.0, -baffle_w * 0.4, R_S - baffle_t - 60.0))
    o_main.uniteWith(o_baf)
    o_baf.erase()
    # 防冲板支撑立柱
    for sy in (-1.0, 1.0):
        o_post = CYLINDER(s, R=10.0, H=60.0, O=0.0).translate(
            (x_in, sy * baffle_w * 0.3, R_S - baffle_t - 62.0))
        o_main.uniteWith(o_post)
        o_post.erase()

    # 壳程出口 (下方)
    z_face_o = -(R_S + NOZ_EXT)
    o_p2 = CYLINDER(s, R=r_ns, H=R_S * 0.35 + NOZ_EXT, O=0.0).rotateX(180.0).translate((x_out, 0.0, -R_S * 0.65))
    o_f2 = CYLINDER(s, R=r_nsf, H=t_nsf, O=0.0).rotateX(180.0).translate((x_out, 0.0, z_face_o + t_nsf))
    o_main.uniteWith(o_p2)
    o_p2.erase()
    o_main.uniteWith(o_f2)
    o_f2.erase()
    ports.append(((x_out, 0.0, z_face_o), (0.0, 0.0, -1.0)))

    # 6. 管程接管：前端管箱上下各一只
    r_nt, r_ntf, t_ntf = _std_noz_dims(NOZ_T)
    x_nt = x_fl - L_BOX * 0.55
    for up in (True, False):
        if up:
            zf = R_S + NOZ_EXT
            o_p3 = CYLINDER(s, R=r_nt, H=R_S * 0.35 + NOZ_EXT, O=0.0).translate((x_nt, 0.0, R_S * 0.65))
            o_f3 = CYLINDER(s, R=r_ntf, H=t_ntf, O=0.0).translate((x_nt, 0.0, zf - t_ntf))
            ports.append(((x_nt, 0.0, zf), (0.0, 0.0, 1.0)))
        else:
            zf = -(R_S + NOZ_EXT)
            o_p3 = CYLINDER(s, R=r_nt, H=R_S * 0.35 + NOZ_EXT, O=0.0).rotateX(180.0).translate((x_nt, 0.0, -R_S * 0.65))
            o_f3 = CYLINDER(s, R=r_ntf, H=t_ntf, O=0.0).rotateX(180.0).translate((x_nt, 0.0, zf + t_ntf))
            ports.append(((x_nt, 0.0, zf), (0.0, 0.0, -1.0)))
        o_main.uniteWith(o_p3)
        o_p3.erase()
        o_main.uniteWith(o_f3)
        o_f3.erase()

    for p, v in ports:
        o_main.setColor(155)
        s.setPoint(p, v)

    s.setLinearDimension('L_TUBE', (0.0, 0.0, 0.0), (L_TUBE, 0.0, 0.0))
    s.setLinearDimension('A_SADDLE', (L_TUBE * 0.5 - half_a, -sad_w * 0.5, -H_SADDLE),
                         (L_TUBE * 0.5 + half_a, -sad_w * 0.5, -H_SADDLE))
