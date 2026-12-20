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
          TooltipShort=u"锻钢内螺纹三通 (GB/T 14383)",
          TooltipLong=u"GB/T 14383-2021 / ASME B16.11 锻钢内螺纹等径/异径三通 (Class 3000)，含加厚锻钢主管与支管肩部、三端内螺纹台阶孔与贯通流道",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"锻钢内螺纹三通主要几何参数")
@param(D_HUB=LENGTH, TooltipShort=u"主管端部外径", TooltipLong=u"主管螺纹端外径 D_HUB (mm)")
@param(D_HUB_BR=LENGTH, TooltipShort=u"支管端部外径", TooltipLong=u"支管螺纹端外径 D_HUB_BR (mm)")
@param(D_TH=LENGTH, TooltipShort=u"主管螺纹孔径", TooltipLong=u"主管内螺纹孔径 D_TH (mm)")
@param(D_TH_BR=LENGTH, TooltipShort=u"支管螺纹孔径", TooltipLong=u"支管内螺纹孔径 D_TH_BR (mm)")
@param(D_IN=LENGTH, TooltipShort=u"主管通流内径", TooltipLong=u"主管内部通流孔径 D_IN (mm)")
@param(D_IN_BR=LENGTH, TooltipShort=u"支管通流内径", TooltipLong=u"支管内部通流孔径 D_IN_BR (mm)")
@param(A_LEN=LENGTH, TooltipShort=u"中心至主管端距", TooltipLong=u"三通中心至主管端面距离 A_LEN (mm)", Ask4Dist=True)
@param(A_BR=LENGTH, TooltipShort=u"中心至支管端距", TooltipLong=u"三通中心至支管端面距离 A_BR (mm)", Ask4Dist=True)
@param(J_TH=LENGTH, TooltipShort=u"螺纹深度", TooltipLong=u"内螺纹旋合深度 J_TH (mm)")
def TEE_TH_GBT14383(
    s,
    D_HUB=45.3,
    D_HUB_BR=45.3,
    D_TH=33.4,
    D_TH_BR=33.4,
    D_IN=26.6,
    D_IN_BR=26.6,
    A_LEN=38.0,
    A_BR=38.0,
    J_TH=17.3,
    ID=u"TEE_TH_GBT14383",
    **kw
):
    u"""锻钢内螺纹三通 (中心在原点, 主管沿 X 轴 [-A_LEN, +A_LEN], 支管沿 +Z 轴 [0, +A_BR])。"""
    D_HUB = max(20.0, float(D_HUB))
    D_HUB_BR = max(18.0, min(D_HUB, float(D_HUB_BR)))
    D_TH = max(12.0, min(D_HUB - 4.0, float(D_TH)))
    D_TH_BR = max(10.0, min(D_HUB_BR - 4.0, float(D_TH_BR)))
    D_IN = max(8.0, min(D_TH - 2.0, float(D_IN)))
    D_IN_BR = max(6.0, min(D_TH_BR - 2.0, float(D_IN_BR)))
    A_LEN = max(D_HUB * 0.65, float(A_LEN))
    A_BR = max(D_HUB_BR * 0.65, float(A_BR))
    J_TH = max(6.0, min(min(A_LEN, A_BR) * 0.70, float(J_TH)))

    r_hub, r_hub_br = D_HUB / 2.0, D_HUB_BR / 2.0
    r_th, r_th_br = D_TH / 2.0, D_TH_BR / 2.0
    r_in, r_in_br = D_IN / 2.0, D_IN_BR / 2.0

    # 先并外壳
    o_body = CYLINDER(s, R=r_hub, H=2.0 * A_LEN, O=0.0).rotateY(90.0).translate((-A_LEN, 0.0, 0.0))
    o_br = CYLINDER(s, R=r_hub_br, H=A_BR, O=0.0)
    o_body.uniteWith(o_br)
    o_br.erase()

    # 再并内芯
    o_core = CYLINDER(s, R=r_in, H=2.0 * A_LEN + 4.0, O=0.0).rotateY(90.0).translate((-A_LEN - 2.0, 0.0, 0.0))
    o_c_br = CYLINDER(s, R=r_in_br, H=A_BR + 2.0, O=0.0)
    o_core.uniteWith(o_c_br)
    o_c_br.erase()

    o_th1 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateY(90.0).translate((-A_LEN - 2.0, 0.0, 0.0))
    o_core.uniteWith(o_th1)
    o_th1.erase()
    o_th2 = CYLINDER(s, R=r_th, H=J_TH + 2.0, O=0.0).rotateY(90.0).translate((A_LEN - J_TH, 0.0, 0.0))
    o_core.uniteWith(o_th2)
    o_th2.erase()
    o_th3 = CYLINDER(s, R=r_th_br, H=J_TH + 2.0, O=0.0).translate((0.0, 0.0, A_BR - J_TH))
    o_core.uniteWith(o_th3)
    o_th3.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-A_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((A_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, A_BR), (0.0, 0.0, 1.0))
    s.setLinearDimension('A_LEN', (0.0, 0.0, 0.0), (A_LEN, 0.0, 0.0))
    s.setLinearDimension('A_BR', (0.0, 0.0, 0.0), (0.0, 0.0, A_BR))
