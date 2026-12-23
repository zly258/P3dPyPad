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
    Group="Elbow",
    FirstPortEndtypes="BV",
    Ports="2",
    TooltipShort=u"槽式垂直等径下弯通",
    TooltipLong=u"槽式电缆桥架垂直等径下弯通(水平进向下90度折弯)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"总长", TooltipLong=u"弯通外侧边总长", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_ELBOW_V_DOWN(s, L=150.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L = float(L)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L <= H + 10.0:
        L = H + 50.0
    lj_eff = min(LJ, (L - H) * 0.45)
    if lj_eff < 1.0:
        lj_eff = 1.0
    s1 = BOX(s, L=B, W=H, H=L).translate((L / 2.0, 0.0, 0.0))
    s2 = BOX(s, L=B, W=L, H=H).translate((L - H / 2.0, 0.0, -(L - H) / 2.0))
    s3 = BOX(s, L=B, W=2.0 * L, H=2.0 * L).translate((L, 0.0, L)).rotateY(45.0).translate((lj_eff, 0.0, -H / 2.0))
    s4 = BOX(s, L=B, W=2.0 * L, H=2.0 * L).translate((-H, 0.0, -L - H / 2.0))
    s4.intersectWith(s3)
    s1.uniteWith(s2)
    s1.uniteWith(s4)
    s2.erase()
    s3.erase()
    s4.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s11 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff + 1.0, H=L - f_eff + 1.0).translate(((L - f_eff - 1.0) / 2.0, 0.0, -f_eff / 2.0 - 0.5))
        s12 = BOX(s, L=B - 2.0 * f_eff, W=L - f_eff + 1.0, H=H - f_eff + 1.0).translate((L - H / 2.0 - f_eff / 2.0 - 0.5, 0.0, -(L - H) / 2.0 - f_eff / 2.0 - 0.5))
        s13 = BOX(s, L=B - 2.0 * f_eff, W=2.0 * L, H=2.0 * L).translate((L, 0.0, L)).rotateY(45.0).translate((lj_eff - f_eff / math.sin(math.radians(45.0)), 0.0, -H / 2.0))
        s14 = BOX(s, L=B - 2.0 * f_eff, W=2.0 * L, H=2.0 * L).translate((-H + f_eff, 0.0, -L - H / 2.0 + f_eff))
        s14.intersectWith(s13)
        s11.uniteWith(s12)
        s11.uniteWith(s14)
        s12.erase()
        s13.erase()
        s14.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1:
            s21 = BOX(s, L=B, W=f_eff, H=lj_eff).translate((lj_eff / 2.0, 0.0, -(H / 2.0 - f_eff / 2.0)))
            s22 = BOX(s, L=B, W=lj_eff, H=f_eff).translate((L - H + f_eff / 2.0, 0.0, -(L - H / 2.0 - lj_eff / 2.0)))
            s23 = BOX(s, L=B, W=2.0 * L, H=2.0 * L).translate((L, 0.0, L)).rotateY(45.0).translate((lj_eff - f_eff, 0.0, -H / 2.0 + f_eff))
            s25 = BOX(s, L=B, W=2.0 * L, H=2.0 * L).translate((L, 0.0, L)).rotateY(45.0).translate((lj_eff, 0.0, -H / 2.0 + f_eff / math.sin(math.radians(45.0))))
            s24 = BOX(s, L=B, W=2.0 * L, H=2.0 * L).translate((-H + f_eff, 0.0, -L - H / 2.0 + f_eff))
            s24.intersectWith(s23)
            s24.subtractFrom(s25)
            s21.uniteWith(s22)
            s21.uniteWith(s24)
            s22.erase()
            s23.erase()
            s24.erase()
            s25.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L - H / 2.0, 0.0, -(L - H / 2.0)), (0.0, 0.0, -1.0))
    s.setLinearDimension('L', (0.0, 0.0, H / 2.0), (L, 0.0, H / 2.0))
