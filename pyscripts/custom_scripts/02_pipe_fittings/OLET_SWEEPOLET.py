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
          TooltipShort=u"加强大口径支管座 Sweepolet (MSS SP-97)",
          TooltipLong=u"MSS SP-97 / GB/T 19326 加强大口径对焊支管座 Sweepolet，采用多段平滑圆弧过渡大补强裙肩降低应力集中，适用于高压大口径支管",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Universal_ET")
@group("MainDimensions", TooltipLong=u"加强大口径支管座主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"主管公称外径 D_RUN (mm)")
@param(D_BR=LENGTH, TooltipShort=u"支管外径", TooltipLong=u"支管对焊端外径 D_BR (mm)")
@param(D_BASE=LENGTH, TooltipShort=u"补强裙外径", TooltipLong=u"底部大圆弧补强裙外径 D_BASE (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"支管座高度", TooltipLong=u"主管外壁至支管端面高度 H_LEN (mm)", Ask4Dist=True)
@param(WT_BR=LENGTH, TooltipShort=u"支管壁厚", TooltipLong=u"支管公称壁厚 WT_BR (mm)")
def OLET_SWEEPOLET(
    s,
    D_RUN=406.4,
    D_BR=168.3,
    D_BASE=270.0,
    H_LEN=105.0,
    WT_BR=7.11,
    ID=u"OLET_SWEEPOLET",
    **kw
):
    u"""加强大口径支管座 Sweepolet (主管沿 X 轴, 支管沿 +Z 轴)。"""
    D_RUN = max(100.0, float(D_RUN))
    r_run = D_RUN / 2.0
    D_BR = max(40.0, min(D_RUN * 0.85, float(D_BR)))
    r_br = D_BR / 2.0
    r_base = max(r_br + 18.0, min(r_run * 0.94, float(D_BASE) / 2.0))
    H_LEN = max(45.0, float(H_LEN))
    WT_BR = max(3.0, min(r_br - 4.0, float(WT_BR)))
    r_br_in = r_br - WT_BR

    z_saddle = (max(0.0, r_run * r_run - r_base * r_base)) ** 0.5
    z_bot = max(0.0, z_saddle - 10.0)
    z_top = r_run + H_LEN
    z1 = r_run + H_LEN * 0.25
    z2 = r_run + H_LEN * 0.60
    r_mid = r_br + (r_base - r_br) * 0.38

    # 两级圆滑过渡锥台 + 顶部对焊直段
    o_body = CONE(s, R1=r_base, R2=r_mid, H=z1 - z_bot, E=0.0).translate((0.0, 0.0, z_bot))
    o_c2 = CONE(s, R1=r_mid, R2=r_br, H=z2 - z1 + 2.0, E=0.0).translate((0.0, 0.0, z1 - 2.0))
    o_body.uniteWith(o_c2)
    o_c2.erase()
    o_neck = CYLINDER(s, R=r_br, H=z_top - z2 + 2.0, O=0.0).translate((0.0, 0.0, z2 - 2.0))
    o_body.uniteWith(o_neck)
    o_neck.erase()

    run_cut_len = r_base * 2.0 + 30.0
    o_cut = CYLINDER(s, R=r_run, H=run_cut_len, O=0.0).rotateY(90.0).translate((-run_cut_len / 2.0, 0.0, 0.0))
    o_bore = CYLINDER(s, R=r_br_in, H=(z_top - z_bot) + 10.0, O=0.0).translate((0.0, 0.0, z_bot - 5.0))
    o_cut.uniteWith(o_bore)
    o_bore.erase()

    o_body.subtractFrom(o_cut)
    o_cut.erase()

    s.setPoint((0.0, 0.0, r_run), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_LEN', (0.0, 0.0, r_run), (0.0, 0.0, z_top))
