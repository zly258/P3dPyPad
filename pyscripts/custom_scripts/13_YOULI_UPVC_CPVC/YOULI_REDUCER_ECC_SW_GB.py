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

@activate(Group="Reducer", TooltipShort=u"上海佑利偏心大小头", TooltipLong=u"上海佑利CPVC/UPVC偏心承插大小头(底平对齐, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D1=LENGTH, TooltipShort=u"大端外径D1", TooltipLong=u"大端承口外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"小端外径D2", TooltipLong=u"小端承口外径D2(mm)")
@param(DN1_OD=LENGTH, TooltipShort=u"大端插径dn1", TooltipLong=u"大端匹配管外径dn1(mm)")
@param(DN2_OD=LENGTH, TooltipShort=u"小端插径dn2", TooltipLong=u"小端匹配管外径dn2(mm)")
@param(LS1=LENGTH, TooltipShort=u"大端承插深l1", TooltipLong=u"大端承插深度l1(mm)")
@param(LS2=LENGTH, TooltipShort=u"小端承插深l2", TooltipLong=u"小端承插深度l2(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"偏心大小头总长L(mm)")
def YOULI_REDUCER_ECC_SW_GB(s, D1=40.0, D2=26.0, DN1_OD=32.0, DN2_OD=20.0, LS1=22.0, LS2=16.0, L=54.0, **kw):
    D1, D2 = max(float(D1), 4.0), max(float(D2), 4.0)
    DN1_OD, DN2_OD = max(float(DN1_OD), 2.0), max(float(DN2_OD), 2.0)
    L = max(float(L), 10.0)
    LS1, LS2 = min(float(LS1), L * 0.45), min(float(LS2), L * 0.45)
    r1, r2 = max(D1 / 2.0, DN1_OD / 2.0 + 1.2), max(D2 / 2.0, DN2_OD / 2.0 + 1.2)
    r1_c, r2_c = r1 * 0.94, r2 * 0.94
    rb1 = max(DN1_OD / 2.0 - max((r1 - DN1_OD / 2.0) * 0.7, 1.5), 1.0)
    rb2 = max(DN2_OD / 2.0 - max((r2 - DN2_OD / 2.0) * 0.7, 1.5), 1.0)
    ecc = max(r1 - r2, 0.0)
    l_cone = max(L - LS1 - LS2, 2.0)
    o0 = CYLINDER(s, R=r1, H=LS1 + 0.2, O=0.0).rotateY(90.0)
    oc = CONE(s, R1=r1_c, R2=r2_c, H=l_cone, E=ecc).rotateY(90.0).translate((LS1, 0.0, 0.0))
    o0.uniteWith(oc)
    oc.erase()
    o2 = CYLINDER(s, R=r2, H=LS2 + 0.2, O=0.0).rotateY(90.0).translate((L - LS2 - 0.2, 0.0, -ecc))
    o0.uniteWith(o2)
    o2.erase()
    ib = CYLINDER(s, R=DN1_OD / 2.0, H=LS1 + 0.5, O=0.0).rotateY(90.0).translate((-0.5, 0.0, 0.0))
    ic = CONE(s, R1=rb1, R2=rb2, H=l_cone + 0.4, E=ecc).rotateY(90.0).translate((LS1 - 0.2, 0.0, 0.0))
    ib.uniteWith(ic)
    ic.erase()
    ib2 = CYLINDER(s, R=DN2_OD / 2.0, H=LS2 + 0.5, O=0.0).rotateY(90.0).translate((L - LS2, 0.0, -ecc))
    ib.uniteWith(ib2)
    ib2.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, -ecc), (1.0, 0.0, 0.0))
