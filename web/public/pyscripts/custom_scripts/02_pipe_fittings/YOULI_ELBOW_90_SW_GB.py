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

@activate(Group="Elbow", TooltipShort=u"上海佑利90度承插弯头", TooltipLong=u"上海佑利CPVC/UPVC工业用90度承插弯头(GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"弯头承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"中心到端面L", TooltipLong=u"弯头中心至端面距离L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
def YOULI_ELBOW_90_SW_GB(s, D=26.0, DN_OD=20.0, L=28.0, LS=16.0, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), D * 0.7)
    LS = min(max(float(LS), 2.0), L * 0.85)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_body = max(r_bell * 0.90, DN_OD / 2.0 + 1.0)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_bell - r_sock) * 0.7, 1.5), 1.0)
    l_bell = min(LS * 0.85, max(L - r_body * 0.65, 3.0))
    r_bend = max(L - l_bell, r_body + 0.5)
    # Curved bend body
    o0 = ARC3D(s, D=r_body, R=r_bend, A=90.0).translate((-r_bend, -r_bend, 0.0))
    # Socket bell 1 along -X at (-L -> -r_bend)
    b1 = CYLINDER(s, R=r_bell, H=l_bell + 0.6, O=0.0).rotateY(90.0).translate((-L, 0.0, 0.0))
    o0.uniteWith(b1)
    b1.erase()
    # Socket bell 2 along -Y at (-L -> -r_bend)
    b2 = CYLINDER(s, R=r_bell, H=l_bell + 0.6, O=0.0).rotateX(-90.0).translate((0.0, -L, 0.0))
    o0.uniteWith(b2)
    b2.erase()
    # End lip reinforcement collars
    lip_h = max(min(l_bell * 0.22, 3.5), 1.5)
    c1 = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).rotateY(90.0).translate((-L, 0.0, 0.0))
    o0.uniteWith(c1)
    c1.erase()
    c2 = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).rotateX(-90.0).translate((0.0, -L, 0.0))
    o0.uniteWith(c2)
    c2.erase()
    # Inner bore + sockets
    ib = ARC3D(s, D=r_bore, R=r_bend, A=90.0).translate((-r_bend, -r_bend, 0.0))
    s1 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((-L - 0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateX(-90.0).translate((0.0, -L - 0.5, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    o0.subtractFrom(ib)
    ib.erase()
    s.setPoint((-L, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, -L, 0.0), (0.0, -1.0, 0.0))
