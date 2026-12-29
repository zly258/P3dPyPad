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

@activate(Group="Valve", TooltipShort=u"上海佑利手柄蝶阀", TooltipLong=u"上海佑利D71X-10S手柄式对夹工业蝶阀(PN10, CPVC/UPVC)", LengthUnit="mm", Ports="2", FirstPortEndtypes="WF")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D1=LENGTH, TooltipShort=u"公称通径D1", TooltipLong=u"蝶阀公称通径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"螺栓节圆D2", TooltipLong=u"对夹定位螺栓节圆直径D2(mm)")
@param(D3=LENGTH, TooltipShort=u"阀体外径D3", TooltipLong=u"蝶阀阀体外径D3(mm)")
@param(H=LENGTH, TooltipShort=u"总高H", TooltipLong=u"蝶阀底部到手柄顶总高H(mm)")
@param(H1=LENGTH, TooltipShort=u"中心到手柄高H1", TooltipLong=u"管道中心至手柄顶部高度H1(mm)")
@param(H2=LENGTH, TooltipShort=u"中心到阀底H2", TooltipLong=u"管道中心至阀体底部距离H2(mm)")
@param(K=LENGTH, TooltipShort=u"手柄长度K", TooltipLong=u"操作手柄长度K(mm)")
@param(L=LENGTH, TooltipShort=u"结构长度L", TooltipLong=u"对夹蝶阀面距厚度L(mm)")
def YOULI_VALVE_BF_D71X_10S(s, D1=50.0, D2=125.0, D3=165.0, H=243.0, H1=161.0, H2=115.0, K=193.0, L=43.0, **kw):
    D1 = max(float(D1), 32.0)
    D2 = max(float(D2), D1 + 30.0)
    D3 = max(float(D3), D2 + 20.0)
    H1 = max(float(H1), D3 * 0.65)
    K = max(float(K), 90.0)
    L = max(float(L), 28.0)
    r_in = D1 / 2.0
    r_body = min(D2 / 2.0 - 6.0, D3 / 2.0 * 0.78)
    r_body = max(r_body, r_in + 12.0)
    r_bc = D2 / 2.0
    r_ear = max((D3 - D2) / 2.0, 12.0)
    r_bolt = max(r_ear * 0.45, 7.0)
    # Main wafer ring body + stepped sealing seat rim
    o0 = CYLINDER(s, R=r_body, H=L, O=0.0).rotateY(90.0)
    rim = CYLINDER(s, R=r_in + (r_body - r_in) * 0.55, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.uniteWith(rim)
    rim.erase()
    # 4 alignment ear lugs at +/-45 deg & +/-135 deg
    for deg in (45.0, 135.0, 225.0, 315.0):
        ang = math.radians(deg)
        ey, ez = r_bc * math.cos(ang), r_bc * math.sin(ang)
        ear = CYLINDER(s, R=r_ear, H=L * 0.84, O=0.0).rotateY(90.0).translate((L * 0.08, ey, ez))
        # Bridge connecting ear to body
        br = BOX(s, L=r_ear * 1.4, W=r_ear * 1.4, H=L * 0.80).rotateX(deg).translate((L / 2.0, (r_body + r_bc) * 0.48 * math.cos(ang), (r_body + r_bc) * 0.48 * math.sin(ang)))
        o0.uniteWith(ear)
        ear.erase()
        o0.uniteWith(br)
        br.erase()
    # Subtract bore and 4 ear bolt holes
    bore = CYLINDER(s, R=r_in, H=L + 6.0, O=0.0).rotateY(90.0).translate((-3.0, 0.0, 0.0))
    o0.subtractFrom(bore)
    bore.erase()
    for deg in (45.0, 135.0, 225.0, 315.0):
        ang = math.radians(deg)
        bh = CYLINDER(s, R=r_bolt, H=L + 4.0, O=0.0).rotateY(90.0).translate((-2.0, r_bc * math.cos(ang), r_bc * math.sin(ang)))
        o0.subtractFrom(bh)
        bh.erase()
    # Internal butterfly disc (slightly open 20 deg) + vertical stem pin
    disc_t = max(L * 0.18, 6.0)
    disc = CYLINDER(s, R=r_in * 0.96, H=disc_t, O=0.0).rotateY(90.0).translate((-disc_t / 2.0, 0.0, 0.0)).rotateZ(20.0).translate((L / 2.0, 0.0, 0.0))
    o0.uniteWith(disc)
    disc.erase()
    # Upper neck column + notched throttling sector index plate
    neck_r = max(L * 0.36, 14.0)
    plate_z = H1 - 24.0
    neck = CYLINDER(s, R=neck_r, H=max(plate_z - r_body * 0.7, 20.0), O=0.0).translate((L / 2.0, 0.0, r_body * 0.7))
    o0.uniteWith(neck)
    neck.erase()
    plate = CYLINDER(s, R=neck_r * 1.9, H=6.0, O=0.0).translate((L / 2.0, 0.0, plate_z))
    o0.uniteWith(plate)
    plate.erase()
    # Lever hub + contoured lever handle + lower squeeze trigger
    hub = CYLINDER(s, R=neck_r * 0.85, H=22.0, O=0.0).translate((L / 2.0, 0.0, plate_z + 4.0))
    o0.uniteWith(hub)
    hub.erase()
    lever = BOX(s, L=K, W=13.0, H=max(neck_r * 1.05, 16.0)).translate((L / 2.0, K * 0.42, H1 - 8.0))
    o0.uniteWith(lever)
    lever.erase()
    trig = BOX(s, L=K * 0.55, W=6.0, H=max(neck_r * 0.65, 10.0)).translate((L / 2.0, K * 0.52, H1 - 22.0))
    o0.uniteWith(trig)
    trig.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
