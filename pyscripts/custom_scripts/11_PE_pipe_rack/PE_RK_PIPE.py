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
    TooltipShort=u"PE管骨架复合直管",
    TooltipLong=u"钢丝网骨架/电熔PE管骨架复合直管 (DN50~DN600)",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="BV",
)
@group("MainDimensions", TooltipLong=u"PE复合直管主几何尺寸")
@param(D=LENGTH, TooltipShort=u"管外径D", TooltipLong=u"PE复合管外径 D (mm)")
@param(T=LENGTH, TooltipShort=u"壁厚T", TooltipLong=u"PE复合管壁厚 T (mm)")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"直管长度 L (mm)", Ask4Dist=True)
def PE_RK_PIPE(s, D=112.0, T=8.0, L=6000.0, **kw):
    u"""PE管骨架复合直管。"""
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
