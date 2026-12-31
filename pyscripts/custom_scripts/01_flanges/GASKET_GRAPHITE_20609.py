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
          TooltipShort=u"金属包覆垫片 (HG/T 20609 PN40)",
          TooltipLong=u"HG/T 20609-2009 金属包覆垫片，石棉/石墨/PTFE 非金属芯外全包金属薄板，适用于中高压及高温法兰密封",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Undefined_ET")
@group("MainDimensions", TooltipLong=u"金属包覆垫片主要几何尺寸参数")
@param(D_IN=LENGTH, TooltipShort=u"垫片内径", TooltipLong=u"垫片内径 Di (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"垫片外径", TooltipLong=u"垫片外径 Do (mm)")
@param(T_G=LENGTH, TooltipShort=u"垫片厚度", TooltipLong=u"包覆垫总厚度 T (mm)，常用 2.0~3.0 mm", Ask4Dist=True)
@param(T_CLAD=LENGTH, TooltipShort=u"金属包覆层厚", TooltipLong=u"上下金属包覆薄板厚度 Tc (mm)，常用 0.4~0.5 mm")
def GASKET_GRAPHITE_20609(
    s,
    D_IN=61.0,
    D_OUT=107.0,
    T_G=3.0,
    T_CLAD=0.5,
    ID=u"GASKET_GRAPHITE_20609",
    **kw
):
    u"""HG/T 20609 金属包覆垫片 (非金属芯 + 上下金属包覆板，Port 1 在 X=0，Port 2 在 X=T_G)。"""
    D_IN = max(10.0, float(D_IN))
    D_OUT = max(D_IN + 6.0, float(D_OUT))
    T_G = float(T_G)
    if T_G < 1.0:
        T_G = 1.0
    T_CLAD = float(T_CLAD)
    if T_CLAD < 0.1:
        T_CLAD = 0.1
    # 包覆层总厚不得超过垫片厚度的一半
    if T_CLAD * 2.0 > T_G - 0.2:
        T_CLAD = max(0.1, (T_G - 0.2) / 2.0)

    r_in = D_IN / 2.0
    r_out = D_OUT / 2.0

    # 1. 非金属芯层（内外径略内缩，让金属包覆层在外缘与内缘形成折边）
    inset = 0.2
    o_core = CYLINDER(s, R=r_out - inset, H=T_G - 2.0 * T_CLAD,
                      O=r_in + inset).rotateY(90.0).translate((T_CLAD, 0.0, 0.0))

    # 2. 下金属包覆板
    o_low = CYLINDER(s, R=r_out, H=T_CLAD, O=r_in).rotateY(90.0)
    o_core.uniteWith(o_low)
    o_low.erase()

    # 3. 上金属包覆板
    o_up = CYLINDER(s, R=r_out, H=T_CLAD, O=r_in).rotateY(90.0).translate((T_G - T_CLAD, 0.0, 0.0))
    o_core.uniteWith(o_up)
    o_up.erase()

    o_core.setColor(250)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((T_G, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('T_G', (0.0, 0.0, 0.0), (T_G, 0.0, 0.0))
