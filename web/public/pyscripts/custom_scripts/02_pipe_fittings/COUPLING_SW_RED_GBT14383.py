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

@activate(Group="Coupling",
          TooltipShort=u"锻钢承插焊全/半/异径管箍 (GB/T 14383)",
          TooltipLong=u"GB/T 14383-2021 / ASME B16.11 锻钢承插焊全管箍(Full)、半管箍(Half)与异径管箍(Reducing Coupling)，含台阶外廓与双端承插孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"锻钢承插焊管箍主要几何参数")
@param(D_OUT=LENGTH, TooltipShort=u"大端外径", TooltipLong=u"管箍主体/大端外径 D_OUT (mm)")
@param(D_OUT2=LENGTH, TooltipShort=u"小端外径", TooltipLong=u"异径管箍小端外径（等径时等于 D_OUT）D_OUT2 (mm)")
@param(D_BORE1=LENGTH, TooltipShort=u"端1承插孔径", TooltipLong=u"端 1 承插孔内径 D_BORE1 (mm)")
@param(D_BORE2=LENGTH, TooltipShort=u"端2承插孔径", TooltipLong=u"端 2 承插孔内径 D_BORE2 (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"中心通流内径 D_IN (mm)")
@param(L_LEN=LENGTH, TooltipShort=u"管箍总长", TooltipLong=u"管箍总长度 L_LEN (mm)", Ask4Dist=True)
@param(J_DEP=LENGTH, TooltipShort=u"承插深度", TooltipLong=u"单端承插深度 J_DEP (mm)")
def COUPLING_SW_RED_GBT14383(
    s,
    D_OUT=45.3,
    D_OUT2=45.3,
    D_BORE1=33.9,
    D_BORE2=33.9,
    D_IN=26.6,
    L_LEN=41.0,
    J_DEP=13.0,
    ID=u"COUPLING_SW_RED_GBT14383",
    **kw
):
    u"""锻钢承插焊全/半/异径管箍 (沿 +X 轴 [0, L_LEN])。"""
    D_OUT = max(20.0, float(D_OUT))
    D_OUT2 = max(16.0, min(D_OUT, float(D_OUT2)))
    D_BORE1 = max(12.0, min(D_OUT - 3.5, float(D_BORE1)))
    D_BORE2 = max(10.0, min(D_OUT2 - 3.5, float(D_BORE2)))
    D_IN = max(6.0, min(min(D_BORE1, D_BORE2) - 1.5, float(D_IN)))
    L_LEN = max(20.0, float(L_LEN))
    J_DEP = max(5.0, min(L_LEN * 0.45, float(J_DEP)))

    r1, r2 = D_OUT / 2.0, D_OUT2 / 2.0
    rb1, rb2 = D_BORE1 / 2.0, D_BORE2 / 2.0
    r_in = D_IN / 2.0

    if abs(r1 - r2) < 0.5:
        o_body = CYLINDER(s, R=r1, H=L_LEN, O=0.0).rotateY(90.0)
    else:
        l1 = L_LEN * 0.45
        l2 = L_LEN * 0.40
        l_tr = L_LEN - l1 - l2
        o_body = CYLINDER(s, R=r1, H=l1, O=0.0).rotateY(90.0)
        o_c = CONE(s, R1=r1, R2=r2, H=l_tr, E=0.0).rotateY(90.0).translate((l1, 0.0, 0.0))
        o_body.uniteWith(o_c)
        o_c.erase()
        o_s2 = CYLINDER(s, R=r2, H=l2, O=0.0).rotateY(90.0).translate((l1 + l_tr, 0.0, 0.0))
        o_body.uniteWith(o_s2)
        o_s2.erase()

    o_core = CYLINDER(s, R=r_in, H=L_LEN + 4.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_b1 = CYLINDER(s, R=rb1, H=J_DEP + 2.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_core.uniteWith(o_b1)
    o_b1.erase()
    o_b2 = CYLINDER(s, R=rb2, H=J_DEP + 2.0, O=0.0).rotateY(90.0).translate((L_LEN - J_DEP, 0.0, 0.0))
    o_core.uniteWith(o_b2)
    o_b2.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_LEN', (0.0, 0.0, 0.0), (L_LEN, 0.0, 0.0))
