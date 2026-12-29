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

@activate(Group="Flange", TooltipShort=u"上海佑利盲法兰", TooltipLong=u"上海佑利CPVC/UPVC工业用盲法兰盲板(PN16, GB工业系列)", LengthUnit="mm", Ports="1", FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D1=LENGTH, TooltipShort=u"法兰外径D1", TooltipLong=u"盲法兰外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"螺栓孔中心圆D2", TooltipLong=u"螺栓孔节圆直径D2(mm)")
@param(Z=LENGTH, TooltipShort=u"盲板厚度Z", TooltipLong=u"盲法兰厚度Z(mm)")
@param(N=INT, TooltipShort=u"螺栓孔数N", TooltipLong=u"法兰螺栓孔数量N")
@param(DH=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"螺栓孔直径d(mm)")
def YOULI_FLANGE_BLIND_GB(s, D1=95.0, D2=65.0, Z=15.0, N=4, DH=14.0, **kw):
    D1 = max(float(D1), 40.0)
    D2 = max(min(float(D2), D1 - 8.0), 20.0)
    Z = max(float(Z), 6.0)
    N = max(int(round(float(N))), 4)
    DH = max(float(DH), 6.0)
    r_fl = D1 / 2.0
    r_rf = max((D2 - DH) / 2.0 - 2.0, r_fl * 0.42)
    rf_h = min(2.2, Z * 0.15)
    boss_h = min(4.0, Z * 0.25)
    o0 = CYLINDER(s, R=r_rf, H=rf_h + 0.5, O=0.0).rotateY(90.0)
    disc = CYLINDER(s, R=r_fl, H=Z - rf_h, O=0.0).rotateY(90.0).translate((rf_h, 0.0, 0.0))
    o0.uniteWith(disc)
    disc.erase()
    # Center back reinforcement boss
    boss = CONE(s, R1=r_rf * 0.85, R2=r_rf * 0.65, H=boss_h).rotateY(90.0).translate((Z - 0.2, 0.0, 0.0))
    o0.uniteWith(boss)
    boss.erase()
    # Bolt holes
    r_bc = D2 / 2.0
    for i in range(N):
        ang = math.radians(360.0 * i / N + 45.0)
        bh = CYLINDER(s, R=DH / 2.0, H=Z + 4.0, O=0.0).rotateY(90.0).translate((-1.0, r_bc * math.cos(ang), r_bc * math.sin(ang)))
        o0.subtractFrom(bh)
        bh.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
