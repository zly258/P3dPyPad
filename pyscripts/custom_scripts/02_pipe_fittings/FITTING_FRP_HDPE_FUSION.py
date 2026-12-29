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

@activate(Group="Elbow",
          TooltipShort=u"FRP/HDPE 承插热熔90°弯头",
          TooltipLong=u"GB/T 13663 / HG/T 20696 玻璃钢(FRP)与高密度聚乙烯(HDPE)承插粘接/电热熔 90° 弯头，含加厚承插端肩与承插阶梯孔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"FRP/HDPE承插热熔弯头主要几何参数")
@param(D_HUB=LENGTH, TooltipShort=u"承口外径", TooltipLong=u"承插端加厚外径 D_HUB (mm)")
@param(D_BORE=LENGTH, TooltipShort=u"承插孔径", TooltipLong=u"承插口内径 D_BORE (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"弯头内部通流内径 D_IN (mm)")
@param(A_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"弯头中心至承插端面距 A_LEN (mm)", Ask4Dist=True)
@param(J_DEP=LENGTH, TooltipShort=u"承插深度", TooltipLong=u"承插口深度 J_DEP (mm)")
def FITTING_FRP_HDPE_FUSION(
    s,
    D_HUB=130.0,
    D_BORE=110.0,
    D_IN=96.0,
    A_LEN=125.0,
    J_DEP=38.0,
    ID=u"FITTING_FRP_HDPE_FUSION",
    **kw
):
    u"""FRP/HDPE 承插热熔 90° 弯头 (中心在原点, Port 1 在 X=A_LEN 朝 +X, Port 2 在 Y=A_LEN 朝 +Y)。"""
    D_HUB = max(25.0, float(D_HUB))
    D_BORE = max(16.0, min(D_HUB - 4.0, float(D_BORE)))
    D_IN = max(10.0, min(D_BORE - 3.0, float(D_IN)))
    A_LEN = max(D_HUB * 0.70, float(A_LEN))
    J_DEP = max(12.0, min(A_LEN * 0.60, float(J_DEP)))

    r_hub, r_bore, r_in = D_HUB / 2.0, D_BORE / 2.0, D_IN / 2.0

    # 中央过渡球与两端直肩等径，避免两臂交界处出现缩颈台阶（渲染上像穿模）
    o_body = SPHERE(s, R=r_hub)
    o_h1 = CYLINDER(s, R=r_hub, H=A_LEN, O=0.0).rotateY(90.0)
    o_body.uniteWith(o_h1)
    o_h1.erase()
    o_h2 = CYLINDER(s, R=r_hub, H=A_LEN, O=0.0).rotateX(-90.0)
    o_body.uniteWith(o_h2)
    o_h2.erase()

    o_core = SPHERE(s, R=r_in)
    o_b1 = CYLINDER(s, R=r_in, H=A_LEN + 2.0, O=0.0).rotateY(90.0)
    o_core.uniteWith(o_b1)
    o_b1.erase()
    o_b2 = CYLINDER(s, R=r_in, H=A_LEN + 2.0, O=0.0).rotateX(-90.0)
    o_core.uniteWith(o_b2)
    o_b2.erase()

    o_s1 = CYLINDER(s, R=r_bore, H=J_DEP + 2.0, O=0.0).rotateY(90.0).translate((A_LEN - J_DEP, 0.0, 0.0))
    o_core.uniteWith(o_s1)
    o_s1.erase()
    o_s2 = CYLINDER(s, R=r_bore, H=J_DEP + 2.0, O=0.0).rotateX(-90.0).translate((0.0, A_LEN - J_DEP, 0.0))
    o_core.uniteWith(o_s2)
    o_s2.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((A_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, A_LEN, 0.0), (0.0, 1.0, 0.0))
    s.setLinearDimension('A_LEN', (0.0, 0.0, 0.0), (A_LEN, 0.0, 0.0))
