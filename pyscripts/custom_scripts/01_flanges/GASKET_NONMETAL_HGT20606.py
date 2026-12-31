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
          TooltipShort=u"非金属平垫片 (HG/T 20606 PN16 RF)",
          TooltipLong=u"HG/T 20606-2009 非金属平垫片，用于突面法兰的低压常温密封，可调内径外径与厚度",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Undefined_ET")
@group("MainDimensions", TooltipLong=u"非金属平垫片主要几何尺寸参数")
@param(D_IN=LENGTH, TooltipShort=u"垫片内径", TooltipLong=u"垫片内径 Di (mm)，应大于法兰内孔并小于螺栓孔内切圆")
@param(D_OUT=LENGTH, TooltipShort=u"垫片外径", TooltipLong=u"垫片外径 Do (mm)，突面法兰时等于突面外径")
@param(T_G=LENGTH, TooltipShort=u"垫片厚度", TooltipLong=u"垫片厚度 T (mm)，橡胶板常用 3 mm，非石棉 1.5~3 mm", Ask4Dist=True)
def GASKET_NONMETAL_HGT20606(
    s,
    D_IN=61.0,
    D_OUT=107.0,
    T_G=3.0,
    ID=u"GASKET_NONMETAL_HGT20606",
    **kw
):
    u"""HG/T 20606 非金属平垫片 (Port 1 在 X=0，Port 2 在 X=T_G)。"""
    D_IN = max(10.0, float(D_IN))
    D_OUT = max(D_IN + 6.0, float(D_OUT))
    T_G = float(T_G)
    if T_G < 0.5:
        T_G = 0.5

    r_in = D_IN / 2.0
    r_out = D_OUT / 2.0

    # 单个圆环，沿 +Z 生长后绕 Y 轴转 90° 使轴线落到 +X
    o_main = CYLINDER(s, R=r_out, H=T_G, O=r_in).rotateY(90.0)

    o_main.setColor(250)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((T_G, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('T_G', (0.0, 0.0, 0.0), (T_G, 0.0, 0.0))
