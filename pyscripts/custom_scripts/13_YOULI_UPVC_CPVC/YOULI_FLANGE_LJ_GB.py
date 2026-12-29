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

@activate(Group="Flange", TooltipShort=u"上海佑利活套法兰", TooltipLong=u"上海佑利CPVC/UPVC工业用活套法兰(PN16, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(D1=LENGTH, TooltipShort=u"法兰外径D1", TooltipLong=u"活套法兰盘外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"螺栓孔中心圆D2", TooltipLong=u"螺栓孔节圆直径D2(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"承插深度l(mm)")
@param(L=LENGTH, TooltipShort=u"法兰总长L", TooltipLong=u"活套法兰总长L(mm)")
@param(K=LENGTH, TooltipShort=u"活套片厚K", TooltipLong=u"活套法兰片厚度K(mm)")
@param(Z=LENGTH, TooltipShort=u"盘厚Z", TooltipLong=u"法兰密封端面厚度Z(mm)")
@param(N=INT, TooltipShort=u"螺栓孔数N", TooltipLong=u"法兰螺栓孔数量N")
@param(DH=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"螺栓孔直径d(mm)")
def YOULI_FLANGE_LJ_GB(s, DN_OD=20.0, D1=95.0, D2=65.0, LS=19.0, L=24.0, K=14.0, Z=15.5, N=4, DH=14.0, **kw):
    DN_OD = max(float(DN_OD), 10.0)
    D1 = max(float(D1), DN_OD + 20.0)
    D2 = max(min(float(D2), D1 - 8.0), DN_OD + 8.0)
    L = max(float(L), 14.0)
    K = min(max(float(K), 6.0), L * 0.7)
    LS = min(max(float(LS), 4.0), L * 0.92)
    N = max(int(round(float(N))), 4)
    DH = max(float(DH), 6.0)
    r_fl = D1 / 2.0
    r_stub = max((D2 - DH) / 2.0 - 1.5, DN_OD / 2.0 + 5.0)
    r_hub = max(DN_OD / 2.0 + max(DN_OD * 0.16, 3.5), 8.0)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_hub - r_sock) * 0.7, 1.5), 2.0)
    stub_t = max(min(L * 0.25, 6.0), 3.0)
    # Stub-end front sealing face + inner barrel
    o0 = CYLINDER(s, R=r_stub, H=stub_t, O=0.0).rotateY(90.0)
    hub = CYLINDER(s, R=r_hub, H=L, O=0.0).rotateY(90.0)
    o0.uniteWith(hub)
    hub.erase()
    # Loose backing flange ring positioned right behind stub-end collar
    ring = CYLINDER(s, R=r_fl, H=K, O=0.0).rotateY(90.0).translate((stub_t + 0.3, 0.0, 0.0))
    # Slight groove on front edge of loose ring for visual separation
    o0.uniteWith(ring)
    ring.erase()
    # Bolt holes
    r_bc = D2 / 2.0
    for i in range(N):
        ang = math.radians(360.0 * i / N + 45.0)
        bh = CYLINDER(s, R=DH / 2.0, H=K + 4.0, O=0.0).rotateY(90.0).translate((stub_t - 1.0, r_bc * math.cos(ang), r_bc * math.sin(ang)))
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
