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

@activate(Group="Cap", TooltipShort=u"上海佑利承插闷盖", TooltipLong=u"上海佑利CPVC/UPVC工业用承插管帽闷盖(GB工业系列)", LengthUnit="mm", Ports="1", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"闷盖承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"承插深度l(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"闷盖总长L(mm)")
def YOULI_CAP_SW_GB(s, D=26.5, DN_OD=20.0, LS=21.0, L=27.5, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), 8.0)
    LS = min(max(float(LS), 2.0), L * 0.85)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_sock = DN_OD / 2.0
    dome_h = max(L - LS, r_bell * 0.35)
    body_h = max(L - dome_h, LS * 0.8)
    o0 = CYLINDER(s, R=r_bell, H=body_h, O=0.0).rotateY(90.0)
    # Raised end lip collar at socket mouth
    lip_h = max(min(body_h * 0.2, 3.5), 1.5)
    lip = CYLINDER(s, R=r_bell * 1.04, H=lip_h, O=0.0).rotateY(90.0)
    o0.uniteWith(lip)
    lip.erase()
    # Chamfered domed end head (industrial molded PVC cap profile)
    d1 = CONE(s, R1=r_bell, R2=r_bell * 0.76, H=dome_h * 0.65).rotateY(90.0).translate((body_h, 0.0, 0.0))
    o0.uniteWith(d1)
    d1.erase()
    d2 = CONE(s, R1=r_bell * 0.76, R2=r_bell * 0.42, H=dome_h * 0.35).rotateY(90.0).translate((body_h + dome_h * 0.65, 0.0, 0.0))
    o0.uniteWith(d2)
    d2.erase()
    # Socket cavity
    sk = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((-0.5, 0.0, 0.0))
    o0.subtractFrom(sk)
    sk.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
