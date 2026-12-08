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

@activate(Group="Cap",
          TooltipShort=u"翻边短节 (GB/T 12459 SE)",
          TooltipLong=u"GB/T 12459-2017 翻边短节，与松套法兰配套使用，直管端对焊、翻边端作密封面，省去焊死法兰便于对孔拆装",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"翻边短节主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"管外径", TooltipLong=u"短节直管段外径 D (mm)，与所连接管道外径一致")
@param(D_FL=LENGTH, TooltipShort=u"翻边外径", TooltipLong=u"翻边密封面外径 Df (mm)，应略大于松套法兰内孔")
@param(L_SE=LENGTH, TooltipShort=u"短节长度", TooltipLong=u"短节全长 L (mm)，长型 SE(L) 按规范表，短型 SE(S) 可缩短", Ask4Dist=True)
@param(T_FL=LENGTH, TooltipShort=u"翻边厚度", TooltipLong=u"翻边段轴向厚度 Tf (mm)")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管壁厚 t (mm)，0 表示实心建模")
def STUB_END_GBT12459(
    s,
    D=114.3,
    D_FL=162.0,
    L_SE=152.0,
    T_FL=6.0,
    OF=-1.0,
    ID=u"STUB_END_GBT12459",
    **kw
):
    u"""GB/T 12459 翻边短节 (Port 1 在 X=0 直管焊端，Port 2 在 X=L_SE 翻边密封面)。"""
    D = max(10.0, float(D))
    D_FL = max(D + 10.0, float(D_FL))
    L_SE = max(20.0, float(L_SE))
    T_FL = float(T_FL)
    if T_FL < 2.0:
        T_FL = 2.0
    if T_FL > L_SE * 0.5:
        T_FL = L_SE * 0.5

    OF = float(OF)
    if OF < 0.0:
        r_hole = (D / 2.0) - max(1.5, D * 0.05)
    else:
        r_hole = max(0.1, (D / 2.0) - OF)

    r_pipe = D / 2.0
    r_fl = D_FL / 2.0

    # 1. 直管段（含内孔）
    l_pipe = max(6.0, L_SE - T_FL)
    o_main = CYLINDER(s, R=r_pipe, H=l_pipe, O=r_hole).rotateY(90.0).translate((T_FL, 0.0, 0.0))

    # 2. 翻边段（外径放大，内孔与直管一致）
    o_fl = CYLINDER(s, R=r_fl, H=T_FL, O=r_hole).rotateY(90.0)
    o_main.uniteWith(o_fl)
    o_fl.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_SE, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_SE', (0.0, 0.0, 0.0), (L_SE, 0.0, 0.0))
