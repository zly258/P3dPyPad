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
          TooltipShort=u"塔内件填料层总成 (HG/T 21518)",
          TooltipLong=u"填料塔规整/散堆填料床层内件总成，含底部托圈与格栅支承梁、分段填料床层及防壁流环、顶部压圈与限位栅条（中心基准 0 端口）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"填料塔内件床层直径、填料层高与支承压圈高度")
@param(D_TOWER=LENGTH, TooltipShort=u"塔内径", TooltipLong=u"填料塔筒体内径 Di (mm)")
@param(H_BED=LENGTH, TooltipShort=u"填料层高", TooltipLong=u"单段填料床层总高度 H (mm)", Ask4Dist=True)
@param(H_SUPP=LENGTH, TooltipShort=u"支承栅板高", TooltipLong=u"底部填料支承圈及格栅梁高度 (mm)")
@param(H_HOLD=LENGTH, TooltipShort=u"压圈限位高", TooltipLong=u"顶部填料压圈及限位栅条高度 (mm)")
def EQ_TOWER_PACKING_BED(
    s,
    D_TOWER=400.0,
    H_BED=1200.0,
    H_SUPP=80.0,
    H_HOLD=45.0,
    ID=u"EQ_TOWER_PACKING_BED",
    **kw
):
    u"""填料塔填料层总成 (0 端口中心基准构件，填料床层底面在 Z=0、顶面在 Z=H_BED，底部支承向 -Z 伸出 H_SUPP)。"""
    D_TOWER = max(300.0, float(D_TOWER))
    R = D_TOWER / 2.0
    H_BED = max(300.0, float(H_BED))
    H_SUPP = max(40.0, float(H_SUPP))
    H_HOLD = max(25.0, float(H_HOLD))

    r_bed = R - 8.0
    ring_w = max(24.0, min(85.0, R * 0.14))

    # 1. 填料床层主体圆柱 (Z: 0 -> H_BED) + 分层防壁流加强环
    o_main = CYLINDER(s, R=r_bed, H=H_BED, O=0.0)

    n_layers = max(2, min(6, int(round(H_BED / 500.0))))
    for i in range(1, n_layers):
        z_l = H_BED * float(i) / float(n_layers)
        o_wiper = CYLINDER(s, R=R - 2.0, H=16.0, O=0.0).translate((0.0, 0.0, z_l - 8.0))
        o_main.uniteWith(o_wiper)
        o_wiper.erase()

    # 2. 底部支承托圈 + 十字/井字格栅支承梁 (Z: -H_SUPP -> 0)
    o_sring = CYLINDER(s, R=R - 1.0, H=H_SUPP + 6.0, O=max(20.0, R - ring_w)).translate((0.0, 0.0, -H_SUPP))
    o_main.uniteWith(o_sring)
    o_sring.erase()

    beam_t = max(14.0, min(40.0, D_TOWER * 0.02))
    beam_len = max(100.0, (R - 6.0) * 2.0)
    o_b1 = CORNERBOX(s, L=beam_len, W=beam_t, H=H_SUPP + 6.0).translate((-beam_len / 2.0, -beam_t / 2.0, -H_SUPP))
    o_main.uniteWith(o_b1)
    o_b1.erase()

    o_b2 = CORNERBOX(s, L=beam_t, W=beam_len, H=H_SUPP + 6.0).translate((-beam_t / 2.0, -beam_len / 2.0, -H_SUPP))
    o_main.uniteWith(o_b2)
    o_b2.erase()

    # 3. 顶部填料压圈 + 限位栅条 (Z: H_BED -> H_BED + H_HOLD)
    o_hring = CYLINDER(s, R=R - 2.0, H=H_HOLD + 6.0, O=max(20.0, R - ring_w)).translate((0.0, 0.0, H_BED - 6.0))
    o_main.uniteWith(o_hring)
    o_hring.erase()

    hbar_t = max(10.0, min(28.0, D_TOWER * 0.014))
    o_h1 = CORNERBOX(s, L=beam_len, W=hbar_t, H=H_HOLD + 6.0).translate((-beam_len / 2.0, -hbar_t / 2.0, H_BED - 6.0))
    o_main.uniteWith(o_h1)
    o_h1.erase()

    o_h2 = CORNERBOX(s, L=hbar_t, W=beam_len, H=H_HOLD + 6.0).translate((-hbar_t / 2.0, -beam_len / 2.0, H_BED - 6.0))
    o_main.uniteWith(o_h2)
    o_h2.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_BED', (0.0, 0.0, 0.0), (0.0, 0.0, H_BED))
