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

@activate(Group="Gasket", TooltipShort=u"上海佑利法兰垫片", TooltipLong=u"上海佑利EPDM工业用全平面法兰垫片(PN16, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"内孔参考dn", TooltipLong=u"匹配管外径dn(mm)")
@param(D1=LENGTH, TooltipShort=u"垫片外径D1", TooltipLong=u"垫片外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"螺栓孔中心圆D2", TooltipLong=u"螺栓孔节圆直径D2(mm)")
@param(Z=LENGTH, TooltipShort=u"垫片厚度Z", TooltipLong=u"垫片厚度Z(mm)")
@param(N=INT, TooltipShort=u"螺栓孔数N", TooltipLong=u"螺栓孔数量N")
@param(DH=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"螺栓孔直径d(mm)")
def YOULI_GASKET_GB(s, DN_OD=20.0, D1=95.0, D2=65.0, Z=3.0, N=4, DH=14.0, **kw):
    DN_OD = max(float(DN_OD), 10.0)
    D1 = max(float(D1), DN_OD + 20.0)
    D2 = max(min(float(D2), D1 - 8.0), DN_OD + 8.0)
    Z = max(float(Z), 1.5)
    N = max(int(round(float(N))), 4)
    DH = max(float(DH), 6.0)
    r_in = max(DN_OD / 2.0 - 2.0, 4.0)
    r_bead = min(r_in + (D2 / 2.0 - DH / 2.0 - r_in) * 0.55, D2 / 2.0 - DH / 2.0 - 2.0)
    o0 = CYLINDER(s, R=D1 / 2.0, H=Z, O=r_in).rotateY(90.0)
    if r_bead > r_in + 2.0:
        bead = CYLINDER(s, R=r_bead, H=Z + 0.8, O=max(r_bead - 2.2, r_in + 0.5)).rotateY(90.0).translate((-0.4, 0.0, 0.0))
        o0.uniteWith(bead)
        bead.erase()
    r_bc = D2 / 2.0
    for i in range(N):
        ang = math.radians(360.0 * i / N + 45.0)
        bh = CYLINDER(s, R=DH / 2.0, H=Z + 4.0, O=0.0).rotateY(90.0).translate((-2.0, r_bc * math.cos(ang), r_bc * math.sin(ang)))
        o0.subtractFrom(bh)
        bh.erase()
    o0.setColor(250)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((Z, 0.0, 0.0), (1.0, 0.0, 0.0))
