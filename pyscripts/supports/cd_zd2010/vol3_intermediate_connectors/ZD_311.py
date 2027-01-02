# -*- coding: utf-8 -*-
# CD-ZD2010 311 平垫圈（GB/T 97.1）：标准圆环垫片
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Support", TooltipShort="311平垫圈", TooltipLong="CD-ZD2010 311 平垫圈", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D_out=LENGTH, TooltipShort="外径", TooltipLong="垫圈外径 d", Ask4Dist=True)
@param(d_in=LENGTH, TooltipShort="内径", TooltipLong="垫圈内孔径 D")
@param(T=LENGTH, TooltipShort="厚度", TooltipLong="垫圈厚度 h")
def ZD_311(s, D_out=30.0, d_in=17.5, T=3.0, ID=u"ZD_311", **kw):
    D_out = float(D_out); d_in = float(d_in); T = float(T)
    if d_in < 6.0: d_in = 13.5
    if D_out <= d_in + 2.0: D_out = d_in * 1.7
    if T < 1.0: T = 2.5

    o1 = CYLINDER(s, R=D_out * 0.5, H=T, O=0.0)
    o_bore = CYLINDER(s, R=d_in * 0.5, H=T + 4.0, O=0.0).translate((0.0, 0.0, -2.0))
    o1.subtractFrom(o_bore); o_bore.erase()

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('T', (0.0, 0.0, 0.0), (0.0, 0.0, T))
