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

@activate(Group="Elbow", TooltipShort=u"上海佑利45度承插弯头", TooltipLong=u"上海佑利CPVC/UPVC工业用45度承插弯头(GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"承口外径D", TooltipLong=u"弯头承口外径D(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"插口匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"中心到端面L", TooltipLong=u"弯头中心至端面距离L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"单侧承插深度l(mm)")
def YOULI_ELBOW_45_SW_GB(s, D=26.0, DN_OD=20.0, L=23.0, LS=16.0, **kw):
    D = max(float(D), 4.0)
    DN_OD = max(float(DN_OD), 2.0)
    L = max(float(L), D * 0.6)
    LS = min(max(float(LS), 2.0), L * 0.85)
    r_bell = max(D / 2.0, DN_OD / 2.0 + 1.5)
    r_body = max(r_bell * 0.90, DN_OD / 2.0 + 1.0)
    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - max((r_bell - r_sock) * 0.7, 1.5), 1.0)
    # ARC3D 标准坐标系：p0=(tang, 0, 0) 朝 +X，p1=(-tang*c45, tang*s45, 0) 朝 (-c45, s45, 0)
    t225 = math.tan(math.radians(22.5))
    l_bell = min(LS * 0.72, L * 0.55)
    r_bend = max((L - l_bell) / t225, r_body + 0.5)
    tang = r_bend * t225
    l_ext = max(L - tang, 2.0)
    l_end = tang + l_ext
    c45 = math.cos(math.radians(45.0))
    s45 = math.sin(math.radians(45.0))
    lip_h = max(min(l_ext * 0.22, 3.5), 1.5)

    # 弯曲主体
    o_arc = ARC3D(s, D=r_body, R=r_bend, A=45.0)
    # 端 1 承口外筒沿 +X
    o0 = CYLINDER(s, R=r_bell, H=l_ext + 0.8, O=0.0).rotateY(90.0).translate((tang - 0.8, 0.0, 0.0))
    o0.uniteWith(o_arc)
    o_arc.erase()
    # 端 2 承口外筒沿 (-c45, s45, 0)，即 rotateZ(135) 的 +X 方向
    b2 = CYLINDER(s, R=r_bell, H=l_ext + 0.8, O=0.0).rotateY(90.0).translate((tang - 0.8, 0.0, 0.0)).rotateZ(135.0)
    o0.uniteWith(b2)
    b2.erase()
    # 端部加强环
    c1 = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).rotateY(90.0).translate((l_end - lip_h, 0.0, 0.0))
    o0.uniteWith(c1)
    c1.erase()
    c2 = CYLINDER(s, R=r_bell * 1.03, H=lip_h, O=0.0).rotateY(90.0).translate((l_end - lip_h, 0.0, 0.0)).rotateZ(135.0)
    o0.uniteWith(c2)
    c2.erase()
    # 内流道 + 两侧承插孔
    ib = ARC3D(s, D=r_bore, R=r_bend, A=45.0)
    s1 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((l_end - LS, 0.0, 0.0))
    ib.uniteWith(s1)
    s1.erase()
    s2 = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateY(90.0).translate((l_end - LS, 0.0, 0.0)).rotateZ(135.0)
    ib.uniteWith(s2)
    s2.erase()
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((l_end, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((-l_end * c45, l_end * s45, 0.0), (-c45, s45, 0.0))
