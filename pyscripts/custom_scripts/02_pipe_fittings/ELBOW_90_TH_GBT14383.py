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
          TooltipShort=u"锻钢内螺纹90°弯头 (GB/T 14383)",
          TooltipLong=u"GB/T 14383-2021 / ASME B16.11 锻钢内螺纹 90° 弯头 (Class 3000)，含加厚锻钢承肩、两端内螺纹台阶孔与贯通内流道",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"锻钢内螺纹90°弯头主要几何参数")
@param(D_HUB=LENGTH, TooltipShort=u"端部外径", TooltipLong=u"螺纹端加厚肩外径 D_HUB (mm)")
@param(D_TH=LENGTH, TooltipShort=u"螺纹孔径", TooltipLong=u"内螺纹公称孔径 D_TH (mm)")
@param(D_IN=LENGTH, TooltipShort=u"通流内径", TooltipLong=u"弯头内部通流孔径 D_IN (mm)")
@param(A_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"弯头中心至端面距离 A_LEN (mm)", Ask4Dist=True)
@param(J_TH=LENGTH, TooltipShort=u"螺纹深度", TooltipLong=u"单端有效内螺纹深度 J_TH (mm)")
def ELBOW_90_TH_GBT14383(
    s,
    D_HUB=45.3,
    D_TH=33.4,
    D_IN=26.6,
    A_LEN=38.0,
    J_TH=17.3,
    ID=u"ELBOW_90_TH_GBT14383",
    **kw
):
    u"""锻钢内螺纹 90° 弯头 (中心在原点, Port 1 在 X=A_LEN 朝 +X, Port 2 在 Y=A_LEN 朝 +Y)。"""
    D_HUB = max(20.0, float(D_HUB))
    D_TH = max(12.0, min(D_HUB - 4.0, float(D_TH)))
    D_IN = max(8.0, min(D_TH - 2.0, float(D_IN)))
    A_LEN = max(D_HUB * 0.65, float(A_LEN))
    J_TH = max(6.0, min(A_LEN * 0.70, float(J_TH)))

    r_hub = D_HUB / 2.0
    r_th = D_TH / 2.0
    r_in = D_IN / 2.0
    r_bend = max(r_hub * 0.65, A_LEN * 0.55)
    l_hub = max(J_TH + 4.0, A_LEN * 0.60)

    # 先并外壳：中央弯转球过渡 + 两端加厚锻钢直肩（球与直肩等径，避免交界缩颈台阶）
    o_body = SPHERE(s, R=r_hub)
    o_h1 = CYLINDER(s, R=r_hub, H=A_LEN, O=0.0).rotateY(90.0)
    o_body.uniteWith(o_h1)
    o_h1.erase()
    o_h2 = CYLINDER(s, R=r_hub, H=A_LEN, O=0.0).rotateX(-90.0)
    o_body.uniteWith(o_h2)
    o_h2.erase()

    # 再并内芯：内流道球腔 + 两端流道 + 两端内螺纹台阶孔
    o_core = SPHERE(s, R=r_in)
    o_b1 = CYLINDER(s, R=r_in, H=A_LEN + 2.0, O=0.0).rotateY(90.0)
    o_core.uniteWith(o_b1)
    o_b1.erase()
    o_b2 = CYLINDER(s, R=r_in, H=A_LEN + 2.0, O=0.0).rotateX(-90.0)
    o_core.uniteWith(o_b2)
    o_b2.erase()

    o_th1 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateY(90.0).translate((A_LEN - J_TH, 0.0, 0.0))
    o_core.uniteWith(o_th1)
    o_th1.erase()
    o_th2 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateX(-90.0).translate((0.0, A_LEN - J_TH, 0.0))
    o_core.uniteWith(o_th2)
    o_th2.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((A_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, A_LEN, 0.0), (0.0, 1.0, 0.0))
    s.setLinearDimension('A_LEN', (0.0, 0.0, 0.0), (A_LEN, 0.0, 0.0))
