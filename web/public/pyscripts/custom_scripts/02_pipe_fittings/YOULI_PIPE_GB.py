# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
import math
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *

@activate(Group="Pipe", TooltipShort=u"上海佑利工业直管", TooltipLong=u"上海佑利CPVC/UPVC工业用直管(PN1.6, GB/T 18998 / GB/T 4219)", LengthUnit="mm", Ports="2", FirstPortEndtypes="PL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"管外径D", TooltipLong=u"管材公称外径D(mm)")
@param(T=LENGTH, TooltipShort=u"壁厚T", TooltipLong=u"管材壁厚T(mm)")
@param(L=LENGTH, TooltipShort=u"长度L", TooltipLong=u"直管长度L(mm)", Ask4Dist=True)
def YOULI_PIPE_GB(s, D=20.0, T=2.0, L=4000.0, **kw):
    D = max(float(D), 4.0)
    T = max(min(float(T), D * 0.45), 0.5)
    L = max(float(L), 10.0)
    r_out = D / 2.0
    r_in = max(r_out - T, 0.5)
    ch = min(T * 0.5, L * 0.05, 2.5)
    r_ch = max(r_out - ch * 0.6, r_in + 0.3)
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
