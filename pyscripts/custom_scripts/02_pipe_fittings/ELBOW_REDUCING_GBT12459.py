# -*- coding: utf-8 -*-
import math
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
          TooltipShort=u"异径弯头 (GB/T 12459)",
          TooltipLong=u"GB/T 12459-2017 异径弯头，两端通径不同，用于既转弯又缩径的管段，可减少一个异径管与一个弯头的焊接点",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"异径弯头主要几何尺寸参数")
@param(D1=LENGTH, TooltipShort=u"大端外径", TooltipLong=u"入口大端管道外径 D1 (mm)")
@param(D2=LENGTH, TooltipShort=u"小端外径", TooltipLong=u"出口小端管道外径 D2 (mm)")
@param(R=LENGTH, TooltipShort=u"弯曲半径", TooltipLong=u"弯头中心线弯曲半径 R (mm)，长半径取 1.5D", Ask4Dist=True)
@param(A=ANGLE, TooltipShort=u"弯曲角度", TooltipLong=u"弯曲角度 A (度)，常用 90° 或 45°")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管壁厚 t (mm)，0 表示实心建模")
def ELBOW_REDUCING_GBT12459(
    s,
    D1=60.3,
    D2=48.3,
    R=76.0,
    A=90.0,
    OF=-1.0,
    ID=u"ELBOW_REDUCING_GBT12459",
    **kw
):
    u"""GB/T 12459 异径弯头 (Port 1 在大端，Port 2 随角度 A 在小端)。"""
    D1 = max(10.0, float(D1))
    D2 = max(10.0, float(D2))
    if D2 > D1:
        D1, D2 = D2, D1
    R = float(R)
    A = float(A)
    if A <= 0.0 or A >= 180.0:
        A = 90.0

    r1 = D1 / 2.0
    r2 = D2 / 2.0
    # 弯曲半径必须大于大端截面半径，否则内侧自交
    if R <= r1:
        R = r1 + 0.0001

    a_rad = math.radians(A)
    # 切线长 T = R * tan(A/2)
    t_len = R * math.tan(a_rad / 2.0)

    OF = float(OF)
    if OF < 0.0:
        wall = max(1.5, D1 * 0.05)
    else:
        wall = max(1.0, OF)
    r1_in = max(0.1, r1 - wall)
    r2_in = max(0.1, r2 - wall)

    # ARC3D2 的 D / D2 是截面半径
    o_main = ARC3D2(s, D=r1, D2=r2, R=R, A=A)

    # Plant 3D 真机 aqa.math.Point3d/Vector3d 不可直接 tuple() 迭代，应直接透传给 s.setPoint
    p1 = (t_len, 0.0, 0.0)
    p2 = (-t_len * math.cos(a_rad), t_len * math.sin(a_rad), 0.0)
    v1 = (1.0, 0.0, 0.0)
    v2 = (-math.cos(a_rad), math.sin(a_rad), 0.0)

    try:
        p1 = o_main.pointAt(0)
        p2 = o_main.pointAt(1)
        v1 = o_main.directionAt(0)
        v2 = o_main.directionAt(1)
    except Exception:
        pass

    # 内流道：严格校验空心扫掠减法，禁止静默吞错导致输出实心闷头弯头
    if r1_in > 0.0 and r2_in > 0.0 and r1_in < r1 and r2_in < r2:
        o_inner = ARC3D2(s, D=r1_in, D2=r2_in, R=R, A=A)
        o_main.subtractFrom(o_inner)
        o_inner.erase()
    else:
        raise ValueError(
            "ELBOW_REDUCING_GBT12459 invalid inner bore radii: r1_in=%.2f, r2_in=%.2f" % (r1_in, r2_in)
        )

    o_main.setColor(155)
    s.setPoint(p1, v1)
    s.setPoint(p2, v2)
    s.setLinearDimension('R', (0.0, 0.0, 0.0), (0.0, R, 0.0))
