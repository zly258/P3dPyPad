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

@activate(Group="Coupling", TooltipShort=u"上海佑利承插直通", TooltipLong=u"上海佑利CPVC/UPVC工业用承插直通管箍(GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"管件承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"直通总长L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
def YOULI_COUPLING_SW_GB(s, D=26.0, DN_OD=20.0, L=35.0, LS=16.0, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), 10.0)
    LS = min(max(float(LS), 2.0), L * 0.48)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_waist = max(r_bell * 0.94, DN_OD / 2.0 + 1.0)
    r_rib = r_bell * 1.03
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_bell - r_sock) * 0.7, 1.5), 1.0)
    ch = min(r_bell * 0.08, 2.0)
    l_bell = max(LS * 0.72, 3.0)
    l_mid = max(L - 2.0 * l_bell, 2.0)
    # Left bell + waist + right bell + center stop ring
    o0 = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).rotateY(90.0)
    om = CYLINDER(s, R=r_waist, H=l_mid + 1.0, O=0.0).rotateY(90.0).translate((l_bell - 0.5, 0.0, 0.0))
    o0.uniteWith(om)
    om.erase()
    or_b = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).rotateY(90.0).translate((L - l_bell, 0.0, 0.0))
    o0.uniteWith(or_b)
    or_b.erase()
    ring_w = max(min(L * 0.10, 4.0), 1.8)
    oring = CYLINDER(s, R=r_rib, H=ring_w, O=0.0).rotateY(90.0).translate((L / 2.0 - ring_w / 2.0, 0.0, 0.0))
    o0.uniteWith(oring)
    oring.erase()
    # Chamfered collars at bell ends
    c1 = CONE(s, R1=r_bell * 0.96, R2=r_bell, H=ch).rotateY(90.0)
    o0.uniteWith(c1)
    c1.erase()
    # Inner bore + both sockets
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    s1 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((-0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((L - LS, 0.0, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
