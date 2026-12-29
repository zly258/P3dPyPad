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
    50: (60.3, 165.0, 18.0), 80: (88.9, 200.0, 20.0), 100: (114.3, 220.0, 20.0),
    150: (168.3, 285.0, 22.0), 200: (219.1, 340.0, 24.0), 250: (273.0, 405.0, 26.0),
    300: (323.9, 460.0, 28.0), 350: (355.6, 520.0, 30.0), 400: (406.4, 580.0, 32.0),
}


def _std_noz_dims(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od / 2.0, d_fl / 2.0, t_fl
    od = float(dn_val) * 1.05
    return od / 2.0, (od + 110.0) / 2.0, 22.0


@activate(Group="Equipment",
          TooltipShort=u"外填料函浮头式换热器 (TEMA / GB/T 151 AEP)",
          TooltipLong=u"TEMA / GB/T 151 AEP 型卧式外填料函浮头换热器，含 A 型可拆平盖前管箱、E 型单程壳体、P 型后端外填料函压盖与伸出式浮头筒盖、双鞍座与四法兰接管",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"AEP 型外填料函浮头换热器壳径、管长、管箱、鞍座及接管尺寸")
@param(D_SHELL=LENGTH, TooltipShort=u"壳体公称直径", TooltipLong=u"换热器壳体公称直径 DN (mm)")
@param(L_TUBE=LENGTH, TooltipShort=u"换热管直段长", TooltipLong=u"E 型壳体直段长度 L (mm)", Ask4Dist=True)
@param(L_BOX=LENGTH, TooltipShort=u"前管箱长度", TooltipLong=u"A 型平盖前管箱筒节长度 (mm)")
@param(H_SADDLE=LENGTH, TooltipShort=u"鞍座中心高", TooltipLong=u"鞍座底板底面至壳体中心线高度 H (mm)", Ask4Dist=True)
@param(A_SADDLE=LENGTH, TooltipShort=u"鞍座间距", TooltipLong=u"双鞍座中心间距 A (mm)", Ask4Dist=True)
@param(NOZ_S=LENGTH, TooltipShort=u"壳程接管DN", TooltipLong=u"壳程进出口接管公称通径 DN (mm)")
@param(NOZ_T=LENGTH, TooltipShort=u"管程接管DN", TooltipLong=u"管程进出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出高", TooltipLong=u"接管法兰密封面距壳体外壁高度 (mm)")
def EQ_HEAT_EXCHANGER_AEP(
    s,
    D_SHELL=400.0,
    L_TUBE=1500.0,
    L_BOX=360.0,
    H_SADDLE=480.0,
    A_SADDLE=900.0,
    NOZ_S=80.0,
    NOZ_T=80.0,
    NOZ_EXT=220.0,
    ID=u"EQ_HEAT_EXCHANGER_AEP",
    **kw
):
    u"""TEMA AEP 外填料函浮头式换热器 (壳体沿 X:[0, L_TUBE]，前端 A 型可拆平盖管箱在 -X，后端 P 型外填料函压盖与缩径浮头裙在 +X，鞍座底面在 Z=-H_SADDLE)。"""
    D_SHELL = max(300.0, float(D_SHELL))
    R_S = D_SHELL / 2.0
    L_TUBE = max(1000.0, float(L_TUBE))
    L_BOX = max(240.0, float(L_BOX))
    H_SADDLE = max(R_S + 140.0, float(H_SADDLE))
    A_SADDLE = min(L_TUBE - 320.0, max(500.0, float(A_SADDLE)))
    NOZ_S = max(50.0, float(NOZ_S))
    NOZ_T = max(50.0, float(NOZ_T))
    NOZ_EXT = max(140.0, float(NOZ_EXT))

    t_fl = max(36.0, min(72.0, D_SHELL * 0.058))
    t_cov = max(32.0, min(64.0, D_SHELL * 0.052))
    r_fl_main = R_S + max(48.0, D_SHELL * 0.072)

    # 1. E 型主壳体 (X: 0 -> L_TUBE)
    o_main = CYLINDER(s, R=R_S, H=L_TUBE, O=0.0).rotateY(90.0)

    # 2. A 型前端管箱 (-X): 管板主法兰 + 前管箱筒节 + 前端法兰 + 可拆平盖
    o_ts_f = CYLINDER(s, R=r_fl_main, H=t_fl, O=0.0).rotateY(90.0).translate((-t_fl + 4.0, 0.0, 0.0))
    o_main.uniteWith(o_ts_f)
    o_ts_f.erase()

    x_fbox_start = -t_fl - L_BOX + 4.0
    o_fbox = CYLINDER(s, R=R_S, H=L_BOX + 4.0, O=0.0).rotateY(90.0).translate((x_fbox_start, 0.0, 0.0))
    o_main.uniteWith(o_fbox)
    o_fbox.erase()

    o_fcov_fl = CYLINDER(s, R=r_fl_main, H=t_fl * 0.75, O=0.0).rotateY(90.0).translate(
        (x_fbox_start - t_fl * 0.75 + 2.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_fcov_fl)
    o_fcov_fl.erase()

    o_fcov = CYLINDER(s, R=r_fl_main * 0.96, H=t_cov, O=0.0).rotateY(90.0).translate(
        (x_fbox_start - t_fl * 0.75 - t_cov + 4.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_fcov)
    o_fcov.erase()

    # 3. P 型后端外填料函浮头 (+X): 壳体尾端填料函箱法兰 + 填料压盖环 + 缩径浮头伸出裙筒 + 浮头端盖法兰
    l_stuff = max(110.0, min(220.0, D_SHELL * 0.16))
    o_sbox = CYLINDER(s, R=r_fl_main * 1.02, H=l_stuff, O=0.0).rotateY(90.0).translate((L_TUBE - 4.0, 0.0, 0.0))
    o_main.uniteWith(o_sbox)
    o_sbox.erase()

    # 填料压盖法兰环
    x_gland = L_TUBE + l_stuff - 8.0
    o_gland = CYLINDER(s, R=r_fl_main * 0.94, H=t_fl * 0.72, O=0.0).rotateY(90.0).translate((x_gland, 0.0, 0.0))
    o_main.uniteWith(o_gland)
    o_gland.erase()

    # 缩径外浮头伸出裙筒（P 型典型标志：外径略小于壳体，穿过外填料函轴向自由伸缩）
    r_skirt = R_S * 0.86
    l_skirt = max(180.0, L_BOX * 0.62)
    x_skirt = x_gland + t_fl * 0.72 - 4.0
    o_skirt = CYLINDER(s, R=r_skirt, H=l_skirt, O=0.0).rotateY(90.0).translate((x_skirt, 0.0, 0.0))
    o_main.uniteWith(o_skirt)
    o_skirt.erase()

    # 浮头端盖螺栓法兰与平盖
    x_fhead = x_skirt + l_skirt - 4.0
    r_fhead_fl = r_skirt + max(42.0, D_SHELL * 0.065)
    o_fh_fl = CYLINDER(s, R=r_fhead_fl, H=t_fl * 0.75, O=0.0).rotateY(90.0).translate((x_fhead, 0.0, 0.0))
    o_main.uniteWith(o_fh_fl)
    o_fh_fl.erase()
    o_fh_cov = CYLINDER(s, R=r_fhead_fl * 0.96, H=t_cov * 0.9, O=0.0).rotateY(90.0).translate(
        (x_fhead + t_fl * 0.75 - 2.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_fh_cov)
    o_fh_cov.erase()

    # 4. 双鞍座 (精确止于 Z = -H_SADDLE，不穿透底板)
    half_a = A_SADDLE / 2.0
    sad_l = max(180.0, D_SHELL * 0.26)
    sad_w = max(D_SHELL * 0.78, 320.0)
    base_t = max(18.0, min(38.0, D_SHELL * 0.025))
    web_t = max(14.0, min(28.0, D_SHELL * 0.02))
    z_base_top = -H_SADDLE + base_t
    for xc in (L_TUBE * 0.5 - half_a, L_TUBE * 0.5 + half_a):
        o_bp = CORNERBOX(s, L=sad_l, W=sad_w, H=base_t).translate((xc - sad_l / 2.0, -sad_w / 2.0, -H_SADDLE))
        o_main.uniteWith(o_bp)
        o_bp.erase()

        web_h = max(20.0, (-R_S * 0.35) - z_base_top)
        o_web = CORNERBOX(s, L=web_t, W=sad_w * 0.88, H=web_h).translate(
            (xc - web_t / 2.0, -sad_w * 0.44, z_base_top - 2.0)
        )
        o_main.uniteWith(o_web)
        o_web.erase()

        for sx in (-1.0, 1.0):
            o_rib = CORNERBOX(s, L=sad_l * 0.80, W=web_t, H=web_h * 0.85).translate(
                (xc - sad_l * 0.40, sx * sad_w * 0.32 - web_t / 2.0, z_base_top - 2.0)
            )
            o_main.uniteWith(o_rib)
            o_rib.erase()

    # 5. 四法兰接管: 管程进/出(前管箱顶/底，双管程典型布置) + 壳程进/出(壳体两端顶/底)
    r_nt, r_flt, t_flt = _std_noz_dims(NOZ_T)
    r_ns, r_fls, t_fls = _std_noz_dims(NOZ_S)
    z_port = R_S + NOZ_EXT

    x_t = -t_fl - L_BOX * 0.5 + 4.0
    x_s1 = max(r_fls + 80.0, L_TUBE * 0.18)
    x_s2 = min(L_TUBE - r_fls - 80.0, L_TUBE * 0.82)

    def _add_noz(x_pos, z_sign, r_n, r_f, t_f):
        if z_sign > 0:
            o_n = CYLINDER(s, R=r_n, H=NOZ_EXT + R_S * 0.35, O=0.0).translate((x_pos, 0.0, R_S * 0.65))
            o_f = CYLINDER(s, R=r_f, H=t_f, O=0.0).translate((x_pos, 0.0, z_port - t_f))
        else:
            o_n = CYLINDER(s, R=r_n, H=NOZ_EXT + R_S * 0.35, O=0.0).translate((x_pos, 0.0, -z_port))
            o_f = CYLINDER(s, R=r_f, H=t_f, O=0.0).translate((x_pos, 0.0, -z_port))
        o_main.uniteWith(o_n)
        o_n.erase()
        o_main.uniteWith(o_f)
        o_f.erase()

    _add_noz(x_t, 1.0, r_nt, r_flt, t_flt)
    _add_noz(x_t, -1.0, r_nt, r_flt, t_flt)
    _add_noz(x_s1, 1.0, r_ns, r_fls, t_fls)
    _add_noz(x_s2, -1.0, r_ns, r_fls, t_fls)

    o_main.setColor(155)

    # v3 refinement: TEMA shell girth flange collars & bronze bolt ring accents
    _v3_sr = D_SHELL * 0.5
    _v3_fl = None
    for _xf in (-0.42, 0.0, 0.42):
        _vr = CYLINDER(s, R=_v3_sr * 1.09, H=max(28.0, D_SHELL * 0.045), O=_v3_sr * 0.99).rotateY(90.0).translate((0.0 + L_TUBE * _xf - max(14.0, D_SHELL * 0.022), 0.0, 0.0))
        if _v3_fl is None:
            _v3_fl = _vr
        else:
            _v3_fl.uniteWith(_vr); _vr.erase()
    _v3_fl.setColor(253)

    s.setPoint((x_t, 0.0, z_port), (0.0, 0.0, 1.0))
    s.setPoint((x_t, 0.0, -z_port), (0.0, 0.0, -1.0))
    s.setPoint((x_s1, 0.0, z_port), (0.0, 0.0, 1.0))
    s.setPoint((x_s2, 0.0, -z_port), (0.0, 0.0, -1.0))
    s.setLinearDimension('L_TUBE', (0.0, 0.0, 0.0), (L_TUBE, 0.0, 0.0))
    s.setLinearDimension('H_SADDLE', (L_TUBE * 0.5, 0.0, -H_SADDLE), (L_TUBE * 0.5, 0.0, 0.0))
    s.setLinearDimension('A_SADDLE', (L_TUBE * 0.5 - half_a, 0.0, -H_SADDLE), (L_TUBE * 0.5 + half_a, 0.0, -H_SADDLE))
