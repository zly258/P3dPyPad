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

@activate(Group="Reducer",
          TooltipShort=u"承插焊异径衬套 Reducer Insert (MSS SP-79)",
          TooltipLong=u"MSS SP-79 / SH/T 3410 锻钢承插焊异径衬套 Reducer Insert，用于标准承插焊管件内缩径连接小口径管，含外插台肩、加厚外缘与小端承插孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="PL")
@group("MainDimensions", TooltipLong=u"承插焊异径衬套主要几何参数")
@param(D1_OUT=LENGTH, TooltipShort=u"插肩外径", TooltipLong=u"插入大端承插孔的外径 D1_OUT (mm)")
@param(D_FLANGE=LENGTH, TooltipShort=u"外缘凸肩外径", TooltipLong=u"外露端加厚凸肩外径 D_FLANGE (mm)")
@param(D2_BORE=LENGTH, TooltipShort=u"小端承插孔径", TooltipLong=u"小端承插口内径 D2_BORE (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"中心通流孔径 D_IN (mm)")
@param(L_LEN=LENGTH, TooltipShort=u"总长度", TooltipLong=u"衬套总长度 L_LEN (mm)", Ask4Dist=True)
@param(L_SPIGOT=LENGTH, TooltipShort=u"插入深度", TooltipLong=u"大端插肩插入长度 L_SPIGOT (mm)")
@param(J_DEP=LENGTH, TooltipShort=u"小端插深", TooltipLong=u"小端承插深度 J_DEP (mm)")
def REDUCER_INSERT_SW(
    s,
    D1_OUT=48.3,
    D_FLANGE=55.0,
    D2_BORE=33.9,
    D_IN=26.6,
    L_LEN=38.0,
    L_SPIGOT=13.0,
    J_DEP=13.0,
    ID=u"REDUCER_INSERT_SW",
    **kw
):
    u"""承插焊异径衬套 Reducer Insert (沿 +X 轴 [0, L_LEN], Port 1 在 X=0 大端插肩, Port 2 在 X=L_LEN 小端承插口)。"""
    D1_OUT = max(20.0, float(D1_OUT))
    D_FLANGE = max(D1_OUT + 3.0, float(D_FLANGE))
    D2_BORE = max(12.0, min(D1_OUT - 4.0, float(D2_BORE)))
    D_IN = max(8.0, min(D2_BORE - 2.0, float(D_IN)))
    L_LEN = max(22.0, float(L_LEN))
    L_SPIGOT = max(6.0, min(L_LEN * 0.55, float(L_SPIGOT)))
    J_DEP = max(5.0, min(L_LEN * 0.55, float(J_DEP)))

    r1 = D1_OUT / 2.0
    rf = D_FLANGE / 2.0
    rb = D2_BORE / 2.0
    r_in = D_IN / 2.0

    o_body = CYLINDER(s, R=r1, H=L_SPIGOT + 2.0, O=0.0).rotateY(90.0)
    o_rim = CYLINDER(s, R=rf, H=L_LEN - L_SPIGOT, O=0.0).rotateY(90.0).translate((L_SPIGOT, 0.0, 0.0))
    o_body.uniteWith(o_rim)
    o_rim.erase()

    o_core = CYLINDER(s, R=r_in, H=L_LEN + 4.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_b2 = CYLINDER(s, R=rb, H=J_DEP + 2.0, O=0.0).rotateY(90.0).translate((L_LEN - J_DEP, 0.0, 0.0))
    o_core.uniteWith(o_b2)
    o_b2.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_LEN', (0.0, 0.0, 0.0), (L_LEN, 0.0, 0.0))
