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

def _hex_prism_x(s, af, length):
    u"""创建沿 +X 轴生长的正六角棱柱，对边距离为 af。"""
    o_hex = CYLINDER(s, R=af * 0.62, H=length, O=0.0).rotateY(90.0)
    for ang in (0.0, 60.0, 120.0):
        o_slab = BOX(s, L=af * 1.6, W=af, H=length + 2.0).rotateX(ang).translate((length / 2.0, 0.0, 0.0))
        o_hex.intersectWith(o_slab)
        o_slab.erase()
    return o_hex

@activate(Group="Coupling",
          TooltipShort=u"锻钢内螺纹活接头 Union (GB/T 14383)",
          TooltipLong=u"GB/T 14383-2021 / MSS SP-83 锻钢内螺纹活接头 Union (Class 3000)，含公/母接头、中央六角锁紧螺母与内螺纹阶梯孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"锻钢内螺纹活接头主要几何参数")
@param(D_HUB=LENGTH, TooltipShort=u"端部外径", TooltipLong=u"活接头两端外径 D_HUB (mm)")
@param(D_NUT=LENGTH, TooltipShort=u"螺母对边", TooltipLong=u"中央六角锁紧螺母对边宽度 D_NUT (mm)")
@param(D_TH=LENGTH, TooltipShort=u"螺纹孔径", TooltipLong=u"内螺纹公称孔径 D_TH (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"内部通流孔径 D_IN (mm)")
@param(L_LEN=LENGTH, TooltipShort=u"活接头总长", TooltipLong=u"活接头端面至端面总长 L_LEN (mm)", Ask4Dist=True)
@param(J_TH=LENGTH, TooltipShort=u"螺纹深度", TooltipLong=u"单端内螺纹旋合深度 J_TH (mm)")
def UNION_TH_GBT14383(
    s,
    D_HUB=45.3,
    D_NUT=60.0,
    D_TH=33.4,
    D_IN=26.6,
    L_LEN=68.0,
    J_TH=17.3,
    ID=u"UNION_TH_GBT14383",
    **kw
):
    u"""锻钢内螺纹活接头 Union (沿 +X 轴 [0, L_LEN])。"""
    D_HUB = max(20.0, float(D_HUB))
    D_NUT = max(D_HUB + 6.0, float(D_NUT))
    D_TH = max(12.0, min(D_HUB - 4.0, float(D_TH)))
    D_IN = max(8.0, min(D_TH - 2.0, float(D_IN)))
    L_LEN = max(36.0, float(L_LEN))
    J_TH = max(6.0, min(L_LEN * 0.38, float(J_TH)))

    r_hub = D_HUB / 2.0
    r_th = D_TH / 2.0
    r_in = D_IN / 2.0
    nut_len = L_LEN * 0.36
    nut_x = (L_LEN - nut_len) / 2.0

    o_body = CYLINDER(s, R=r_hub, H=L_LEN, O=0.0).rotateY(90.0)
    o_nut = _hex_prism_x(s, D_NUT, nut_len).translate((nut_x, 0.0, 0.0))
    o_body.uniteWith(o_nut)
    o_nut.erase()

    o_core = CYLINDER(s, R=r_in, H=L_LEN + 4.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_th1 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_core.uniteWith(o_th1)
    o_th1.erase()
    o_th2 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateY(90.0).translate((L_LEN - J_TH, 0.0, 0.0))
    o_core.uniteWith(o_th2)
    o_th2.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_LEN', (0.0, 0.0, 0.0), (L_LEN, 0.0, 0.0))
