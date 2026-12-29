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

@activate(Group="Cross", TooltipShort=u"上海佑利等径承插四通", TooltipLong=u"上海佑利CPVC/UPVC工业用等径承插四通(GB工业系列)", LengthUnit="mm", Ports="4", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"四通承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"中心到端面L", TooltipLong=u"四通中心至端面距离L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
def YOULI_CROSS_EQ_SW_GB(s, D=26.0, DN_OD=20.0, L=28.0, LS=16.0, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), D * 0.7)
    LS = min(max(float(LS), 2.0), L * 0.85)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_body = max(r_bell * 0.90, DN_OD / 2.0 + 1.0)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_bell - r_sock) * 0.7, 1.5), 1.0)
    l_bell = min(LS * 0.78, L * 0.62)
    o0 = CYLINDER(s, R=r_body, H=2.0 * L, O=0.0).rotateY(90.0).translate((-L, 0.0, 0.0))
    oy = CYLINDER(s, R=r_body, H=2.0 * L, O=0.0).rotateX(90.0).translate((0.0, L, 0.0))
    o0.uniteWith(oy)
    oy.erase()
    for tx in [-L, L - l_bell]:
        b = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).rotateY(90.0).translate((tx, 0.0, 0.0))
        o0.uniteWith(b)
        b.erase()
    for ty in [-L + l_bell, L]:
        b = CYLINDER(s, R=r_bell, H=l_bell, O=0.0).rotateX(90.0).translate((0.0, ty, 0.0))
        o0.uniteWith(b)
        b.erase()
    ib = CYLINDER(s, R=r_bore, H=2.0 * L + 2.0, O=0.0).rotateY(90.0).translate((-L - 1.0, 0.0, 0.0))
    iby = CYLINDER(s, R=r_bore, H=2.0 * L + 2.0, O=0.0).rotateX(90.0).translate((0.0, L + 1.0, 0.0))
    ib.uniteWith(iby)
    iby.erase()
    for tx in [-L - 0.5, L - LS]:
        sc = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((tx, 0.0, 0.0))
        ib.uniteWith(sc)
        sc.erase()
    for ty in [-L + LS, L + 0.5]:
        sc = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateX(90.0).translate((0.0, ty, 0.0))
        ib.uniteWith(sc)
        sc.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((-L, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, L, 0.0), (0.0, 1.0, 0.0))
    s.setPoint((0.0, -L, 0.0), (0.0, -1.0, 0.0))
