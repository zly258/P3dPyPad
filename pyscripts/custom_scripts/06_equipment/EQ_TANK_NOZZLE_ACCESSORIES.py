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


@activate(Group="Equipment",
          TooltipShort=u"储罐顶附件集成包 (API 650 / HG/T 21515)",
          TooltipLong=u"储罐顶接管附件集成包单实体总成，含公共圆形加强底座、罐顶人孔、阻火呼吸阀立管罩、量油孔与泡沫/紧急泄压口（0 端口中心基准）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"储罐顶附件包公共底座直径、人孔通径、呼吸阀与量油孔包络尺寸")
@param(D_PKG=LENGTH, TooltipShort=u"附件包底座直径", TooltipLong=u"公共圆形安装加强底座外径 (mm)", Ask4Dist=True)
@param(D_MANHOLE=LENGTH, TooltipShort=u"罐顶人孔通径", TooltipLong=u"人孔筒节公称直径 (mm)")
@param(H_PKG=LENGTH, TooltipShort=u"附件包总高", TooltipLong=u"公共底座底面至最高附件顶面高度 (mm)", Ask4Dist=True)
@param(D_VENT=LENGTH, TooltipShort=u"呼吸阀口通径", TooltipLong=u"阻火呼吸阀接管公称通径 (mm)")
@param(T_BASE=LENGTH, TooltipShort=u"公共底座厚度", TooltipLong=u"罐顶公共加强底板厚度 (mm)")
def EQ_TANK_NOZZLE_ACCESSORIES(
    s,
    D_PKG=500.0,
    D_MANHOLE=200.0,
    H_PKG=420.0,
    D_VENT=80.0,
    T_BASE=16.0,
    ID=u"EQ_TANK_NOZZLE_ACCESSORIES",
    **kw
):
    u"""API 650 / HG/T 21515 系列储罐顶附件集成包 (0 端口中心基准，公共连接底座底面在 Z=0，确保所有附件通过公共底板形成单实体总成)。"""
    D_PKG = max(400.0, float(D_PKG))
    R_BASE = D_PKG * 0.5
    D_MANHOLE = max(150.0, min(D_PKG * 0.45, float(D_MANHOLE)))
    H_PKG = max(300.0, float(H_PKG))
    D_VENT = max(50.0, min(D_PKG * 0.22, float(D_VENT)))
    T_BASE = max(12.0, min(40.0, float(T_BASE)))

    # 1. 公共圆形加强安装底座 (Z: 0 -> T_BASE)，统一连接所有罐顶附件确保单实体输出
    o_main = CYLINDER(s, R=R_BASE, H=T_BASE, O=0.0)
    z_join = T_BASE - 4.0

    # 2. 罐顶人孔总成（偏置在 -X 侧：带颈筒节 + 法兰环 + 盲盖 + 顶部提手）
    r_mh = D_MANHOLE * 0.5
    x_mh = -R_BASE * 0.36
    h_mh = max(120.0, H_PKG * 0.42)
    o_mh_neck = CYLINDER(s, R=r_mh, H=h_mh + 4.0, O=0.0).translate((x_mh, 0.0, z_join))
    o_main.uniteWith(o_mh_neck)
    o_mh_neck.erase()

    r_mh_fl = r_mh * 1.24
    t_mh_fl = max(14.0, min(28.0, D_MANHOLE * 0.055))
    o_mh_fl = CYLINDER(s, R=r_mh_fl, H=t_mh_fl, O=0.0).translate((x_mh, 0.0, T_BASE + h_mh - t_mh_fl))
    o_main.uniteWith(o_mh_fl)
    o_mh_fl.erase()

    o_mh_cov = CYLINDER(s, R=r_mh_fl * 0.96, H=t_mh_fl * 0.85, O=0.0).translate((x_mh, 0.0, T_BASE + h_mh - 2.0))
    o_main.uniteWith(o_mh_cov)
    o_mh_cov.erase()

    # 人孔盖顶部提手凸耳（深入盲盖内部保证单实体融合）
    h_lug = max(24.0, min(55.0, D_MANHOLE * 0.12))
    w_lug = max(16.0, r_mh * 0.16)
    l_lug = r_mh * 0.75
    o_hdl = CORNERBOX(s, L=l_lug, W=w_lug, H=h_lug + 8.0).translate(
        (x_mh - l_lug * 0.5, -w_lug * 0.5, T_BASE + h_mh + t_mh_fl * 0.85 - 8.0)
    )
    o_main.uniteWith(o_hdl)
    o_hdl.erase()

    # 3. 阻火呼吸阀立管总成（偏置在 +X, +Y 侧，到达总高 H_PKG）
    r_v = D_VENT * 0.5
    x_v = R_BASE * 0.34
    y_v = R_BASE * 0.24
    h_v_neck = max(140.0, (H_PKG - T_BASE) * 0.62)
    o_v_neck = CYLINDER(s, R=r_v, H=h_v_neck + 4.0, O=0.0).translate((x_v, y_v, z_join))
    o_main.uniteWith(o_v_neck)
    o_v_neck.erase()

    # 阻火芯壳体圆盘
    r_arr = max(r_v * 1.75, 52.0)
    h_arr = max(48.0, (H_PKG - T_BASE) * 0.18)
    z_arr = T_BASE + h_v_neck - 4.0
    o_arr = CYLINDER(s, R=r_arr, H=h_arr, O=0.0).translate((x_v, y_v, z_arr))
    o_main.uniteWith(o_arr)
    o_arr.erase()

    # 呼吸阀防雨顶罩（顶面精确位于 Z = H_PKG）
    z_hood = z_arr + h_arr - 4.0
    h_hood = max(40.0, H_PKG - z_hood)
    o_hood = CYLINDER(s, R=r_arr * 1.12, H=h_hood, O=0.0).translate((x_v, y_v, z_hood))
    o_main.uniteWith(o_hood)
    o_hood.erase()

    # 4. 量油孔/采样孔（偏置在 +X, -Y 侧：立管 + 脚踏翻盖块）
    r_gh = max(28.0, min(85.0, D_VENT * 0.55))
    x_gh = R_BASE * 0.36
    y_gh = -R_BASE * 0.30
    h_gh = max(110.0, (H_PKG - T_BASE) * 0.45)
    o_gh = CYLINDER(s, R=r_gh, H=h_gh + 4.0, O=0.0).translate((x_gh, y_gh, z_join))
    o_main.uniteWith(o_gh)
    o_gh.erase()
    o_gh_cap = CYLINDER(s, R=r_gh * 1.32, H=max(18.0, r_gh * 0.38), O=0.0).translate((x_gh, y_gh, T_BASE + h_gh - 2.0))
    o_main.uniteWith(o_gh_cap)
    o_gh_cap.erase()
    ped_l = r_gh * 1.4
    ped_w = r_gh * 0.55
    ped_h = max(14.0, r_gh * 0.25)
    o_pedal = CORNERBOX(s, L=ped_l, W=ped_w, H=ped_h).translate(
        (x_gh, y_gh - ped_w * 0.5, T_BASE + h_gh - 2.0)
    )
    o_main.uniteWith(o_pedal)
    o_pedal.erase()

    # 5. 紧急泄压/泡沫接管口（偏置在 0, -Y 侧）
    r_em = max(32.0, min(110.0, D_VENT * 0.65))
    y_em = -R_BASE * 0.46
    h_em = max(95.0, (H_PKG - T_BASE) * 0.34)
    o_em = CYLINDER(s, R=r_em, H=h_em + 4.0, O=0.0).translate((0.0, y_em, z_join))
    o_main.uniteWith(o_em)
    o_em.erase()
    o_em_fl = CYLINDER(s, R=r_em * 1.38, H=max(16.0, r_em * 0.32), O=0.0).translate((0.0, y_em, T_BASE + h_em - 2.0))
    o_main.uniteWith(o_em_fl)
    o_em_fl.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('D_PKG', (-R_BASE, 0.0, 0.0), (R_BASE, 0.0, 0.0))
    s.setLinearDimension('H_PKG', (0.0, 0.0, 0.0), (0.0, 0.0, H_PKG))
