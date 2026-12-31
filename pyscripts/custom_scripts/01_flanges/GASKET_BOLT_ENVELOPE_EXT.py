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

@activate(Group="Gasket",
          TooltipShort=u"椭圆形RTJ环垫/冲齿垫与双头螺柱包络 (HG/T 20612~20634)",
          TooltipLong=u"HG/T 20608/20612/20613/20634 椭圆形金属环垫(Oval RTJ)、冲齿复合垫及双头螺柱+螺母装配抽螺栓校验包络",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Undefined_ET")
@group("MainDimensions", TooltipLong=u"垫片与紧固件包络主要几何参数")
@param(D_OUT=LENGTH, TooltipShort=u"外径", TooltipLong=u"垫片外径或螺栓分布外径 D_OUT (mm)")
@param(D_IN=LENGTH, TooltipShort=u"内径", TooltipLong=u"垫片内孔直径 D_IN (mm)")
@param(T_GSK=LENGTH, TooltipShort=u"厚度", TooltipLong=u"垫片厚度或螺柱长度包络 T_GSK (mm)", Ask4Dist=True)
@param(L_BOLT=LENGTH, TooltipShort=u"螺柱参考长", TooltipLong=u"双头螺柱抽螺栓空间校验包络长度（小于等于0表示仅垫片）L_BOLT (mm)")
def GASKET_BOLT_ENVELOPE_EXT(
    s,
    D_OUT=160.3,
    D_IN=127.0,
    T_GSK=17.5,
    L_BOLT=0.0,
    ID=u"GASKET_BOLT_ENVELOPE_EXT",
    **kw
):
    u"""椭圆形金属环垫/冲齿垫与螺柱抽螺栓包络 (中心在原点, Port 1 在 X=-T_GSK/2 朝 -X, Port 2 在 X=+T_GSK/2 朝 +X)。"""
    D_OUT = max(25.0, float(D_OUT))
    D_IN = max(10.0, min(D_OUT - 6.0, float(D_IN)))
    T_GSK = max(2.0, float(T_GSK))
    L_BOLT = float(L_BOLT)

    half_t = T_GSK / 2.0
    o_main = CYLINDER(s, R=D_OUT / 2.0, H=T_GSK, O=D_IN / 2.0).rotateY(90.0).translate((-half_t, 0.0, 0.0))

    if L_BOLT > 20.0:
        r_pcd = D_OUT / 2.0
        for sy in (-1.0, 1.0):
            o_b = CYLINDER(s, R=10.0, H=L_BOLT, O=0.0).rotateY(90.0).translate((-L_BOLT / 2.0, sy * r_pcd, 0.0))
            o_main.uniteWith(o_b)
            o_b.erase()

    o_main.setColor(250)
    s.setPoint((-half_t, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_t, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('T_GSK', (-half_t, 0.0, 0.0), (half_t, 0.0, 0.0))
