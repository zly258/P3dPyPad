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

@activate(Group="Valve", TooltipShort=u"上海佑利双由令止回阀", TooltipLong=u"上海佑利H62X-10S承插双由令止回阀(PN10, CPVC/UPVC)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(D=LENGTH, TooltipShort=u"锁母外径D", TooltipLong=u"止回阀锁紧螺母外径D(mm)")
@param(L=LENGTH, TooltipShort=u"结构长度L", TooltipLong=u"止回阀总长L(mm)")
@param(L1=LENGTH, TooltipShort=u"左承插深L1", TooltipLong=u"左侧承插深度L1(mm)")
@param(L2=LENGTH, TooltipShort=u"右承插深L2", TooltipLong=u"右侧承插深度L2(mm)")
def YOULI_VALVE_CHECK_H62X_10S(s, DN_OD=20.0, D=54.0, L=91.0, L1=23.0, L2=23.0, **kw):
    DN_OD = max(float(DN_OD), 12.0)
    D = max(float(D), DN_OD + 14.0)
    L = max(float(L), 50.0)
    L1, L2 = min(float(L1), L * 0.36), min(float(L2), L * 0.36)
    r_nut = D / 2.0
    r_body = r_nut * 0.88
    r_tail = max(DN_OD / 2.0 + max(DN_OD * 0.16, 3.5), r_nut * 0.52)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - 2.0, 3.0)
    body_l = L * 0.36
    nut_l = L * 0.16
    o0 = CYLINDER(s, R=r_body, H=body_l, O=0.0).rotateY(90.0).translate((L / 2.0 - body_l / 2.0, 0.0, 0.0))
    # Central directional band collar
    band = CYLINDER(s, R=r_body * 1.06, H=max(body_l * 0.22, 4.0), O=0.0).rotateY(90.0).translate((L / 2.0 - max(body_l * 0.11, 2.0), 0.0, 0.0))
    o0.uniteWith(band)
    band.erase()
    # Two octagonal union nuts
    nut_w = r_nut * 1.88
    for nx in [L / 2.0 - body_l / 2.0 - nut_l * 0.42, L / 2.0 + body_l / 2.0 + nut_l * 0.42]:
        n1 = BOX(s, L=nut_w, W=nut_w, H=nut_l).translate((nx, 0.0, 0.0))
        n2 = BOX(s, L=nut_w, W=nut_w, H=nut_l).rotateX(45.0).translate((nx, 0.0, 0.0))
        n1.intersectWith(n2)
        n2.erase()
        o0.uniteWith(n1)
        n1.erase()
    # Left & right socket tails
    t1 = CYLINDER(s, R=r_tail, H=L / 2.0 - body_l / 2.0 + 2.0, O=0.0).rotateY(90.0)
    o0.uniteWith(t1)
    t1.erase()
    t2 = CYLINDER(s, R=r_tail, H=L / 2.0 - body_l / 2.0 + 2.0, O=0.0).rotateY(90.0).translate((L / 2.0 + body_l / 2.0 - 2.0, 0.0, 0.0))
    o0.uniteWith(t2)
    t2.erase()
    # Bore + sockets
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    s1 = CYLINDER(s, R=r_sock, H=L1 + 0.5, O=0.0).rotateY(90.0).translate((-0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=L2 + 0.5, O=0.0).rotateY(90.0).translate((L - L2, 0.0, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
