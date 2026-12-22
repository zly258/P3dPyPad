# -*- coding: utf-8 -*-
import math
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
from varmain.primitiv import *
from varmain.custom import *

@activate(
    Group="Cross",
    FirstPortEndtypes="BV",
    Ports="4",
    TooltipShort=u"上垂直等径四通",
    TooltipLong=u"槽式电缆桥架上垂直等径四通(水平三通叠加向下垂直分支)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L1=LENGTH, TooltipShort=u"长面长度", TooltipLong=u"主管方向总长度", Ask4Dist=True)
@param(L2=LENGTH, TooltipShort=u"宽面长度", TooltipLong=u"水平支管方向总宽度")
@param(L3=LENGTH, TooltipShort=u"垂面长度", TooltipLong=u"向下垂直支管总高度")
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_CROSS_V_UP(s, L1=350.0, L2=200.0, L3=150.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L1 = float(L1)
    L2 = float(L2)
    L3 = float(L3)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L1 <= B + 20.0:
        L1 = B + 100.0
    if L2 <= B + 10.0:
        L2 = B + 50.0
    if L3 <= H + 10.0:
        L3 = H + 50.0
    cham = min((L1 - B) / 2.0 - LJ, L2 - B - LJ)
    if cham < 5.0:
        cham = min((L1 - B) / 2.0, L2 - B) * 0.5
    if cham < 1.0:
        cham = 1.0
    # Horizontal tee body
    s1 = BOX(s, L=B, W=H, H=L1)
    s2 = BOX(s, L=L2, W=H, H=B).translate((0.0, (L2 - B) / 2.0, 0.0))
    s1.uniteWith(s2)
    s2.erase()
    for ang in (0.0, 90.0):
        sc = BOX(s, L=cham, W=H, H=cham).translate((B / 2.0 + cham / 2.0, B / 2.0 + cham / 2.0, 0.0))
        cut = BOX(s, L=cham * 4.0, W=H + 2.0, H=cham * 4.0).translate((cham * 2.0, 0.0, 0.0)).rotateZ(45.0).translate((B / 2.0 + cham / 2.0, B / 2.0 + cham / 2.0, 0.0))
        sc.subtractFrom(cut)
        cut.erase()
        if ang != 0.0:
            sc.rotateZ(ang)
        s1.uniteWith(sc)
        sc.erase()
    # Downward vertical branch centered at (0, -(B-H)/2)
    s_v = BOX(s, L=H, W=L3, H=B).translate((0.0, -(B - H) / 2.0, -(L3 - H) / 2.0))
    s1.uniteWith(s_v)
    s_v.erase()
    # Tapered gussets along X for vertical branch
    lj_eff = min(LJ, (L1 - B) * 0.35, (L3 - H) * 0.35)
    fz = (L1 + L3) * 2.0
    ang = math.degrees(math.atan2(max(1.0, L1 / 2.0 - lj_eff - B / 2.0), max(1.0, L3 - lj_eff - H)))
    sg1 = BOX(s, H=fz, L=H, W=fz).translate((fz / 2.0, 0.0, 0.0)).rotateY(-ang).translate((-(L1 / 2.0 - lj_eff), -(B - H) / 2.0, -H / 2.0))
    sb1 = BOX(s, H=L1 / 2.0, L=B, W=L3).translate((-L1 / 4.0, 0.0, -(L3 - H) / 2.0))
    sb1.intersectWith(sg1)
    sg2 = BOX(s, H=fz, L=H, W=fz).translate((-fz / 2.0, 0.0, 0.0)).rotateY(ang).translate((L1 / 2.0 - lj_eff, -(B - H) / 2.0, -H / 2.0))
    sb2 = BOX(s, H=L1 / 2.0, L=B, W=L3).translate((L1 / 4.0, 0.0, -(L3 - H) / 2.0))
    sb2.intersectWith(sg2)
    s1.uniteWith(sb1)
    s1.uniteWith(sb2)
    sg1.erase()
    sb1.erase()
    sg2.erase()
    sb2.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s11 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff + 1.0, H=L1 + 2.0).translate((0.0, 0.0, f_eff / 2.0 + 0.5))
        s12 = BOX(s, L=L2 - f_eff + 1.0, W=H - f_eff + 1.0, H=B - 2.0 * f_eff).translate((0.0, (L2 - B) / 2.0 + f_eff / 2.0 + 0.5, f_eff / 2.0 + 0.5))
        s1v = BOX(s, L=H - 2.0 * f_eff, W=L3 + 2.0, H=B - 2.0 * f_eff).translate((0.0, -(B - H) / 2.0, -(L3 - H) / 2.0))
        s11.uniteWith(s12)
        s11.uniteWith(s1v)
        s12.erase()
        s1v.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1:
            s21 = BOX(s, L=B, W=f_eff, H=L1).translate((0.0, 0.0, H / 2.0 - f_eff / 2.0))
            s22 = BOX(s, L=L2, W=f_eff, H=B).translate((0.0, (L2 - B) / 2.0, H / 2.0 - f_eff / 2.0))
            s21.uniteWith(s22)
            s22.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((-L1 / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L1 / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, L2 - B / 2.0, 0.0), (0.0, 1.0, 0.0))
    s.setPoint((0.0, -(B - H) / 2.0, -(L3 - H / 2.0)), (0.0, 0.0, -1.0))
    s.setLinearDimension('L1', (-L1 / 2.0, -B / 2.0, 0.0), (L1 / 2.0, -B / 2.0, 0.0))
