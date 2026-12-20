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
          TooltipShort=u"清管防卡球栅条三通 Barred Tee (SY/T 0510 / ASME B16.9)",
          TooltipLong=u"SY/T 0510 / ASME B16.9 清管管线专用栅条三通 (Barred Tee)，支管开孔处焊有防清管球掉入支管的导流栅条，保证清管器顺畅通过",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"栅条三通主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"主管公称外径 D_RUN (mm)")
@param(D_BR=LENGTH, TooltipShort=u"支管外径", TooltipLong=u"支管公称外径 D_BR (mm)")
@param(C_LEN=LENGTH, TooltipShort=u"主管半长", TooltipLong=u"三通中心至主管端面距离 C_LEN (mm)", Ask4Dist=True)
@param(M_LEN=LENGTH, TooltipShort=u"支管长度", TooltipLong=u"三通中心至支管端面距离 M_LEN (mm)", Ask4Dist=True)
@param(WT=LENGTH, TooltipShort=u"壁厚", TooltipLong=u"三通公称壁厚 WT (mm)")
def TEE_BARRED_PIGGING(
    s,
    D_RUN=323.9,
    D_BR=219.1,
    C_LEN=254.0,
    M_LEN=241.0,
    WT=9.53,
    ID=u"TEE_BARRED_PIGGING",
    **kw
):
    u"""清管防卡球栅条三通 (中心在原点, 主管沿 X 轴 [-C_LEN, +C_LEN], 支管沿 +Z 轴 [0, +M_LEN])。"""
    D_RUN = max(80.0, float(D_RUN))
    D_BR = max(50.0, min(D_RUN, float(D_BR)))
    C_LEN = max(D_RUN * 0.65, float(C_LEN))
    M_LEN = max(D_RUN * 0.65, float(M_LEN))
    WT = max(3.0, min(D_BR * 0.25, float(WT)))

    r_run = D_RUN / 2.0
    r_br = D_BR / 2.0
    r_run_in = r_run - WT
    r_br_in = r_br - WT

    # 1. 先并外壳、再并内芯、最后一次差集
    o_body = CYLINDER(s, R=r_run, H=2.0 * C_LEN, O=0.0).rotateY(90.0).translate((-C_LEN, 0.0, 0.0))
    o_br = CYLINDER(s, R=r_br, H=M_LEN, O=0.0)
    o_body.uniteWith(o_br)
    o_br.erase()

    o_core = CYLINDER(s, R=r_run_in, H=2.0 * C_LEN + 4.0, O=0.0).rotateY(90.0).translate((-C_LEN - 2.0, 0.0, 0.0))
    o_c_br = CYLINDER(s, R=r_br_in, H=M_LEN + 2.0, O=0.0)
    o_core.uniteWith(o_c_br)
    o_c_br.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    # 2. 在支管与主管交界内壁处焊入 3 根轴向防卡球导流栅条
    bar_len = D_BR * 0.92
    for sy in (-1.0, 0.0, 1.0):
        py = sy * (r_br_in * 0.45)
        pz = (max(10.0, r_run_in * r_run_in - py * py)) ** 0.5
        o_bar = CORNERBOX(s, L=bar_len, W=8.0, H=12.0).translate((-bar_len / 2.0, py - 4.0, pz - 6.0))
        o_body.uniteWith(o_bar)
        o_bar.erase()

    s.setPoint((-C_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((C_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, M_LEN), (0.0, 0.0, 1.0))
    s.setLinearDimension('C_LEN', (0.0, 0.0, 0.0), (C_LEN, 0.0, 0.0))
    s.setLinearDimension('M_LEN', (0.0, 0.0, 0.0), (0.0, 0.0, M_LEN))
