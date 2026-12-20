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
          TooltipShort=u"锻钢六角对丝 Hex Nipple (ASME B16.11)",
          TooltipLong=u"ASME B16.11 / SH/T 3410 锻钢等径/异径六角对丝 Hex Nipple，含中央六角扳手台、两端外螺纹柱与贯通内孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THDM")
@group("MainDimensions", TooltipLong=u"锻钢六角对丝主要几何参数")
@param(D1=LENGTH, TooltipShort=u"大端外径", TooltipLong=u"大端外螺纹公称外径 D1 (mm)")
@param(D2=LENGTH, TooltipShort=u"小端外径", TooltipLong=u"小端外螺纹公称外径 D2 (mm)")
@param(AF_HEX=LENGTH, TooltipShort=u"六角对边", TooltipLong=u"中央六角扳手台对边宽度 AF_HEX (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"内部通流孔径 D_IN (mm)")
@param(L_LEN=LENGTH, TooltipShort=u"总长度", TooltipLong=u"六角对丝总长度 L_LEN (mm)", Ask4Dist=True)
@param(L_HEX=LENGTH, TooltipShort=u"六角台宽度", TooltipLong=u"中央六角台轴向宽度 L_HEX (mm)")
def NIPPLE_HEX_TH(
    s,
    D1=33.4,
    D2=33.4,
    AF_HEX=38.0,
    D_IN=24.3,
    L_LEN=62.0,
    L_HEX=13.0,
    ID=u"NIPPLE_HEX_TH",
    **kw
):
    u"""锻钢六角对丝 Hex Nipple (沿 +X 轴 [0, L_LEN])。"""
    D1 = max(14.0, float(D1))
    D2 = max(12.0, min(D1, float(D2)))
    AF_HEX = max(D1 + 4.0, float(AF_HEX))
    D_IN = max(6.0, min(D2 - 3.0, float(D_IN)))
    L_LEN = max(28.0, float(L_LEN))
    L_HEX = max(6.0, min(L_LEN * 0.45, float(L_HEX)))

    r1, r2, r_in = D1 / 2.0, D2 / 2.0, D_IN / 2.0
    l_th = (L_LEN - L_HEX) / 2.0

    o_body = CYLINDER(s, R=r1, H=l_th + 2.0, O=0.0).rotateY(90.0)
    o_hex = _hex_prism_x(s, AF_HEX, L_HEX).translate((l_th, 0.0, 0.0))
    o_body.uniteWith(o_hex)
    o_hex.erase()
    o_s2 = CYLINDER(s, R=r2, H=l_th + 2.0, O=0.0).rotateY(90.0).translate((l_th + L_HEX - 2.0, 0.0, 0.0))
    o_body.uniteWith(o_s2)
    o_s2.erase()

    o_bore = CYLINDER(s, R=r_in, H=L_LEN + 4.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_body.subtractFrom(o_bore)
    o_bore.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_LEN', (0.0, 0.0, 0.0), (L_LEN, 0.0, 0.0))
