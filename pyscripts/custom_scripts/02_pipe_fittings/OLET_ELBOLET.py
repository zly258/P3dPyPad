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

@activate(Group="Olet",
          TooltipShort=u"弯头支管座 Elbolet (MSS SP-97)",
          TooltipLong=u"MSS SP-97 / GB/T 19326 锻制弯头支管座 Elbolet，用于 90° 长半径弯头背弧处切向/径向引出支管，含弯头背弧马鞍面、锥形补强肩与对焊直颈",
          LengthUnit="mm",
          Ports="2", FirstPortEndtypes="Universal_ET")
@group("MainDimensions", TooltipLong=u"弯头支管座主要几何参数")
@param(D_RUN=LENGTH, TooltipShort=u"弯头外径", TooltipLong=u"母体弯头公称外径 D_RUN (mm)")
@param(R_BEND=LENGTH, TooltipShort=u"弯头弯曲半径", TooltipLong=u"母体长半径弯头中心弯曲半径 R_BEND (mm)")
@param(D_BR=LENGTH, TooltipShort=u"支管外径", TooltipLong=u"支管端外径 D_BR (mm)")
@param(D_BASE=LENGTH, TooltipShort=u"补强座外径", TooltipLong=u"底部锥形补强肩外径 D_BASE (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"支管座高度", TooltipLong=u"弯头外壁至支管端面高度 H_LEN (mm)", Ask4Dist=True)
@param(WT_BR=LENGTH, TooltipShort=u"支管壁厚", TooltipLong=u"支管公称壁厚 WT_BR (mm)")
def OLET_ELBOLET(
    s,
    D_RUN=219.1,
    R_BEND=304.8,
    D_BR=60.3,
    D_BASE=92.0,
    H_LEN=55.0,
    WT_BR=3.91,
    ID=u"OLET_ELBOLET",
    **kw
):
    u"""弯头支管座 Elbolet (母体弯头背弧切点在 Z=0, 支管沿 +Z 轴引出)。"""
    D_RUN = max(60.0, float(D_RUN))
    r_run = D_RUN / 2.0
    R_BEND = max(r_run + 20.0, float(R_BEND))
    D_BR = max(20.0, min(D_RUN * 0.65, float(D_BR)))
    r_br = D_BR / 2.0
    r_base = max(r_br + 5.0, min(r_run * 0.92, float(D_BASE) / 2.0))
    H_LEN = max(20.0, float(H_LEN))
    WT_BR = max(2.0, min(r_br - 3.0, float(WT_BR)))
    r_br_in = r_br - WT_BR

    # 弯头背弧顶面位于 Z = 0，弯头环中心位于 (0, 0, -(R_BEND + r_run))
    r_torus = R_BEND + r_run
    z_bot = -14.0
    z_top = H_LEN
    z_neck = H_LEN * 0.62

    o_body = CONE(s, R1=r_base, R2=r_br, H=z_neck - z_bot, E=0.0).translate((0.0, 0.0, z_bot))
    o_neck = CYLINDER(s, R=r_br, H=z_top - z_neck, O=0.0).translate((0.0, 0.0, z_neck))
    o_body.uniteWith(o_neck)
    o_neck.erase()

    # 用圆环体裁切出贴合弯头背弧的双曲面马鞍底面 + 贯通支管内孔
    o_cut = TORUS(s, R1=R_BEND, R2=r_run).rotateX(90.0).translate((0.0, 0.0, -r_torus))
    o_bore = CYLINDER(s, R=r_br_in, H=(z_top - z_bot) + 12.0, O=0.0).translate((0.0, 0.0, z_bot - 6.0))
    o_cut.uniteWith(o_bore)
    o_bore.erase()

    o_body.subtractFrom(o_cut)
    o_cut.erase()

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_LEN', (0.0, 0.0, 0.0), (0.0, 0.0, z_top))
