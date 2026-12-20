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
          TooltipShort=u"PN160~320高压锻钢三通/四通/弯头 (JB/T 2770)",
          TooltipLong=u"JB/T 2768~2778 PN160~320 高压锻钢整体块式三通与弯头，含厚壁承压块体、双头螺柱连接端面及高压小通径内流道",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"高压锻钢三通主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称通径外径", TooltipLong=u"高压管道外径 D (mm)")
@param(D_IN=LENGTH, TooltipShort=u"高压通孔径", TooltipLong=u"高压管件内部流道内径 D_IN (mm)")
@param(W_BLOCK=LENGTH, TooltipShort=u"锻钢块体厚", TooltipLong=u"高压锻钢整体块体厚度/宽度 W_BLOCK (mm)")
@param(C_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"中心至主管端面距离 C_LEN (mm)", Ask4Dist=True)
@param(M_LEN=LENGTH, TooltipShort=u"支管中心距", TooltipLong=u"中心至支管端面距离 M_LEN (mm)", Ask4Dist=True)
def FITTING_HP_JBT2770(
    s,
    D=60.3,
    D_IN=36.0,
    W_BLOCK=130.0,
    C_LEN=135.0,
    M_LEN=135.0,
    ID=u"FITTING_HP_JBT2770",
    **kw
):
    u"""JB/T 2770 PN160~320 高压锻钢三通 (中心在原点, 主管沿 X 轴, 支管沿 +Z 轴)。"""
    D = max(20.0, float(D))
    D_IN = max(8.0, min(D - 8.0, float(D_IN)))
    W_BLOCK = max(D + 24.0, float(W_BLOCK))
    C_LEN = max(W_BLOCK * 0.65, float(C_LEN))
    M_LEN = max(W_BLOCK * 0.65, float(M_LEN))

    r_in = D_IN / 2.0
    half_w = W_BLOCK / 2.0

    o_body = CORNERBOX(s, L=2.0 * C_LEN, W=W_BLOCK, H=W_BLOCK).translate((-C_LEN, -half_w, -half_w))
    o_br = CORNERBOX(s, L=W_BLOCK, W=W_BLOCK, H=M_LEN).translate((-half_w, -half_w, 0.0))
    o_body.uniteWith(o_br)
    o_br.erase()

    o_core = CYLINDER(s, R=r_in, H=2.0 * C_LEN + 4.0, O=0.0).rotateY(90.0).translate((-C_LEN - 2.0, 0.0, 0.0))
    o_c_br = CYLINDER(s, R=r_in, H=M_LEN + 2.0, O=0.0)
    o_core.uniteWith(o_c_br)
    o_c_br.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-C_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((C_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, M_LEN), (0.0, 0.0, 1.0))
    s.setLinearDimension('C_LEN', (0.0, 0.0, 0.0), (C_LEN, 0.0, 0.0))
    s.setLinearDimension('M_LEN', (0.0, 0.0, 0.0), (0.0, 0.0, M_LEN))
