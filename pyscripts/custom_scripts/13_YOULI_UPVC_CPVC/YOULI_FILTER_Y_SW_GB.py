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

@activate(Group="Strainer", TooltipShort=u"上海佑利Y型过滤器", TooltipLong=u"上海佑利承插式Y型工业过滤器(PN16, CPVC/UPVC)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(D=LENGTH, TooltipShort=u"滤筒外径D", TooltipLong=u"Y型滤筒盖外径D(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"过滤器结构总长L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
@param(H=LENGTH, TooltipShort=u"滤筒垂高H", TooltipLong=u"管道中心至滤筒底垂高H(mm)")
@param(B=LENGTH, TooltipShort=u"滤筒斜偏B", TooltipLong=u"滤筒斜支管长度参考B(mm)")
def YOULI_FILTER_Y_SW_GB(s, DN_OD=20.0, D=46.0, L=205.0, LS=16.0, H=70.0, B=35.0, **kw):
    DN_OD = max(float(DN_OD), 12.0)
    D = max(float(D), DN_OD + 12.0)
    L = max(float(L), 80.0)
    LS = min(max(float(LS), 8.0), L * 0.35)
    H = max(float(H), D * 1.1)
    r_bell = max(DN_OD / 2.0 + max(DN_OD * 0.18, 4.0), 10.0)
    r_run = r_bell * 0.90
    r_cap = D / 2.0
    r_leg = r_cap * 0.84
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - 2.0, 3.0)
    leg_len = max(H * 1.32, D * 1.4)
    cap_h = max(leg_len * 0.22, 12.0)
    # Main horizontal barrel + raised socket bells
    o0 = CYLINDER(s, R=r_run, H=L, O=0.0).rotateY(90.0)
    for tx in [0.0, L - LS * 1.1]:
        bl = CYLINDER(s, R=r_bell, H=LS * 1.1, O=0.0).rotateY(90.0).translate((tx, 0.0, 0.0))
        o0.uniteWith(bl)
        bl.erase()
    # 45 deg strainer chamber leg
    leg = CYLINDER(s, R=r_leg, H=leg_len, O=0.0).rotateY(135.0).translate((L * 0.45, 0.0, 0.0))
    o0.uniteWith(leg)
    leg.erase()
    # Octagonal screw-on drain cap + bottom purge plug
    cap_w = r_cap * 1.88
    c1 = BOX(s, L=cap_w, W=cap_w, H=cap_h).rotateY(45.0)
    c2 = BOX(s, L=cap_w, W=cap_w, H=cap_h).rotateX(45.0).rotateY(45.0)
    c1.intersectWith(c2)
    c2.erase()
    d_cap = leg_len - cap_h * 0.35
    c1.translate((L * 0.45 + d_cap * 0.7071, 0.0, -d_cap * 0.7071))
    o0.uniteWith(c1)
    c1.erase()
    plug = CYLINDER(s, R=r_cap * 0.38, H=cap_h * 0.45, O=0.0).rotateY(135.0).translate((L * 0.45 + leg_len * 0.7071, 0.0, -leg_len * 0.7071))
    o0.uniteWith(plug)
    plug.erase()
    # Bore + sockets + strainer cavity
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    s1 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((-0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((L - LS, 0.0, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    il = CYLINDER(s, R=max(r_leg - 3.5, 4.0), H=leg_len * 0.80, O=0.0).rotateY(135.0).translate((L * 0.45, 0.0, 0.0))
    ib.uniteWith(il)
    il.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
