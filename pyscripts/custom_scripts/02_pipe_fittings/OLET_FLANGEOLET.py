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
          TooltipShort=u"带法兰支管座 Flangeolet (MSS SP-97)",
          TooltipLong=u"MSS SP-97 / ASME B16.5 一体式带法兰支管座 Flangeolet，包含马鞍补强底座、长颈过渡段与顶部突面法兰",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Universal_ET")
@group("MainDimensions", TooltipLong=u"带法兰支管座主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"主管公称外径 D_RUN (mm)")
@param(D_BR=LENGTH, TooltipShort=u"支管外径", TooltipLong=u"支管接管颈外径 D_BR (mm)")
@param(D_BASE=LENGTH, TooltipShort=u"底座外径", TooltipLong=u"底部锥形补强肩外径 D_BASE (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"顶部连接法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"顶部法兰总厚度（含突面）C_FL (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"总高度", TooltipLong=u"主管外壁至法兰密封面总高度 H_LEN (mm)", Ask4Dist=True)
@param(WT_BR=LENGTH, TooltipShort=u"接管壁厚", TooltipLong=u"接管颈壁厚 WT_BR (mm)")
def OLET_FLANGEOLET(
    s,
    D_RUN=219.1,
    D_BR=60.3,
    D_BASE=92.0,
    D_FL=150.0,
    C_FL=19.5,
    H_LEN=140.0,
    WT_BR=3.91,
    ID=u"OLET_FLANGEOLET",
    **kw
):
    u"""带法兰支管座 Flangeolet (主管沿 X 轴, 法兰端朝 +Z 轴)。"""
    D_RUN = max(60.0, float(D_RUN))
    r_run = D_RUN / 2.0
    D_BR = max(20.0, min(D_RUN * 0.70, float(D_BR)))
    r_br = D_BR / 2.0
    r_base = max(r_br + 5.0, min(r_run * 0.90, float(D_BASE) / 2.0))
    D_FL = max(D_BR + 36.0, float(D_FL))
    r_fl = D_FL / 2.0
    C_FL = max(12.0, float(C_FL))
    H_LEN = max(C_FL + 40.0, float(H_LEN))
    WT_BR = max(2.0, min(r_br - 3.0, float(WT_BR)))
    r_br_in = r_br - WT_BR

    z_saddle = (max(0.0, r_run * r_run - r_base * r_base)) ** 0.5
    z_bot = max(0.0, z_saddle - 8.0)
    z_top = r_run + H_LEN
    rf_t = 2.0
    r_rf = max(r_br + 6.0, r_fl * 0.72)
    z_fl_bot = z_top - C_FL
    z_cone_top = min(z_fl_bot - 12.0, r_run + H_LEN * 0.35)

    # 补强座 + 直颈 + 法兰盘 + 突面
    o_body = CONE(s, R1=r_base, R2=r_br * 1.15, H=z_cone_top - z_bot, E=0.0).translate((0.0, 0.0, z_bot))
    o_neck = CYLINDER(s, R=r_br, H=z_fl_bot - z_cone_top + 4.0, O=0.0).translate((0.0, 0.0, z_cone_top - 2.0))
    o_body.uniteWith(o_neck)
    o_neck.erase()

    o_hub = CONE(s, R1=r_br, R2=min(r_fl * 0.85, r_br * 1.38), H=16.0, E=0.0).translate((0.0, 0.0, z_fl_bot - 14.0))
    o_body.uniteWith(o_hub)
    o_hub.erase()

    o_fl = CYLINDER(s, R=r_fl, H=C_FL - rf_t, O=0.0).translate((0.0, 0.0, z_fl_bot))
    o_body.uniteWith(o_fl)
    o_fl.erase()

    o_rf = CYLINDER(s, R=r_rf, H=rf_t, O=0.0).translate((0.0, 0.0, z_top - rf_t))
    o_body.uniteWith(o_rf)
    o_rf.erase()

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
