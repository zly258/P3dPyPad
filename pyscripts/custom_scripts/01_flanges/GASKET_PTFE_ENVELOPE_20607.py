# -*- coding: utf-8 -*-
import math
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

@activate(Group="Gasket",
          TooltipShort=u"PTFE 包覆垫片 (HG/T 20607 PN16)",
          TooltipLong=u"HG/T 20607-2009 聚四氟乙烯包覆垫片，金属或石棉芯外包 PTFE 薄层，适用于强腐蚀介质密封",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Undefined_ET")
@group("MainDimensions", TooltipLong=u"PTFE 包覆垫片主要几何尺寸参数")
@param(D_IN=LENGTH, TooltipShort=u"垫片内径", TooltipLong=u"垫片内径 Di (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"垫片外径", TooltipLong=u"垫片外径 Do (mm)")
@param(T_G=LENGTH, TooltipShort=u"垫片厚度", TooltipLong=u"包覆垫总厚度 T (mm)，常用 3.0 mm", Ask4Dist=True)
@param(T_PTFE=LENGTH, TooltipShort=u"包覆层厚", TooltipLong=u"单面包覆 PTFE 层厚度 Tp (mm)，常用 0.5 mm")
def GASKET_PTFE_ENVELOPE_20607(
    s,
    D_IN=61.0,
    D_OUT=107.0,
    T_G=3.0,
    T_PTFE=0.5,
    ID=u"GASKET_PTFE_ENVELOPE_20607",
    **kw
):
    u"""HG/T 20607 PTFE 包覆垫片 (内芯 + 上下包覆层，Port 1 在 X=0，Port 2 在 X=T_G)。"""
    D_IN = max(10.0, float(D_IN))
    D_OUT = max(D_IN + 6.0, float(D_OUT))
    T_G = float(T_G)
    if T_G < 1.0:
        T_G = 1.0
    T_PTFE = float(T_PTFE)
    if T_PTFE < 0.1:
        T_PTFE = 0.1
    # 芯层厚度不得小于总厚的一半，防止退化为负值
    if T_PTFE * 2.0 > T_G - 0.2:
        T_PTFE = max(0.1, (T_G - 0.2) / 2.0)

    r_in = D_IN / 2.0
    r_out = D_OUT / 2.0

    # 1. 芯层（略内缩，使包覆层在外缘形成台阶）
    o_core = CYLINDER(s, R=r_out - T_PTFE, H=T_G - 2.0 * T_PTFE, O=r_in).rotateY(90.0).translate((T_PTFE, 0.0, 0.0))

    # 2. 下包覆层
    o_low = CYLINDER(s, R=r_out, H=T_PTFE, O=r_in).rotateY(90.0)
    o_core.uniteWith(o_low)
    o_low.erase()

    # 3. 上包覆层
    o_up = CYLINDER(s, R=r_out, H=T_PTFE, O=r_in).rotateY(90.0).translate((T_G - T_PTFE, 0.0, 0.0))
    o_core.uniteWith(o_up)
    o_up.erase()

    o_core.setColor(135)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((T_G, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('T_G', (0.0, 0.0, 0.0), (T_G, 0.0, 0.0))
