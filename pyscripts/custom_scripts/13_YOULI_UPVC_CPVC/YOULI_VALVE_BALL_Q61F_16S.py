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
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Valve", TooltipShort=u"上海佑利双由令球阀", TooltipLong=u"上海佑利Q61F-16S承插双由令工业球阀(PN16, CPVC/UPVC)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"结构长度L", TooltipLong=u"球阀总长度L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
@param(A=LENGTH, TooltipShort=u"手柄长度A", TooltipLong=u"球阀操作手柄全长A(mm)")
@param(H=LENGTH, TooltipShort=u"中心到手柄顶H", TooltipLong=u"管道中心到手柄顶部高度H(mm)")
@param(D=LENGTH, TooltipShort=u"锁母外径D", TooltipLong=u"双由令锁紧螺母外径D(mm)")
def YOULI_VALVE_BALL_Q61F_16S(s, DN_OD=20.0, L=151.0, LS=22.5, A=81.0, H=68.0, D=76.0, **kw):
    DN_OD = max(float(DN_OD), 12.0)
    L = max(float(L), 60.0)
    LS = min(max(float(LS), 10.0), L * 0.35)
    A = max(float(A), 40.0)
    H = max(float(H), D * 0.65)
    D = max(float(D), DN_OD + 16.0)
    r_nut = D / 2.0
    r_body = r_nut * 0.90
    r_tail = max(DN_OD / 2.0 + max(DN_OD * 0.16, 3.5), r_nut * 0.48)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - 2.0, 3.0)
    body_l = L * 0.34
    nut_l = L * 0.15
    # Central valve body barrel + spherical center bulge + bottom mounting pad
    o0 = CYLINDER(s, R=r_body, H=body_l, O=0.0).rotateY(90.0).translate((L / 2.0 - body_l / 2.0, 0.0, 0.0))
    bulge = SPHERE(s, R=r_body * 1.03).translate((L / 2.0, 0.0, 0.0))
    o0.uniteWith(bulge)
    bulge.erase()
    pad_w = r_body * 1.15
    pad = BOX(s, L=pad_w, W=pad_w * 0.6, H=body_l * 0.72).translate((L / 2.0, 0.0, -r_body * 0.78))
    o0.uniteWith(pad)
    pad.erase()
    # Two octagonal union locknuts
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
    # Top stem neck + collar + ergonomic T-winged plastic handle
    stem_r = max(r_body * 0.30, 6.0)
    h_bar = max(H * 0.17, 10.0)
    stem_top = max(H - h_bar * 0.65, r_body + 6.0)
    stem = CYLINDER(s, R=stem_r, H=stem_top, O=0.0).translate((L / 2.0, 0.0, 0.0))
    o0.uniteWith(stem)
    stem.erase()
    hub_cap = CYLINDER(s, R=stem_r * 1.45, H=h_bar, O=0.0).translate((L / 2.0, 0.0, H - h_bar))
    o0.uniteWith(hub_cap)
    hub_cap.erase()
    # Main lever bar + ergonomic end grip wings
    bar_w = max(stem_r * 1.1, 8.0)
    hbar = BOX(s, L=bar_w, W=h_bar * 0.72, H=A).translate((L / 2.0, 0.0, H - h_bar * 0.45))
    o0.uniteWith(hbar)
    hbar.erase()
    wing_l = A * 0.24
    for wx in [L / 2.0 - A / 2.0 + wing_l / 2.0, L / 2.0 + A / 2.0 - wing_l / 2.0]:
        wg = BOX(s, L=bar_w * 1.35, W=h_bar * 0.95, H=wing_l).translate((wx, 0.0, H - h_bar * 0.48))
        o0.uniteWith(wg)
        wg.erase()
    # Bore + sockets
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
