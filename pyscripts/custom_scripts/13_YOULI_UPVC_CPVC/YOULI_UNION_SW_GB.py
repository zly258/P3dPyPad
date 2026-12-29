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

@activate(Group="Coupling", TooltipShort=u"上海佑利承插活接", TooltipLong=u"上海佑利CPVC/UPVC工业用承插活接由令(GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"锁母外径D", TooltipLong=u"活接锁紧螺母外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L1=LENGTH, TooltipShort=u"左承插深L1", TooltipLong=u"左侧承插深度L1(mm)")
@param(L2=LENGTH, TooltipShort=u"右承插深L2", TooltipLong=u"右侧承插深度L2(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"活接总长L(mm)")
def YOULI_UNION_SW_GB(s, D=45.0, DN_OD=20.0, L1=19.5, L2=18.5, L=48.0, **kw):
    D = max(float(D), 10.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), 16.0)
    L1, L2 = min(float(L1), L * 0.44), min(float(L2), L * 0.44)
    r_nut = max(D / 2.0, DN_OD / 2.0 + 4.0)
    r_hub = max(DN_OD / 2.0 + max(DN_OD * 0.16, 3.0), r_nut * 0.68)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_hub - r_sock) * 0.7, 1.5), 1.0)
    nut_len = max(L * 0.38, 10.0)
    # Left & right socket tails
    o0 = CYLINDER(s, R=r_hub, H=L, O=0.0).rotateY(90.0)
    # Retaining shoulder rings
    for sx in [L / 2.0 - nut_len / 2.0 - 2.5, L / 2.0 + nut_len / 2.0]:
        sh = CYLINDER(s, R=r_hub * 1.08, H=2.5, O=0.0).rotateY(90.0).translate((sx, 0.0, 0.0))
        o0.uniteWith(sh)
        sh.erase()
    # Octagonal central union locknut + 8 grip ribs
    nut_w = r_nut * 1.88
    nut = BOX(s, L=nut_w, W=nut_w, H=nut_len).translate((L / 2.0, 0.0, 0.0))
    nut2 = BOX(s, L=nut_w, W=nut_w, H=nut_len).rotateX(45.0).translate((L / 2.0, 0.0, 0.0))
    nut.intersectWith(nut2)
    nut2.erase()
    o0.uniteWith(nut)
    nut.erase()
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
