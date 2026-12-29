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

@activate(Group="Tee", TooltipShort=u"上海佑利异径承插三通", TooltipLong=u"上海佑利CPVC/UPVC工业用异径承插三通(GB工业系列)", LengthUnit="mm", Ports="3", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D1=LENGTH, TooltipShort=u"主管外径D1", TooltipLong=u"主管承口外径D1(mm)")
@param(D2=LENGTH, TooltipShort=u"支管外径D2", TooltipLong=u"支管承口外径D2(mm)")
@param(DN1_OD=LENGTH, TooltipShort=u"主管插径dn1", TooltipLong=u"主管匹配管外径dn1(mm)")
@param(DN2_OD=LENGTH, TooltipShort=u"支管插径dn2", TooltipLong=u"支管匹配管外径dn2(mm)")
@param(L1=LENGTH, TooltipShort=u"主管半长L1", TooltipLong=u"中心至主管端面距离L1(mm)")
@param(L2=LENGTH, TooltipShort=u"支管中心高L2", TooltipLong=u"中心至支管端面距离L2(mm)")
@param(LS1=LENGTH, TooltipShort=u"主管承插深l1", TooltipLong=u"主管承插深度l1(mm)")
@param(LS2=LENGTH, TooltipShort=u"支管承插深l2", TooltipLong=u"支管承插深度l2(mm)")
def YOULI_TEE_RED_SW_GB(s, D1=31.0, D2=25.0, DN1_OD=25.0, DN2_OD=20.0, L1=31.0, L2=30.5, LS1=19.0, LS2=16.0, **kw):
    D1, D2 = max(float(D1), 4.0), max(float(D2), 4.0)
    DN1_OD, DN2_OD = max(float(DN1_OD), 2.0), max(float(DN2_OD), 2.0)
    L1, L2 = max(float(L1), D1 * 0.65), max(float(L2), D2 * 0.65)
    LS1, LS2 = min(max(float(LS1), 2.0), L1 * 0.85), min(max(float(LS2), 2.0), L2 * 0.85)
    r1_b, r2_b = max(D1 / 2.0, DN1_OD / 2.0 + 1.5), max(D2 / 2.0, DN2_OD / 2.0 + 1.5)
    r1_body, r2_body = max(r1_b * 0.90, DN1_OD / 2.0 + 1.0), max(r2_b * 0.90, DN2_OD / 2.0 + 1.0)
    rb1 = max(DN1_OD / 2.0 - max((r1_b - DN1_OD / 2.0) * 0.7, 1.5), 1.0)
    rb2 = max(DN2_OD / 2.0 - max((r2_b - DN2_OD / 2.0) * 0.7, 1.5), 1.0)
    lb1, lb2 = min(LS1 * 0.78, L1 * 0.62), min(LS2 * 0.78, L2 * 0.62)
    o0 = CYLINDER(s, R=r1_body, H=2.0 * L1, O=0.0).rotateY(90.0).translate((-L1, 0.0, 0.0))
    ob = CYLINDER(s, R=r2_body, H=L2, O=0.0)
    o0.uniteWith(ob)
    ob.erase()
    for tx in [-L1, L1 - lb1]:
        b = CYLINDER(s, R=r1_b, H=lb1, O=0.0).rotateY(90.0).translate((tx, 0.0, 0.0))
        o0.uniteWith(b)
        b.erase()
    b3 = CYLINDER(s, R=r2_b, H=lb2, O=0.0).translate((0.0, 0.0, L2 - lb2))
    o0.uniteWith(b3)
    b3.erase()
    ib = CYLINDER(s, R=rb1, H=2.0 * L1 + 2.0, O=0.0).rotateY(90.0).translate((-L1 - 1.0, 0.0, 0.0))
    ibb = CYLINDER(s, R=rb2, H=L2 + 1.0, O=0.0)
    ib.uniteWith(ibb)
    ibb.erase()
    s1 = CYLINDER(s, R=DN1_OD / 2.0, H=LS1 + 0.5, O=0.0).rotateY(90.0).translate((-L1 - 0.5, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=DN1_OD / 2.0, H=LS1 + 0.5, O=0.0).rotateY(90.0).translate((L1 - LS1, 0.0, 0.0))
    ib.uniteWith(s2)
    s2.erase()
    s3 = CYLINDER(s, R=DN2_OD / 2.0, H=LS2 + 0.5, O=0.0).translate((0.0, 0.0, L2 - LS2))
    ib.uniteWith(s3)
    s3.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((-L1, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L1, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, L2), (0.0, 0.0, 1.0))
