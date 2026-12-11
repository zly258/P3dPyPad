# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except Exception:
    pass

from varmain.primitiv import *
from varmain.var_basic import *
from aqa.math import *

@activate(
    Group="Instrument",
    TooltipShort=u"均速管流量计(阿牛巴)",
    TooltipLong=u"均速管(阿牛巴)差压流量计，含法兰测量管段、对侧支撑座、插入颈、三阀组与一体化差压变送器表头，参考 ISO 3966 与工程样本包络",
    LengthUnit="mm",
    Ports="3",
)
@group("MainDimensions")
@param(D=LENGTH, TooltipShort=u"主管道外径", TooltipLong=u"测量管段主管外径(mm)")
@param(L=LENGTH, Ask4Dist=True, TooltipShort=u"管段总长", TooltipLong=u"法兰面至法兰面结构长度(mm)")
@param(FLG_D=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"过程连接法兰外径(mm)")
@param(FLG_T=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"过程连接法兰厚度(mm)")
@param(PROBE_W=LENGTH, TooltipShort=u"测杆宽度", TooltipLong=u"均速管检测杆宽度(mm)")
@param(NECK_H=LENGTH, TooltipShort=u"插入颈高度", TooltipLong=u"管壁顶部至三阀组底部高度(mm)")
@param(HEAD_H=LENGTH, TooltipShort=u"表头总高", TooltipLong=u"三阀组及一体化差压变送器表头高度(mm)")
@param(HEAD_D=LENGTH, TooltipShort=u"表头直径", TooltipLong=u"差压变送器外壳直径(mm)")
@group(Name="meaningless enum")
@enum(1, "align X")
@enum(2, "align Y")
@enum(3, "align Z")
def INST_FLOW_AVERAGING_PITOT(
    s,
    D=114.3,
    L=300.0,
    FLG_D=220.0,
    FLG_T=22.0,
    PROBE_W=28.0,
    NECK_H=160.0,
    HEAD_H=150.0,
    HEAD_D=110.0,
    ID="INST_FLOW_AVERAGING_PITOT",
    **kw
):
    r_pipe = max(D * 0.5, 25.0)
    l_tot = max(L, 180.0)
    r_flg = max(FLG_D * 0.5, r_pipe + 20.0)
    t_flg = max(FLG_T, 14.0)
    w_probe = max(PROBE_W, 18.0)
    h_neck = max(NECK_H, 80.0)
    h_head = max(HEAD_H, 90.0)
    d_head = max(HEAD_D, 75.0)

    # 1. 主测量管段（沿 X 轴 -L/2 ~ +L/2）
    body = CYLINDER(s, R=r_pipe, H=l_tot, O=0.0).rotateY(90.0).translate((-l_tot * 0.5, 0.0, 0.0))

    # 2. 两端过程法兰
    flg_l = CYLINDER(s, R=r_flg, H=t_flg, O=0.0).rotateY(90.0).translate((-l_tot * 0.5, 0.0, 0.0))
    body.uniteWith(flg_l)
    flg_l.erase()

    flg_r = CYLINDER(s, R=r_flg, H=t_flg, O=0.0).rotateY(90.0).translate((l_tot * 0.5 - t_flg, 0.0, 0.0))
    body.uniteWith(flg_r)
    flg_r.erase()

    # 3. 对侧底部定位支撑座（大口径防振支撑）
    bot_boss_h = max(24.0, w_probe * 0.85)
    bot_boss = CYLINDER(s, R=w_probe * 0.72, H=bot_boss_h + 12.0, O=0.0).translate(
        (0.0, 0.0, -r_pipe - bot_boss_h)
    )
    body.uniteWith(bot_boss)
    bot_boss.erase()

    # 4. 顶部安装短节、连接法兰对与散热颈
    collar_h = min(h_neck * 0.32, 55.0)
    collar = CYLINDER(s, R=w_probe * 0.95, H=collar_h + 14.0, O=0.0).translate((0.0, 0.0, r_pipe - 14.0))
    body.uniteWith(collar)
    collar.erase()

    neck_flg_t = min(h_neck * 0.20, 32.0)
    neck_flg = CYLINDER(s, R=w_probe * 1.65, H=neck_flg_t, O=0.0).translate(
        (0.0, 0.0, r_pipe + collar_h - 3.0)
    )
    body.uniteWith(neck_flg)
    neck_flg.erase()

    stem = CYLINDER(s, R=w_probe * 0.62, H=h_neck - collar_h + 12.0, O=0.0).translate(
        (0.0, 0.0, r_pipe + collar_h - 6.0)
    )
    body.uniteWith(stem)
    stem.erase()

    # 5. 一体化三阀组阀块及手轮
    z_man_bot = r_pipe + h_neck - 6.0
    h_man = h_head * 0.34
    man_w = d_head * 0.95
    man_d = d_head * 0.52
    manifold = BOX(s, L=man_w, W=man_d, H=h_man + 6.0).translate((0.0, 0.0, z_man_bot + (h_man + 6.0) * 0.5))
    body.uniteWith(manifold)
    manifold.erase()

    for sx in (-man_w * 0.32, 0.0, man_w * 0.32):
        val_stem = CYLINDER(s, R=6.5, H=man_d * 0.5 + 22.0, O=0.0).rotateX(-90.0).translate(
            (sx, 0.0, z_man_bot + h_man * 0.55)
        )
        body.uniteWith(val_stem)
        val_stem.erase()
        t_bar = CYLINDER(s, R=4.5, H=34.0, O=0.0).rotateY(90.0).translate(
            (sx - 17.0, man_d * 0.5 + 19.0, z_man_bot + h_man * 0.55)
        )
        body.uniteWith(t_bar)
        t_bar.erase()

    # 6. 差压变送器膜盒颈与圆柱形显示表头
    z_sens_bot = r_pipe + h_neck + h_man - 4.0
    h_sens = h_head * 0.28
    sensor = CYLINDER(s, R=d_head * 0.34, H=h_sens + 8.0, O=0.0).translate((0.0, 0.0, z_sens_bot))
    body.uniteWith(sensor)
    sensor.erase()

    r_housing = min(d_head * 0.36, h_head * 0.22)
    z_housing_c = r_pipe + h_neck + h_head * 0.72
    housing = CYLINDER(s, R=r_housing, H=d_head * 0.88, O=0.0).rotateX(90.0).translate(
        (0.0, d_head * 0.44, z_housing_c)
    )
    body.uniteWith(housing)
    housing.erase()

    # 7. 顶部电气/引压表头接口凸台（顶面精确位于 Z = r_pipe + h_neck + h_head）
    z_top = r_pipe + h_neck + h_head
    z_boss_bot = z_housing_c
    top_boss = CYLINDER(s, R=16.0, H=z_top - z_boss_bot, O=0.0).translate((0.0, 0.0, z_boss_bot))
    body.uniteWith(top_boss)
    top_boss.erase()

    # 端口：Port1 入口(-X) / Port2 出口(+X) / Port3 顶部表头接口(+Z)
    s.setPoint((-l_tot * 0.5, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((l_tot * 0.5, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (-l_tot * 0.5, 0.0, 0.0), (l_tot * 0.5, 0.0, 0.0))
