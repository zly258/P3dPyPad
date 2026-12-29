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
          TooltipShort=u"固定管板整体管箱换热器 (TEMA / GB/T 151 NEN)",
          TooltipLong=u"TEMA / GB/T 151 NEN 型卧式固定管板换热器，含前/后端与壳体焊为一体的 N 型整体管箱及可拆平盖、E 型单程壳体、双鞍座与四法兰接管",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"NEN 型固定管板换热器壳径、管长、整体管箱、鞍座及接管尺寸")
@param(D_SHELL=LENGTH, TooltipShort=u"壳体公称直径", TooltipLong=u"换热器壳体公称直径 DN (mm)")
@param(L_TUBE=LENGTH, TooltipShort=u"换热管直段长", TooltipLong=u"E 型壳体直段长度 L (mm)", Ask4Dist=True)
@param(L_BOX=LENGTH, TooltipShort=u"N型管箱长度", TooltipLong=u"前/后 N 型整体管箱筒节长度 (mm)")
@param(H_SADDLE=LENGTH, TooltipShort=u"鞍座中心高", TooltipLong=u"鞍座底板底面至壳体中心线高度 H (mm)", Ask4Dist=True)
@param(A_SADDLE=LENGTH, TooltipShort=u"鞍座间距", TooltipLong=u"双鞍座中心间距 A (mm)", Ask4Dist=True)
@param(NOZ_S=LENGTH, TooltipShort=u"壳程接管DN", TooltipLong=u"壳程进出口接管公称通径 DN (mm)")
@param(NOZ_T=LENGTH, TooltipShort=u"管程接管DN", TooltipLong=u"管程进出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出高", TooltipLong=u"接管法兰密封面距壳体外壁高度 (mm)")
def EQ_HEAT_EXCHANGER_NEN(
    s,
    D_SHELL=400.0,
    L_TUBE=1500.0,
    L_BOX=340.0,
    H_SADDLE=480.0,
    A_SADDLE=900.0,
    NOZ_S=80.0,
    NOZ_T=80.0,
    NOZ_EXT=220.0,
    ID=u"EQ_HEAT_EXCHANGER_NEN",
    **kw
):
    u"""TEMA NEN 卧式固定管板换热器 (N 型管箱与管板及壳体整体焊接，无壳体-管箱大法兰，仅两端设可拆平盖法兰，鞍座底面在 Z=-H_SADDLE)。"""
    D_SHELL = max(300.0, float(D_SHELL))
    R_S = D_SHELL / 2.0
    L_TUBE = max(1000.0, float(L_TUBE))
    L_BOX = max(220.0, float(L_BOX))
    H_SADDLE = max(R_S + 140.0, float(H_SADDLE))
    A_SADDLE = min(L_TUBE - 320.0, max(500.0, float(A_SADDLE)))
    NOZ_S = max(50.0, float(NOZ_S))
    NOZ_T = max(50.0, float(NOZ_T))
    NOZ_EXT = max(140.0, float(NOZ_EXT))

    t_ts = max(32.0, min(64.0, D_SHELL * 0.05))
    t_fl = max(34.0, min(68.0, D_SHELL * 0.055))
    t_cov = max(30.0, min(60.0, D_SHELL * 0.05))
    r_ts_collar = R_S + max(18.0, D_SHELL * 0.028)
    r_fl_end = R_S + max(46.0, D_SHELL * 0.070)

    # 1. 整体贯通筒体（N型前管箱 + E型壳体 + N型后管箱连续焊接一体，区别于 AEL 的管板大法兰）
    total_cyl = L_TUBE + 2.0 * L_BOX
    o_main = CYLINDER(s, R=R_S, H=total_cyl, O=0.0).rotateY(90.0).translate((-L_BOX, 0.0, 0.0))

    # 前后整体焊接管板加强圈（N 型典型特征：窄外缘焊环，非螺栓大法兰）
    for x_ts in (-t_ts * 0.5, L_TUBE - t_ts * 0.5):
        o_col = CYLINDER(s, R=r_ts_collar, H=t_ts, O=0.0).rotateY(90.0).translate((x_ts, 0.0, 0.0))
        o_main.uniteWith(o_col)
        o_col.erase()

    # 2. 前端 (-X) 与后端 (+X) 管箱可拆平盖法兰及端盖
    o_ffl = CYLINDER(s, R=r_fl_end, H=t_fl, O=0.0).rotateY(90.0).translate((-L_BOX - t_fl + 4.0, 0.0, 0.0))
    o_main.uniteWith(o_ffl)
    o_ffl.erase()

    o_fcov = CYLINDER(s, R=r_fl_end * 0.96, H=t_cov, O=0.0).rotateY(90.0).translate(
        (-L_BOX - t_fl - t_cov + 6.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_fcov)
    o_fcov.erase()

    o_rfl = CYLINDER(s, R=r_fl_end, H=t_fl, O=0.0).rotateY(90.0).translate((L_TUBE + L_BOX - 4.0, 0.0, 0.0))
    o_main.uniteWith(o_rfl)
    o_rfl.erase()

    o_rcov = CYLINDER(s, R=r_fl_end * 0.96, H=t_cov, O=0.0).rotateY(90.0).translate(
        (L_TUBE + L_BOX + t_fl - 6.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_rcov)
    o_rcov.erase()

    # 3. 双鞍座 (精确止于 Z = -H_SADDLE，不穿透底板)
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

    # 4. 四法兰接管: 管程进(前管箱顶) / 管程出(后管箱底) + 壳程进(壳体前顶) / 壳程出(壳体后底)
    r_nt, r_flt, t_flt = _std_noz_dims(NOZ_T)
    r_ns, r_fls, t_fls = _std_noz_dims(NOZ_S)
    z_port = R_S + NOZ_EXT

    x_tf = -L_BOX * 0.52
    x_tr = L_TUBE + L_BOX * 0.52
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

    _add_noz(x_tf, 1.0, r_nt, r_flt, t_flt)
    _add_noz(x_tr, -1.0, r_nt, r_flt, t_flt)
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

    s.setPoint((x_tf, 0.0, z_port), (0.0, 0.0, 1.0))
    s.setPoint((x_tr, 0.0, -z_port), (0.0, 0.0, -1.0))
    s.setPoint((x_s1, 0.0, z_port), (0.0, 0.0, 1.0))
    s.setPoint((x_s2, 0.0, -z_port), (0.0, 0.0, -1.0))
    s.setLinearDimension('L_TUBE', (0.0, 0.0, 0.0), (L_TUBE, 0.0, 0.0))
    s.setLinearDimension('H_SADDLE', (L_TUBE * 0.5, 0.0, -H_SADDLE), (L_TUBE * 0.5, 0.0, 0.0))
    s.setLinearDimension('A_SADDLE', (L_TUBE * 0.5 - half_a, 0.0, -H_SADDLE), (L_TUBE * 0.5 + half_a, 0.0, -H_SADDLE))
