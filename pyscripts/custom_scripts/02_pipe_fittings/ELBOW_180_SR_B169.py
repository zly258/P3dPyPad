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
          TooltipShort=u"180°短半径回转弯头 (ASME B16.9 / GB/T 12459)",
          TooltipLong=u"ASME B16.9 / GB/T 12459 180° 短半径 (1D) 对焊回转弯头，用于紧凑型盘管与换热管束回转连接",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"180°短半径回转弯头主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称外径", TooltipLong=u"弯头公称外径 D (mm)")
@param(O_DIST=LENGTH, TooltipShort=u"两中心距", TooltipLong=u"两并行管口中心距 O = 2*R (mm)", Ask4Dist=True)
@param(WT=LENGTH, TooltipShort=u"壁厚", TooltipLong=u"弯头公称壁厚 WT (mm)")
def ELBOW_180_SR_B169(
    s,
    D=114.3,
    O_DIST=203.0,
    WT=6.02,
    ID=u"ELBOW_180_SR_B169",
    **kw
):
    u"""180° 短半径回转弯头 (Port 1 在 (0,-R,0) 朝 -X, Port 2 在 (0,+R,0) 朝 -X, 弯弧向 +X 突出)。"""
    D = max(20.0, float(D))
    r_p = D / 2.0
    O_DIST = max(D + 10.0, float(O_DIST))
    R_B = O_DIST / 2.0
    WT = max(2.0, min(r_p - 3.0, float(WT)))
    r_in = r_p - WT

    o_main = ARC3D(s, D=r_p, R=R_B, A=180.0)
    p0 = o_main.pointAt(0)
    v0 = o_main.directionAt(0)
    p1 = o_main.pointAt(1)
    v1 = o_main.directionAt(1)

    o_in = ARC3D(s, D=r_in, R=R_B, A=180.0)
    o_main.subtractFrom(o_in)
    o_in.erase()

    s.setPoint(p0, v0)
    s.setPoint(p1, v1)
    s.setLinearDimension('O_DIST', p0, p1)
