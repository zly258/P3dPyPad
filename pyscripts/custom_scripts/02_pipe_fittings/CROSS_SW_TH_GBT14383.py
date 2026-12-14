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

@activate(Group="Cross",
          TooltipShort=u"锻钢承插焊/内螺纹四通 (GB/T 14383)",
          TooltipLong=u"GB/T 14383-2021 / ASME B16.11 锻钢承插焊(SW)与内螺纹(TH)四通 (Class 3000)，含四向加厚锻钢肩部、端部承插/螺纹台阶孔与交叉贯通流道",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"锻钢承插焊/内螺纹四通主要几何参数")
@param(D_HUB=LENGTH, TooltipShort=u"端部外径", TooltipLong=u"四通加厚端肩外径 D_HUB (mm)")
@param(D_BORE=LENGTH, TooltipShort=u"承插/螺纹孔径", TooltipLong=u"承插口或内螺纹孔径 D_BORE (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"四通内部交叉通流孔径 D_IN (mm)")
@param(A_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"四通中心至各端面距离 A_LEN (mm)", Ask4Dist=True)
@param(J_DEP=LENGTH, TooltipShort=u"插深/螺纹深", TooltipLong=u"承插深度或内螺纹深度 J_DEP (mm)")
def CROSS_SW_TH_GBT14383(
    s,
    D_HUB=45.3,
    D_BORE=33.9,
    D_IN=26.6,
    A_LEN=35.0,
    J_DEP=13.0,
    ID=u"CROSS_SW_TH_GBT14383",
    **kw
):
    u"""锻钢承插焊/内螺纹四通 (中心在原点, 主管沿 X 轴, 支管沿 Z 轴)。"""
    D_HUB = max(20.0, float(D_HUB))
    D_BORE = max(12.0, min(D_HUB - 4.0, float(D_BORE)))
    D_IN = max(8.0, min(D_BORE - 2.0, float(D_IN)))
    A_LEN = max(D_HUB * 0.60, float(A_LEN))
    J_DEP = max(6.0, min(A_LEN * 0.70, float(J_DEP)))

    r_hub = D_HUB / 2.0
    r_bore = D_BORE / 2.0
    r_in = D_IN / 2.0

    # 先并外壳
    o_body = CYLINDER(s, R=r_hub, H=2.0 * A_LEN, O=0.0).rotateY(90.0).translate((-A_LEN, 0.0, 0.0))
    o_br = CYLINDER(s, R=r_hub, H=2.0 * A_LEN, O=0.0).translate((0.0, 0.0, -A_LEN))
    o_body.uniteWith(o_br)
    o_br.erase()

    # 再并内芯
    o_core = CYLINDER(s, R=r_in, H=2.0 * A_LEN + 4.0, O=0.0).rotateY(90.0).translate((-A_LEN - 2.0, 0.0, 0.0))
    o_c2 = CYLINDER(s, R=r_in, H=2.0 * A_LEN + 4.0, O=0.0).translate((0.0, 0.0, -A_LEN - 2.0))
    o_core.uniteWith(o_c2)
    o_c2.erase()

    for dx in (-A_LEN - 2.0, A_LEN - J_DEP):
        o_s = CYLINDER(s, R=r_bore, H=J_DEP + 2.0, O=0.0).rotateY(90.0).translate((dx, 0.0, 0.0))
        o_core.uniteWith(o_s)
        o_s.erase()
    for dz in (-A_LEN - 2.0, A_LEN - J_DEP):
        o_s = CYLINDER(s, R=r_bore, H=J_DEP + 2.0, O=0.0).translate((0.0, 0.0, dz))
        o_core.uniteWith(o_s)
        o_s.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-A_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((A_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, -A_LEN), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, A_LEN), (0.0, 0.0, 1.0))
    s.setLinearDimension('A_LEN', (0.0, 0.0, 0.0), (A_LEN, 0.0, 0.0))
