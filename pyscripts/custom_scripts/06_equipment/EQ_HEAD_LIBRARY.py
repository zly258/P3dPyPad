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

@activate(Group="Equipment",
          TooltipShort=u"压力容器封头 (GB/T 25198)",
          TooltipLong=u"GB/T 25198-2023 压力容器封头，按 H_TYPE 选择椭圆形(EHA)/碟形(DHA)/半球形/锥形/平盖封头，含直边段",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"封头主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"封头外径", TooltipLong=u"封头内径对应的外径 Do (mm)", Ask4Dist=True)
@param(H_TYPE=ENUM, TooltipShort=u"封头型式", TooltipLong=u"封头型式代号")
@enum(0, u"椭圆形封头 EHA")
@enum(1, u"碟形封头 DHA")
@enum(2, u"半球形封头")
@enum(3, u"锥形封头")
@enum(4, u"平盖")
@param(H_HEAD=LENGTH0, TooltipShort=u"封头深度", TooltipLong=u"封头曲面深度 h (mm)，0 表示按标准比例自动计算")
@param(SF=LENGTH, TooltipShort=u"直边高度", TooltipLong=u"封头直边段高度 h1 (mm)，常用 25/40/50", Ask4Dist=True)
@param(T_HEAD=LENGTH, TooltipShort=u"封头厚度", TooltipLong=u"封头壁厚 δ (mm)")
@param(A_CONE=ANGLE, TooltipShort=u"锥顶半角", TooltipLong=u"锥形封头半顶角 α (度)，仅 H_TYPE=3 时有效")
def EQ_HEAD_LIBRARY(
    s,
    D=1600.0,
    H_TYPE=0,
    H_HEAD=0.0,
    SF=40.0,
    T_HEAD=12.0,
    A_CONE=30.0,
    ID=u"EQ_HEAD_LIBRARY",
    **kw
):
    u"""GB/T 25198 封头 (直边段下端在 Z=0，曲面向上生长，Port 1 在 Z=0 与筒体对接)。"""
    D = max(100.0, float(D))
    R = D / 2.0
    H_TYPE = int(H_TYPE)
    if H_TYPE < 0 or H_TYPE > 4:
        H_TYPE = 0
    H_HEAD = float(H_HEAD)
    SF = max(0.0, float(SF))
    T_HEAD = max(2.0, float(T_HEAD))
    A_CONE = float(A_CONE)
    if A_CONE < 5.0:
        A_CONE = 5.0
    if A_CONE > 80.0:
        A_CONE = 80.0

    import math as _m

    # 1. 直边段（所有封头通用，从 Z=0 起）
    o_main = CYLINDER(s, R=R, H=max(SF, 1.0), O=0.0)
    z_curve = max(SF, 1.0)

    # 2. 按型式生成曲面段
    if H_TYPE == 0:
        # 椭圆形封头 EHA：标准长短轴比 2:1，深度 h = 0.25D
        if H_HEAD <= 0.0:
            H_HEAD = D * 0.25
        if H_HEAD > R:
            H_HEAD = R
        o_hd = ELLIPSOIDHEAD(s, R=R, H=H_HEAD).translate((0.0, 0.0, z_curve - 2.0))
    elif H_TYPE == 1:
        # 碟形封头 DHA：球面冠部 R=Di + 过渡环 r=0.1Di，标准深度约 0.194D。
        # TORISPHERICHEAD 在部分内核下包围盒溢出，这里用椭球封头按标准盘高建模，
        # 曲面比例与碟形封头一致（盘高/R = 0.388），并保留直边段。
        if H_HEAD <= 0.0:
            H_HEAD = D * 0.194
        if H_HEAD > R:
            H_HEAD = R
        o_hd = ELLIPSOIDHEAD(s, R=R, H=H_HEAD).translate((0.0, 0.0, z_curve - 2.0))
    elif H_TYPE == 2:
        # 半球形封头：深度 = R
        H_HEAD = R
        o_hd = HALFSPHERE(s, R=R).translate((0.0, 0.0, z_curve - 1.0))
    elif H_TYPE == 3:
        # 锥形封头：按半顶角计算高度，R2 取小端（接管口径）
        a = _m.radians(A_CONE)
        H_HEAD = R / _m.tan(a) if _m.tan(a) > 1e-6 else R
        r_top = max(R * 0.10, 40.0)
        o_hd = CONE(s, R1=R, R2=r_top, H=H_HEAD, E=0.0).translate((0.0, 0.0, z_curve - 2.0))
        # 锥形封头小端接管短节
        o_noz = CYLINDER(s, R=r_top, H=max(60.0, R * 0.12), O=r_top * 0.55).translate((0.0, 0.0, z_curve - 2.0 + H_HEAD - 4.0))
        o_main.uniteWith(o_noz)
        o_noz.erase()
    else:
        # 平盖：厚度 = T_HEAD，无曲面
        H_HEAD = 0.0
        o_hd = CYLINDER(s, R=R, H=max(T_HEAD, 8.0), O=0.0).translate((0.0, 0.0, z_curve - 1.0))

    o_main.uniteWith(o_hd)
    o_hd.erase()

    # 3. 封头与筒体对接处的坡口过渡环（略大于外径，便于识别焊缝）
    if SF > 2.0:
        o_weld = CYLINDER(s, R=R + 1.0, H=max(4.0, T_HEAD * 0.35), O=R - T_HEAD * 1.2).translate((0.0, 0.0, SF * 0.45))
        o_main.uniteWith(o_weld)
        o_weld.erase()

    z_top = z_curve - 2.0 + H_HEAD
    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('D', (-R, 0.0, 0.0), (R, 0.0, 0.0))
    if H_HEAD > 1.0:
        s.setLinearDimension('SF', (R - 10.0, 0.0, 0.0), (R - 10.0, 0.0, z_curve))
