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
    TooltipShort=u"SHXI-LOK 仪表不锈钢导管",
    TooltipLong=u"SHXI-LOK 双卡套接头配套 316L 仪表无缝导管 (OD3~OD25.4)",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="PL",
)
@group("MainDimensions", TooltipLong=u"仪表导管主几何尺寸")
@param(D=LENGTH, TooltipShort=u"管外径D", TooltipLong=u"仪表导管外径 D (mm)")
@param(T=LENGTH, TooltipShort=u"壁厚T", TooltipLong=u"仪表导管壁厚 T (mm)")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"导管长度 L (mm)", Ask4Dist=True)
def SHXI_TUBE(s, D=12.0, T=1.5, L=6000.0, **kw):
    u"""SHXI-LOK 仪表无缝不锈钢导管。"""
    D = max(float(D), 2.0)
    T = max(min(float(T), D * 0.40), 0.5)
    L = max(float(L), 10.0)
    r_out = D / 2.0
    r_in = max(r_out - T, 0.3)
    o0 = CYLINDER(s, R=r_out, H=L, O=0.0).rotateY(90.0)
    ib = CYLINDER(s, R=r_in, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.subtractFrom(ib)
    ib.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
