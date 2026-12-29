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
          TooltipShort=u"带集液包卧式三相分离器 (API 12J)",
          TooltipLong=u"API 12J / GB/T 150 油水气三相分离器，含卧式主体筒体、双 EHA 2:1 椭圆形封头、双鞍座、底部立式集液包(Boot)及进料/气相/轻液/重液/排污/人孔接管",
          LengthUnit="mm",
          Ports="6")
@group("MainDimensions", TooltipLong=u"三相分离器主体、集液包与支座参数")
@param(D=LENGTH, TooltipShort=u"主筒体直径", TooltipLong=u"卧式主筒体外径 D (mm)")
@param(L_SHELL=LENGTH, TooltipShort=u"筒体直段长", TooltipLong=u"两封头切线间主筒体直段长度 L_SHELL (mm)", Ask4Dist=True)
@param(H_SADDLE=LENGTH, TooltipShort=u"中心高", TooltipLong=u"鞍座底面至主筒体中心线高度 H_SADDLE (mm)", Ask4Dist=True)
@param(A_SADDLE=LENGTH, TooltipShort=u"鞍座中心距", TooltipLong=u"双鞍座中心距 A_SADDLE (mm)", Ask4Dist=True)
@param(D_BOOT=LENGTH, TooltipShort=u"集液包直径", TooltipLong=u"底部立式集液包(Boot)外径 D_BOOT (mm)")
@param(H_BOOT=LENGTH, TooltipShort=u"集液包下伸高", TooltipLong=u"主筒体底壁至集液包底封头总下伸高度 H_BOOT (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出高", TooltipLong=u"顶部/底部接管法兰伸出高度 NOZ_EXT (mm)")
def EQ_SEPARATOR_3PHASE_BOOT(
    s,
    D=1800.0,
    L_SHELL=5000.0,
    H_SADDLE=1600.0,
    A_SADDLE=3500.0,
    D_BOOT=700.0,
    H_BOOT=1100.0,
    NOZ_EXT=250.0,
    ID=u"EQ_SEPARATOR_3PHASE_BOOT",
    **kw
):
    u"""带集液包卧式三相分离器 (主筒体沿 X 轴对称, Z=0 为中心线, 鞍座底面 Z=-H_SADDLE)。"""
    D = max(800.0, float(D))
    R_V = D / 2.0
    L_SHELL = max(2000.0, float(L_SHELL))
    H_BOOT = max(450.0, float(H_BOOT))
    H_SADDLE = max(R_V + H_BOOT + 250.0, float(H_SADDLE))
    A_SADDLE = min(L_SHELL - 500.0, max(800.0, float(A_SADDLE)))
    D_BOOT = max(300.0, min(D * 0.55, float(D_BOOT)))
    NOZ_EXT = max(140.0, float(NOZ_EXT))

    half_l = L_SHELL / 2.0
    z_gnd = -H_SADDLE
    r_boot = D_BOOT / 2.0

    # 1. 主筒体 + 双椭圆封头
    o_main = CYLINDER(s, R=R_V, H=L_SHELL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_hl = ELLIPSOIDHEAD(s, R=R_V).rotateY(-90.0).translate((-half_l + 2.0, 0.0, 0.0))
    o_main.uniteWith(o_hl)
    o_hl.erase()
    o_hr = ELLIPSOIDHEAD(s, R=R_V).rotateY(90.0).translate((half_l - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_hr)
    o_hr.erase()

    # 2. 双鞍座
    sad_x = A_SADDLE / 2.0
    sad_w = max(220.0, D * 0.16)
    sad_y = D * 0.85
    for sx in (-sad_x, sad_x):
        o_web = CORNERBOX(s, L=sad_w, W=sad_y, H=H_SADDLE - R_V * 0.45).translate((sx - sad_w / 2.0, -sad_y / 2.0, z_gnd))
        o_main.uniteWith(o_web)
        o_web.erase()
        o_base = CORNERBOX(s, L=sad_w * 1.45, W=sad_y * 1.08, H=30.0).translate((sx - sad_w * 0.725, -sad_y * 0.54, z_gnd))
        o_main.uniteWith(o_base)
        o_base.erase()

    # 3. 底部立式集液包 Boot（位于偏出口端 x_boot）
    x_boot = L_SHELL * 0.20
    z_boot_bot = -R_V - H_BOOT + r_boot * 0.5
    o_boot = CYLINDER(s, R=r_boot, H=R_V + abs(z_boot_bot), O=0.0).translate((x_boot, 0.0, z_boot_bot))
    o_main.uniteWith(o_boot)
    o_boot.erase()
    o_bh = ELLIPSOIDHEAD(s, R=r_boot).rotateX(180.0).translate((x_boot, 0.0, z_boot_bot + 2.0))
    o_main.uniteWith(o_bh)
    o_bh.erase()

    # 4. 6 个主要接管（进料/气相/轻液油/重液水/人孔/排污）
    x_in = -L_SHELL * 0.34
    x_mh = -L_SHELL * 0.05
    x_gas = L_SHELL * 0.34
    x_oil = L_SHELL * 0.36
    z_top_noz = R_V + NOZ_EXT
    z_bot_noz = -R_V - NOZ_EXT
    z_boot_noz = -R_V - H_BOOT - NOZ_EXT * 0.7

    _add_noz_z(s, o_main, x_in, R_V * 0.7, z_top_noz, 84.15, 142.5, 22.0)     # 进料
    _add_noz_z(s, o_main, x_mh, R_V * 0.7, z_top_noz, 228.6, 300.0, 26.0)     # 人孔
    _add_noz_z(s, o_main, x_gas, R_V * 0.7, z_top_noz, 84.15, 142.5, 22.0)    # 气相
    _add_noz_z(s, o_main, x_oil, -R_V * 0.7, z_bot_noz, 57.15, 110.0, 20.0)   # 轻液出口
    _add_noz_z(s, o_main, x_boot, z_boot_bot, z_boot_noz, 57.15, 110.0, 20.0) # 重液/水出口
    _add_noz_z(s, o_main, x_in, -R_V * 0.7, z_bot_noz, 30.15, 82.5, 18.0)     # 排污

    o_main.setColor(155)
    s.setPoint((x_in, 0.0, z_top_noz), (0.0, 0.0, 1.0))
    s.setPoint((x_mh, 0.0, z_top_noz), (0.0, 0.0, 1.0))
    s.setPoint((x_gas, 0.0, z_top_noz), (0.0, 0.0, 1.0))
    s.setPoint((x_oil, 0.0, z_bot_noz), (0.0, 0.0, -1.0))
    s.setPoint((x_boot, 0.0, z_boot_noz), (0.0, 0.0, -1.0))
    s.setPoint((x_in, 0.0, z_bot_noz), (0.0, 0.0, -1.0))

    s.setLinearDimension('L_SHELL', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_SADDLE', (0.0, 0.0, 0.0), (0.0, 0.0, -H_SADDLE))
    s.setLinearDimension('A_SADDLE', (-sad_x, 0.0, z_gnd), (sad_x, 0.0, z_gnd))

# 辅助函数：生成竖向接管与端法兰
def _add_noz_z(s, o_main, x_pos, z_start, z_end, r_pipe, r_fl, t_fl):
    h_n = abs(z_end - z_start)
    z0 = min(z_start, z_end)
    o_n = CYLINDER(s, R=r_pipe, H=h_n, O=0.0).translate((x_pos, 0.0, z0))
    o_main.uniteWith(o_n)
    o_n.erase()
    z_fl = (z_end - t_fl) if z_end > z_start else z_end
    o_fl = CYLINDER(s, R=r_fl, H=t_fl, O=0.0).translate((x_pos, 0.0, z_fl))
    o_main.uniteWith(o_fl)
    o_fl.erase()
