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

@activate(Group="Flange", TooltipShort=u"上海佑利一体法兰", TooltipLong=u"上海佑利CPVC/UPVC工业用承插一体法兰(PN16, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(D1=LENGTH, TooltipShort=u"法兰外径D1", TooltipLong=u"法兰盘外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"螺栓孔中心圆D2", TooltipLong=u"螺栓孔节圆直径D2(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"承插深度l(mm)")
@param(L=LENGTH, TooltipShort=u"法兰总长L", TooltipLong=u"一体法兰总长L(mm)")
@param(Z=LENGTH, TooltipShort=u"法兰厚度Z", TooltipLong=u"法兰盘厚度Z(mm)")
@param(N=INT, TooltipShort=u"螺栓孔数N", TooltipLong=u"法兰螺栓孔数量N")
@param(DH=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"螺栓孔直径d(mm)")
def YOULI_FLANGE_INT_GB(s, DN_OD=20.0, D1=95.0, D2=65.0, LS=23.5, L=31.0, Z=16.0, N=4, DH=14.0, **kw):
    DN_OD = max(float(DN_OD), 10.0)
    D1 = max(float(D1), DN_OD + 20.0)
    D2 = max(min(float(D2), D1 - 8.0), DN_OD + 8.0)
    L = max(float(L), 14.0)
    Z = min(max(float(Z), 6.0), L * 0.72)
    LS = min(max(float(LS), 4.0), L * 0.92)
    N = max(int(round(float(N))), 4)
    DH = max(float(DH), 6.0)
    r_fl = D1 / 2.0
    r_rf = max((D2 - DH) / 2.0 - 2.0, DN_OD / 2.0 + 4.0)
    r_hub = max(DN_OD / 2.0 + max(DN_OD * 0.16, 3.5), 8.0)
    r_neck = min(r_hub * 1.28, (D2 - DH) / 2.0 - 1.5)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_hub - r_sock) * 0.7, 1.5), 2.0)
    rf_h = min(2.5, Z * 0.16)
    # Raised sealing face + main flange disc
    o0 = CYLINDER(s, R=r_rf, H=rf_h + 0.5, O=0.0).rotateY(90.0)
    disc = CYLINDER(s, R=r_fl, H=Z - rf_h, O=0.0).rotateY(90.0).translate((rf_h, 0.0, 0.0))
    o0.uniteWith(disc)
    disc.erase()
    # Tapered conical neck + cylindrical socket hub
    neck_l = max((L - Z) * 0.45, 2.0)
    neck = CONE(s, R1=r_neck, R2=r_hub, H=neck_l).rotateY(90.0).translate((Z - 0.2, 0.0, 0.0))
    o0.uniteWith(neck)
    neck.erase()
    hub = CYLINDER(s, R=r_hub, H=max(L - Z, 2.0), O=0.0).rotateY(90.0).translate((Z, 0.0, 0.0))
    o0.uniteWith(hub)
    hub.erase()
    # Reinforcing radial gusset ribs between bolt holes
    rib_len = max(r_fl * 0.72 - r_hub, 2.0)
    rib_h = max(L - Z - 2.0, 2.0)
    rib_t = max(min(Z * 0.22, 4.0), 2.0)
    if rib_len > 2.5 and rib_h > 2.5:
        for i in range(N):
            ang_deg = 360.0 * (i + 0.5) / N + 45.0
            ang = math.radians(ang_deg)
            rm = r_hub + rib_len * 0.45
            rib = BOX(s, L=rib_len, W=rib_t, H=rib_h).rotateX(ang_deg).translate((Z + rib_h * 0.48, rm * math.cos(ang), rm * math.sin(ang)))
            o0.uniteWith(rib)
            rib.erase()
    # Bolt holes
    r_bc = D2 / 2.0
    for i in range(N):
        ang = math.radians(360.0 * i / N + 45.0)
        bh = CYLINDER(s, R=DH / 2.0, H=Z + 4.0, O=0.0).rotateY(90.0).translate((-1.0, r_bc * math.cos(ang), r_bc * math.sin(ang)))
        o0.subtractFrom(bh)
        bh.erase()
    # Bore + socket
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    sk = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((L - LS, 0.0, 0.0))
    ib.uniteWith(sk)
    sk.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
