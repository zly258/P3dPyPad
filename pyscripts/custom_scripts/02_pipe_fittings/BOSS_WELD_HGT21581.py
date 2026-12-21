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

@activate(Group="Tee",
          TooltipShort=u"焊接凸台/仪表取源管嘴 (HG/T 21581)",
          TooltipLong=u"HG/T 21581 /《化工工艺设计手册》管道测温/测压/排气排液直焊凸台(Boss)与带加强筋取源管嘴，含主管马鞍面、外柱体与内螺纹/承插孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"焊接凸台/仪表取源管嘴主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"母管公称外径 D_RUN (mm)")
@param(D_BOSS=LENGTH, TooltipShort=u"凸台外径", TooltipLong=u"焊接凸台外径 D_BOSS (mm)")
@param(D_BORE=LENGTH, TooltipShort=u"内孔直径", TooltipLong=u"取源内螺纹或承插孔径 D_BORE (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"凸台高度", TooltipLong=u"主管外壁至凸台端面高度 H_LEN (mm)", Ask4Dist=True)
@param(W_RIB=LENGTH, TooltipShort=u"加强筋宽度", TooltipLong=u"轴向加强筋厚度（小于等于0 表示无筋直凸台）W_RIB (mm)")
def BOSS_WELD_HGT21581(
    s,
    D_RUN=219.1,
    D_BOSS=42.0,
    D_BORE=21.3,
    H_LEN=40.0,
    W_RIB=0.0,
    ID=u"BOSS_WELD_HGT21581",
    **kw
):
    u"""焊接凸台/仪表取源管嘴 (主管沿 X 轴, 取源口沿 +Z 轴)。"""
    D_RUN = max(50.0, float(D_RUN))
    r_run = D_RUN / 2.0
    D_BOSS = max(24.0, min(D_RUN * 0.65, float(D_BOSS)))
    r_boss = D_BOSS / 2.0
    D_BORE = max(10.0, min(D_BOSS - 6.0, float(D_BORE)))
    r_bore = D_BORE / 2.0
    H_LEN = max(20.0, float(H_LEN))
    W_RIB = float(W_RIB)

    z_saddle = (max(0.0, r_run * r_run - r_boss * r_boss)) ** 0.5
    z_bot = max(0.0, z_saddle - 8.0)
    z_top = r_run + H_LEN

    o_body = CYLINDER(s, R=r_boss, H=z_top - z_bot, O=0.0).translate((0.0, 0.0, z_bot))
    if W_RIB > 1.0:
        rib_l = D_BOSS * 1.45
        rib_h = max(10.0, H_LEN * 0.65)
        o_rib = CORNERBOX(s, L=rib_l, W=W_RIB, H=rib_h + (r_run - z_bot)).translate((-rib_l / 2.0, -W_RIB / 2.0, z_bot))
        o_body.uniteWith(o_rib)
        o_rib.erase()

    run_cut_len = D_BOSS * 2.0 + 24.0
    o_cut = CYLINDER(s, R=r_run, H=run_cut_len, O=0.0).rotateY(90.0).translate((-run_cut_len / 2.0, 0.0, 0.0))
    o_hole = CYLINDER(s, R=r_bore, H=(z_top - z_bot) + 10.0, O=0.0).translate((0.0, 0.0, z_bot - 5.0))
    o_cut.uniteWith(o_hole)
    o_hole.erase()

    o_body.subtractFrom(o_cut)
    o_cut.erase()

    s.setPoint((0.0, 0.0, r_run), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_LEN', (0.0, 0.0, r_run), (0.0, 0.0, z_top))
