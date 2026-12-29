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

@activate(Group="Reducer", TooltipShort=u"上海佑利承插补芯", TooltipLong=u"上海佑利CPVC/UPVC承插异径补芯(GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"外插径D", TooltipLong=u"大端外插直径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"内承径dn", TooltipLong=u"小端内承插直径dn(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"补芯总长L(mm)")
@param(LS=LENGTH, TooltipShort=u"内承插深L1", TooltipLong=u"小端内承插深度L1(mm)")
def YOULI_BUSHING_SW_GB(s, D=25.0, DN_OD=20.0, L=18.5, LS=16.0, **kw):
    D = max(float(D), 6.0)
    DN_OD = min(max(float(DN_OD), 2.0), D - 2.0)
    L = max(float(L), 6.0)
    LS = min(max(float(LS), 2.0), L * 0.92)
    r_out = D / 2.0
    r_fl = r_out * 1.15
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - 1.5, 1.0)
    t_fl = max(L - LS, 2.5)
    # Spigot barrel
    o0 = CYLINDER(s, R=r_out, H=L, O=0.0).rotateY(90.0)
    # Octagonal wrench flange at front (L - t_fl -> L)
    nut_w = r_fl * 1.92
    nut = BOX(s, L=nut_w, W=nut_w, H=t_fl).translate((L - t_fl / 2.0, 0.0, 0.0))
    nut2 = BOX(s, L=nut_w, W=nut_w, H=t_fl).rotateX(45.0).translate((L - t_fl / 2.0, 0.0, 0.0))
    nut.intersectWith(nut2)
    nut2.erase()
    o0.uniteWith(nut)
    nut.erase()
    # Bore + inner socket
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    sk = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((L - LS, 0.0, 0.0))
    ib.uniteWith(sk)
    sk.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
