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

@activate(Group="Tee", TooltipShort=u"上海佑利等径承插三通", TooltipLong=u"上海佑利CPVC/UPVC工业用等径承插三通(GB工业系列)", LengthUnit="mm", Ports="3", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"三通承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"中心到端面L", TooltipLong=u"三通中心至端面距离L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
def YOULI_TEE_EQ_SW_GB(s, D=26.0, DN_OD=20.0, L=28.0, LS=16.0, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), D * 0.7)
    LS = min(max(float(LS), 2.0), L * 0.85)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_body = max(r_bell * 0.90, DN_OD / 2.0 + 1.0)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_bell - r_sock) * 0.7, 1.5), 1.0)
    l_bell = min(LS * 0.78, L * 0.62)
    lip_h = max(min(l_bell * 0.22, 3.5), 1.5)
    # Run barrel + branch barrel
    o0 = CYLINDER(s, R=r_body, H=2.0 * L, O=0.0).rotateY(90.0).translate((-L, 0.0, 0.0))
    ob = CYLINDER(s, R=r_body, H=L, O=0.0)
    o0.uniteWith(ob)
    ob.erase()
    # 3 raised socket bells + end lip rings
    for tx, rx, ry in [(-L, 0.0, 90.0), (L - l_bell, 0.0, 90.0)]:
        b = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).rotateY(ry).translate((tx, 0.0, 0.0))
        o0.uniteWith(b)
        b.erase()
    for tx in [-L, L - lip_h]:
        c = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).rotateY(90.0).translate((tx, 0.0, 0.0))
        o0.uniteWith(c)
        c.erase()
    b3 = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).translate((0.0, 0.0, L - l_bell))
    o0.uniteWith(b3)
    b3.erase()
    c3 = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).translate((0.0, 0.0, L - lip_h))
    o0.uniteWith(c3)
    c3.erase()
    # Inner bore & sockets
    ib = CYLINDER(s, R=r_bore, H=2.0 * L + 2.0, O=0.0).rotateY(90.0).translate((-L - 1.0, 0.0, 0.0))
    ibb = CYLINDER(s, R=r_bore, H=L + 1.0, O=0.0)
    ib.uniteWith(ibb)
    ibb.erase()
    s1 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((-L - 0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((L - LS, 0.0, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    s3 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).translate((0.0, 0.0, L - LS))
    ib.uniteWith(s3)
    s3.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((-L, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, L), (0.0, 0.0, 1.0))
