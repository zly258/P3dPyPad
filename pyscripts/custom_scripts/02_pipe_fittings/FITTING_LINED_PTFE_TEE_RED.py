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
          TooltipShort=u"衬氟(PTFE)法兰三通 (HG/T 21562)",
          TooltipLong=u"HG/T 21562 钢衬聚四氟乙烯(PTFE)法兰三通，含三端钢制法兰、翻边 PTFE 密封面、耐腐蚀加厚内衬与贯通流道",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"衬氟法兰三通主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"钢壳公称外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"三端连接法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"法兰厚度（含 PTFE 翻边）C_FL (mm)")
@param(C_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"三通中心至各法兰端面距离 C_LEN (mm)", Ask4Dist=True)
@param(WT_LINER=LENGTH, TooltipShort=u"衬氟与管壁总厚", TooltipLong=u"钢壁加 PTFE 衬里总壁厚 WT_LINER (mm)")
def FITTING_LINED_PTFE_TEE_RED(
    s,
    D=114.3,
    D_FL=220.0,
    C_FL=24.0,
    C_LEN=165.0,
    WT_LINER=9.0,
    ID=u"FITTING_LINED_PTFE_TEE_RED",
    **kw
):
    u"""HG/T 21562 衬氟法兰三通 (中心在原点, 主管沿 X 轴, 支管沿 +Z 轴)。"""
    D = max(25.0, float(D))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(14.0, float(C_FL))
    C_LEN = max(D_FL * 0.55, float(C_LEN))
    WT_LINER = max(4.0, min(D * 0.30, float(WT_LINER)))

    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_in = r_p - WT_LINER

    # 1. 先并外壳
    o_body = CYLINDER(s, R=r_p, H=2.0 * C_LEN, O=0.0).rotateY(90.0).translate((-C_LEN, 0.0, 0.0))
    o_br = CYLINDER(s, R=r_p, H=C_LEN, O=0.0)
    o_body.uniteWith(o_br)
    o_br.erase()

    for dx in (-C_LEN, C_LEN - C_FL):
        o_fl = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((dx, 0.0, 0.0))
        o_body.uniteWith(o_fl)
        o_fl.erase()
    o_fl3 = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).translate((0.0, 0.0, C_LEN - C_FL))
    o_body.uniteWith(o_fl3)
    o_fl3.erase()

    # 2. 再并内芯
    o_core = CYLINDER(s, R=r_in, H=2.0 * C_LEN + 4.0, O=0.0).rotateY(90.0).translate((-C_LEN - 2.0, 0.0, 0.0))
    o_cb = CYLINDER(s, R=r_in, H=C_LEN + 2.0, O=0.0)
    o_core.uniteWith(o_cb)
    o_cb.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-C_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((C_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, C_LEN), (0.0, 0.0, 1.0))
    s.setLinearDimension('C_LEN', (0.0, 0.0, 0.0), (C_LEN, 0.0, 0.0))
