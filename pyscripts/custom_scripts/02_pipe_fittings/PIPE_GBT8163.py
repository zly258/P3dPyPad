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
    TooltipShort=u"无缝钢管 (GB/T 8163)",
    TooltipLong=u"GB/T 8163-2018 输送流体用无缝钢管 (20# 碳钢, 常用系列I, DN15~DN600)",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="BV",
)
@group("MainDimensions", TooltipLong=u"无缝钢管主几何尺寸")
@param(D=LENGTH, TooltipShort=u"管外径D", TooltipLong=u"钢管公称外径 D (mm)")
@param(T=LENGTH, TooltipShort=u"壁厚T", TooltipLong=u"钢管壁厚 T (mm)")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"直管长度 L (mm)", Ask4Dist=True)
def PIPE_GBT8163(s, D=114.3, T=6.0, L=6000.0, **kw):
    u"""GB/T 8163-2018 输送流体用无缝钢管，带两端对焊坡口与贯通内孔。"""
    D = max(float(D), 10.0)
    T = max(min(float(T), D * 0.40), 1.0)
    L = max(float(L), 20.0)
    r_out = D / 2.0
    r_in = max(r_out - T, 1.0)
    ch = min(T * 0.45, L * 0.05, 3.0)
    r_ch = max(r_out - ch * 0.65, r_in + 0.4)

    o0 = CONE(s, R1=r_ch, R2=r_out, H=ch).rotateY(90.0)
    om = CYLINDER(s, R=r_out, H=max(L - 2.0 * ch, 1.0), O=0.0).rotateY(90.0).translate((ch, 0.0, 0.0))
    o0.uniteWith(om)
    om.erase()
    o2 = CONE(s, R1=r_out, R2=r_ch, H=ch).rotateY(90.0).translate((L - ch, 0.0, 0.0))
    o0.uniteWith(o2)
    o2.erase()

    ib = CYLINDER(s, R=r_in, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.subtractFrom(ib)
    ib.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
