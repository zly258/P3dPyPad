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

@activate(Group="Olet",
          TooltipShort=u"长颈支管座 Nipolet (MSS SP-97)",
          TooltipLong=u"MSS SP-97 / SH/T 3410 锻制一体式长颈支管座 Nipolet，用于仪表引压、排气排液小口径分支，含马鞍座、锥形肩与加长直管颈",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Universal_ET")
@group("MainDimensions", TooltipLong=u"长颈支管座主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"主管公称外径 D_RUN (mm)")
@param(D_BR=LENGTH, TooltipShort=u"支管外径", TooltipLong=u"长颈支管外径 D_BR (mm)")
@param(D_BASE=LENGTH, TooltipShort=u"底座外径", TooltipLong=u"底部补强肩外径 D_BASE (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"总伸出高", TooltipLong=u"主管外壁至长颈顶端总高度 H_LEN (mm)", Ask4Dist=True)
@param(WT_BR=LENGTH, TooltipShort=u"支管壁厚", TooltipLong=u"支管壁厚 WT_BR (mm)")
def OLET_NIPOLET(
    s,
    D_RUN=219.1,
    D_BR=26.7,
    D_BASE=44.5,
    H_LEN=89.0,
    WT_BR=3.91,
    ID=u"OLET_NIPOLET",
    **kw
):
    u"""长颈支管座 Nipolet (主管沿 X 轴, 支管沿 +Z 轴)。"""
    D_RUN = max(50.0, float(D_RUN))
    D_BR = max(14.0, min(D_RUN * 0.55, float(D_BR)))
    r_run = D_RUN / 2.0
    r_br = D_BR / 2.0
    r_base = max(r_br + 4.0, min(r_run * 0.85, float(D_BASE) / 2.0))
    H_LEN = max(40.0, float(H_LEN))
    WT_BR = max(2.0, min(r_br - 2.5, float(WT_BR)))
    r_br_in = r_br - WT_BR

    z_saddle = (max(0.0, r_run * r_run - r_base * r_base)) ** 0.5
    z_bot = max(0.0, z_saddle - 8.0)
    z_top = r_run + H_LEN
    z_cone_top = r_run + min(24.0, H_LEN * 0.28)

    o_body = CONE(s, R1=r_base, R2=r_br * 1.12, H=z_cone_top - z_bot, E=0.0).translate((0.0, 0.0, z_bot))
    o_neck = CYLINDER(s, R=r_br, H=z_top - z_cone_top + 2.0, O=0.0).translate((0.0, 0.0, z_cone_top - 2.0))
    o_body.uniteWith(o_neck)
    o_neck.erase()

    run_cut_len = r_base * 2.0 + 24.0
    o_cut = CYLINDER(s, R=r_run, H=run_cut_len, O=0.0).rotateY(90.0).translate((-run_cut_len / 2.0, 0.0, 0.0))
    o_bore = CYLINDER(s, R=r_br_in, H=(z_top - z_bot) + 8.0, O=0.0).translate((0.0, 0.0, z_bot - 4.0))
    o_cut.uniteWith(o_bore)
    o_bore.erase()

    o_body.subtractFrom(o_cut)
    o_cut.erase()

    s.setPoint((0.0, 0.0, r_run), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_LEN', (0.0, 0.0, r_run), (0.0, 0.0, z_top))
