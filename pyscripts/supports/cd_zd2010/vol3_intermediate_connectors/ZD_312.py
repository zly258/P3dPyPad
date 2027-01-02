# -*- coding: utf-8 -*-
# CD-ZD2010 312 球锥垫圈：下部圆柱承压座 + 上部球锥台面 + 中心通孔
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Support", TooltipShort="312球锥垫圈", TooltipLong="CD-ZD2010 312 球锥垫圈", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D_out=LENGTH, TooltipShort="外径", TooltipLong="垫圈外径 d", Ask4Dist=True)
@param(d_in=LENGTH, TooltipShort="内径", TooltipLong="垫圈内孔径 D")
@param(H=LENGTH, TooltipShort="总高", TooltipLong="垫圈总高度 H")
def ZD_312(s, D_out=30.0, d_in=17.0, H=8.0, ID=u"ZD_312", **kw):
    D_out = float(D_out); d_in = float(d_in); H = float(H)
    if d_in < 6.0: d_in = 13.0
    if D_out <= d_in + 4.0: D_out = d_in * 1.75
    if H < 3.0: H = 7.0

    r_out = D_out * 0.5
    r_in = d_in * 0.5
    h_base = H * 0.62
    h_cone = H - h_base
    r_top = max(r_in + (r_out - r_in) * 0.48, r_out * 0.72)

    o1 = CYLINDER(s, R=r_out, H=h_base, O=0.0)
    o_cone = CONE(s, R1=r_out, R2=r_top, H=h_cone, E=0.0).translate((0.0, 0.0, h_base))
    o1.uniteWith(o_cone); o_cone.erase()

    o_bore = CYLINDER(s, R=r_in, H=H + 6.0, O=0.0).translate((0.0, 0.0, -3.0))
    o1.subtractFrom(o_bore); o_bore.erase()

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, H))
