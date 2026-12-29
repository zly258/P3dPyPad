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
          TooltipShort=u"TEMA AKT / CEU / CFU 特种管壳式换热器",
          TooltipLong=u"TEMA 标准 AKT 釜式再沸器、CEU / CFU 整体管板U形管式特种管壳换热器，含壳体、管箱封头、双鞍座及 4 个管程/壳程法兰接管",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"TEMA 特种管壳换热器主要几何参数")
@param(D_SHELL=LENGTH, TooltipShort=u"主壳体直径", TooltipLong=u"换热器主壳体外径 D_SHELL (mm)")
@param(D_HEAD=LENGTH, TooltipShort=u"管箱直径", TooltipLong=u"前端管箱外径（AKT 釜式时小于 D_SHELL）D_HEAD (mm)")
@param(L_SHELL=LENGTH, TooltipShort=u"壳体总长", TooltipLong=u"两管板间总长度 L_SHELL (mm)", Ask4Dist=True)
@param(H_SADDLE=LENGTH, TooltipShort=u"中心高", TooltipLong=u"鞍座底面至中心线高度 H_SADDLE (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"接管外径", TooltipLong=u"管程/壳程接管外径 D_NOZ (mm)")
def EQ_HX_TEMA_AKT_CEU(
    s,
    D_SHELL=1400.0,
    D_HEAD=900.0,
    L_SHELL=4800.0,
    H_SADDLE=1150.0,
    D_NOZ=219.1,
    ID=u"EQ_HX_TEMA_AKT_CEU",
    **kw
):
    u"""TEMA AKT / CEU / CFU 特种管壳式换热器 (主轴沿 X 轴, 鞍座底面 Z=-H_SADDLE)。"""
    D_SHELL = max(450.0, float(D_SHELL))
    D_HEAD = max(350.0, min(D_SHELL, float(D_HEAD)))
    L_SHELL = max(1800.0, float(L_SHELL))
    H_SADDLE = max(D_SHELL * 0.5 + 250.0, float(H_SADDLE))
    D_NOZ = max(50.0, float(D_NOZ))

    r_sh = D_SHELL / 2.0
    r_hd = D_HEAD / 2.0
    half_l = L_SHELL / 2.0
    z_gnd = -H_SADDLE

    # 1. 壳体 + 偏心过渡段 + 管箱 + 封头
    o_main = CYLINDER(s, R=r_sh, H=L_SHELL * 0.72, O=0.0).rotateY(90.0).translate((-half_l + L_SHELL * 0.28, 0.0, 0.0))
    o_hd = CYLINDER(s, R=r_hd, H=L_SHELL * 0.34, O=0.0).rotateY(90.0).translate((-half_l, 0.0, -(r_sh - r_hd) * 0.5))
    o_main.uniteWith(o_hd)
    o_hd.erase()
    o_hl = ELLIPSOIDHEAD(s, R=r_hd).rotateY(-90.0).translate((-half_l + 2.0, 0.0, -(r_sh - r_hd) * 0.5))
    o_main.uniteWith(o_hl)
    o_hl.erase()
    o_hr = ELLIPSOIDHEAD(s, R=r_sh).rotateY(90.0).translate((half_l - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_hr)
    o_hr.erase()

    # 2. 双鞍座
    for sx in (-L_SHELL * 0.26, L_SHELL * 0.28):
        o_sad = CORNERBOX(s, L=220.0, W=D_SHELL * 0.75, H=H_SADDLE - r_sh * 0.4).translate((sx - 110.0, -D_SHELL * 0.375, z_gnd))
        o_main.uniteWith(o_sad)
        o_sad.erase()

    # 3. 4 个管程/壳程接管
    z_top = r_sh + 220.0
    z_bot = -r_sh - 220.0
    pts = [
        (-half_l + 240.0, r_hd + 220.0 - (r_sh - r_hd) * 0.5, True),
        (-half_l + 240.0, -r_hd - 220.0 - (r_sh - r_hd) * 0.5, False),
        (0.0, z_top, True),
        # 底部接管原来放在 L_SHELL*0.28，与同 x 处的第二道鞍座（x 1 344、宽 220）重叠，
        # 整个接管被鞍座方块吞掉、端口埋在实体里。改到两鞍座之间的空档。
        (L_SHELL * 0.10, z_bot, False),
    ]
    for px, pz, is_top in pts:
        z0 = 0.0 if is_top else pz
        h = abs(pz)
        o_n = CYLINDER(s, R=D_NOZ / 2.0, H=h, O=0.0).translate((px, 0.0, z0))
        o_main.uniteWith(o_n)
        o_n.erase()

    for px, pz, is_top in pts:
        o_main.setColor(155)
        s.setPoint((px, 0.0, pz), (0.0, 0.0, 1.0 if is_top else -1.0))

    s.setLinearDimension('L_SHELL', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_SADDLE', (0.0, 0.0, 0.0), (0.0, 0.0, -H_SADDLE))
