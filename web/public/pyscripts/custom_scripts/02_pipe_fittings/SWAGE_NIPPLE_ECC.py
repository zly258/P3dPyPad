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
          TooltipShort=u"偏心异径短节 Eccentric Swage Nipple (MSS SP-95)",
          TooltipLong=u"MSS SP-95 / SH/T 3419 锻钢偏心异径短节 Eccentric Swage Nipple，含加长两端直管段、底平偏心锥段与贯通内流道",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="PL")
@group("MainDimensions", TooltipLong=u"偏心异径短节主要几何参数")
@param(D1=LENGTH, TooltipShort=u"大端外径", TooltipLong=u"大端公称外径 D1 (mm)")
@param(D2=LENGTH, TooltipShort=u"小端外径", TooltipLong=u"小端公称外径 D2 (mm)")
@param(L_LEN=LENGTH, TooltipShort=u"总长度", TooltipLong=u"异径短节总长度 L_LEN (mm)", Ask4Dist=True)
@param(WT1=LENGTH, TooltipShort=u"大端壁厚", TooltipLong=u"大端公称壁厚 WT1 (mm)")
@param(WT2=LENGTH, TooltipShort=u"小端壁厚", TooltipLong=u"小端公称壁厚 WT2 (mm)")
def SWAGE_NIPPLE_ECC(
    s,
    D1=60.3,
    D2=33.4,
    L_LEN=165.0,
    WT1=5.5,
    WT2=4.5,
    ID=u"SWAGE_NIPPLE_ECC",
    **kw
):
    u"""偏心异径短节 Eccentric Swage Nipple (大端沿 +X 轴起于原点, 底平偏心位于 -Z 侧)。"""
    D1 = max(20.0, float(D1))
    D2 = max(12.0, min(D1 - 2.0, float(D2)))
    L_LEN = max(40.0, float(L_LEN))
    r1, r2 = D1 / 2.0, D2 / 2.0
    WT1 = max(1.5, min(r1 - 2.0, float(WT1)))
    WT2 = max(1.5, min(r2 - 2.0, float(WT2)))
    r1_in, r2_in = r1 - WT1, r2 - WT2

    ecc = r1 - r2
    l_stub = L_LEN * 0.30
    l_cone = L_LEN - 2.0 * l_stub

    # 外壳：大端直段 + 偏心锥段 + 小端直段（小端中心下移 -ecc 实现底平）
    # 注意 E 的符号：CONE 绕 Y 轴转 90° 后，局部 +X 偏移会映射到 -Z，
    # 因此要让小端落到 -Z（与小端直段同心）必须传 E=+ecc。
    # 传 -ecc 会让锥段小端跑到 +Z，与小端直段错开 2*ecc，形成断开/穿模。
    o_out = CYLINDER(s, R=r1, H=l_stub, O=0.0).rotateY(90.0)
    o_c = CONE(s, R1=r1, R2=r2, H=l_cone, E=ecc).rotateY(90.0).translate((l_stub, 0.0, 0.0))
    o_out.uniteWith(o_c)
    o_c.erase()
    o_s = CYLINDER(s, R=r2, H=l_stub, O=0.0).rotateY(90.0).translate((l_stub + l_cone, 0.0, -ecc))
    o_out.uniteWith(o_s)
    o_s.erase()

    # 内孔：对应两端直孔 + 中间偏心锥孔
    o_in = CYLINDER(s, R=r1_in, H=l_stub + 2.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_ic = CONE(s, R1=r1_in, R2=r2_in, H=l_cone, E=ecc).rotateY(90.0).translate((l_stub, 0.0, 0.0))
    o_in.uniteWith(o_ic)
    o_ic.erase()
    o_is = CYLINDER(s, R=r2_in, H=l_stub + 2.0, O=0.0).rotateY(90.0).translate((l_stub + l_cone, 0.0, -ecc))
    o_in.uniteWith(o_is)
    o_is.erase()

    o_out.subtractFrom(o_in)
    o_in.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_LEN, 0.0, -ecc), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_LEN', (0.0, 0.0, 0.0), (L_LEN, 0.0, 0.0))
