# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *


@activate(
    Group="Pipe",
    TooltipShort=u"玻璃钢直管 (HG/T 21633)",
    TooltipLong=u"HG/T 21633 纤维缠绕玻璃钢工业直管 (DN25~DN4000)",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="BV",
)
@group("MainDimensions", TooltipLong=u"玻璃钢直管主几何尺寸")
@param(D=LENGTH, TooltipShort=u"管外径D", TooltipLong=u"玻璃钢管外径 D (mm)")
@param(T=LENGTH, TooltipShort=u"壁厚T", TooltipLong=u"玻璃钢管壁厚 T (mm)")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"直管长度 L (mm)", Ask4Dist=True)
def FRP_PIPE_HGT21633(s, D=100.0, T=6.0, L=6000.0, **kw):
    u"""HG/T 21633 玻璃钢直管。"""
    D = max(float(D), 10.0)
    T = max(min(float(T), D * 0.35), 2.0)
    L = max(float(L), 20.0)
    r_out = D / 2.0
    r_in = max(r_out - T, 1.0)
    o0 = CYLINDER(s, R=r_out, H=L, O=0.0).rotateY(90.0)
    ib = CYLINDER(s, R=r_in, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.subtractFrom(ib)
    ib.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
