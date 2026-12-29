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


@activate(Group="Instrument",
          TooltipShort=u"调节阀附件集成包 (IEC 60534 / NAMUR NE 14)",
          TooltipLong=u"气动调节阀侧挂附件集成包，含 NAMUR NE 14 公共安装支架、智能阀门定位器、空气过滤减压阀(AFR)、防爆电磁阀及顶部阀位限位开关盒（0 端口中心基准）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"调节阀附件集成包适配口径、总宽、总高与定位器/过滤减压阀包络尺寸")
@param(DN_VALVE=LENGTH, TooltipShort=u"适配调节阀DN", TooltipLong=u"适配气动调节阀公称通径 DN (mm)")
@param(W_PKG=LENGTH, TooltipShort=u"附件包总宽", TooltipLong=u"支架及定位器/AFR 横向总宽度 W (mm)", Ask4Dist=True)
@param(H_PKG=LENGTH, TooltipShort=u"附件包总高", TooltipLong=u"底部 AFR 滤杯至顶部限位开关盒总高度 H (mm)", Ask4Dist=True)
@param(D_PKG=LENGTH, TooltipShort=u"附件包进深", TooltipLong=u"安装背板至定位器前盖总进深 D (mm)")
def INST_CONTROL_VALVE_ACC(
    s,
    DN_VALVE=50.0,
    W_PKG=240.0,
    H_PKG=280.0,
    D_PKG=135.0,
    ID=u"INST_CONTROL_VALVE_ACC",
    **kw
):
    u"""IEC 60534 / NAMUR NE 14 气动调节阀附件集成包 (0 端口中心基准，NAMUR 安装背板贴于 Y=0，附件向 +Y 展开)。"""
    DN_VALVE = max(25.0, float(DN_VALVE))
    W_PKG = max(180.0, float(W_PKG))
    H_PKG = max(220.0, float(H_PKG))
    D_PKG = max(100.0, float(D_PKG))

    # 1. NAMUR NE 14 公共安装支架背板与侧向托臂（保证全部附件融为单实体）
    t_brk = max(8.0, min(14.0, W_PKG * 0.038))
    w_brk = W_PKG * 0.86
    h_brk = H_PKG * 0.68
    o_main = CORNERBOX(s, L=w_brk, W=t_brk, H=h_brk).translate((-w_brk * 0.5, 0.0, -h_brk * 0.45))

    # 支架背部阀架抱箍块 (-Y 侧安装基准)
    clamp_w = max(48.0, min(95.0, DN_VALVE * 0.35 + 32.0))
    o_clamp = CORNERBOX(s, L=clamp_w, W=18.0, H=h_brk * 0.45).translate((-clamp_w * 0.5, -16.0, -h_brk * 0.22))
    o_main.uniteWith(o_clamp)
    o_clamp.erase()

    # 2. 智能电气阀门定位器（中心偏 +X：主体箱 + 前视窗盖 + 双压力表盘）
    pos_w = W_PKG * 0.44
    pos_h = H_PKG * 0.42
    pos_d = D_PKG * 0.72
    x_pos = W_PKG * 0.14
    z_pos = -pos_h * 0.35
    o_pos = CORNERBOX(s, L=pos_w, W=pos_d, H=pos_h).translate((x_pos - pos_w * 0.5, t_brk - 2.0, z_pos))
    o_main.uniteWith(o_pos)
    o_pos.erase()

    # 定位器前盖视窗凸台
    o_lcd = CORNERBOX(s, L=pos_w * 0.68, W=14.0, H=pos_h * 0.48).translate(
        (x_pos - pos_w * 0.34, t_brk + pos_d - 4.0, z_pos + pos_h * 0.26)
    )
    o_main.uniteWith(o_lcd)
    o_lcd.erase()

    # 定位器底部气源/输出双压力表
    r_g = max(16.0, min(26.0, pos_w * 0.16))
    for gx in (x_pos - pos_w * 0.24, x_pos + pos_w * 0.24):
        o_gs = CYLINDER(s, R=6.0, H=24.0, O=0.0).translate((gx, t_brk + pos_d * 0.55, z_pos - 20.0))
        o_main.uniteWith(o_gs)
        o_gs.erase()
        o_gd = CYLINDER(s, R=r_g, H=16.0, O=0.0).rotateX(-90.0).translate((gx, t_brk + pos_d * 0.55 - 8.0, z_pos - 22.0))
        o_main.uniteWith(o_gd)
        o_gd.erase()

    # 3. 空气过滤减压阀 AFR（偏 -X 侧：调压旋钮 + 阀体 + 透明滤杯 + 压力表）
    x_afr = -W_PKG * 0.30
    r_afr = max(20.0, min(34.0, W_PKG * 0.095))
    h_bowl = H_PKG * 0.30
    h_bon = H_PKG * 0.18
    y_afr = t_brk + r_afr + 10.0
    z_afr_mid = z_pos + pos_h * 0.40

    # AFR 与支架连接块
    o_afr_m = CORNERBOX(s, L=r_afr * 1.6, W=y_afr, H=r_afr * 1.5).translate(
        (x_afr - r_afr * 0.8, t_brk - 2.0, z_afr_mid - r_afr * 0.75)
    )
    o_main.uniteWith(o_afr_m)
    o_afr_m.erase()
    # 滤杯与上部调压帽
    o_bowl = CYLINDER(s, R=r_afr * 0.82, H=h_bowl, O=0.0).translate((x_afr, y_afr, z_afr_mid - h_bowl))
    o_main.uniteWith(o_bowl)
    o_bowl.erase()
    o_bon = CYLINDER(s, R=r_afr * 0.68, H=h_bon, O=0.0).translate((x_afr, y_afr, z_afr_mid))
    o_main.uniteWith(o_bon)
    o_bon.erase()
    o_knob = CYLINDER(s, R=r_afr * 0.90, H=18.0, O=0.0).translate((x_afr, y_afr, z_afr_mid + h_bon - 4.0))
    o_main.uniteWith(o_knob)
    o_knob.erase()

    # 4. 电磁阀 SOV 模块（位于定位器右侧 +X 边缘）
    sov_w = W_PKG * 0.18
    sov_h = pos_h * 0.62
    sov_d = pos_d * 0.65
    x_sov = x_pos + pos_w * 0.5 + sov_w * 0.42
    o_sov = CORNERBOX(s, L=sov_w + 8.0, W=sov_d, H=sov_h).translate(
        (x_sov - sov_w * 0.5 - 6.0, t_brk - 2.0, z_pos + pos_h * 0.18)
    )
    o_main.uniteWith(o_sov)
    o_sov.erase()

    # 5. 顶部阀位限位开关盒（安装于支架顶臂 + 圆顶开度指示器）
    sw_w = W_PKG * 0.36
    sw_d = D_PKG * 0.58
    sw_h = H_PKG * 0.22
    z_sw = h_brk * 0.55 - 4.0
    o_arm = CORNERBOX(s, L=sw_w * 0.85, W=sw_d * 0.75, H=t_brk).translate((-sw_w * 0.425, t_brk - 2.0, z_sw))
    o_main.uniteWith(o_arm)
    o_arm.erase()
    o_sw = CORNERBOX(s, L=sw_w, W=sw_d, H=sw_h).translate((-sw_w * 0.5, t_brk - 2.0, z_sw + t_brk - 2.0))
    o_main.uniteWith(o_sw)
    o_sw.erase()
    o_ind = CYLINDER(s, R=min(sw_w, sw_d) * 0.30, H=max(22.0, sw_h * 0.45), O=0.0).translate(
        (0.0, t_brk + sw_d * 0.5 - 2.0, z_sw + t_brk + sw_h - 4.0)
    )
    o_main.uniteWith(o_ind)
    o_ind.erase()

    o_main.setColor(34)
    s.setPoint((0.0, 0.0, 0.0), (0.0, -1.0, 0.0))
    s.setLinearDimension('W_PKG', (-W_PKG * 0.5, 0.0, 0.0), (W_PKG * 0.5, 0.0, 0.0))
    s.setLinearDimension('H_PKG', (0.0, 0.0, -H_PKG * 0.5), (0.0, 0.0, H_PKG * 0.5))
