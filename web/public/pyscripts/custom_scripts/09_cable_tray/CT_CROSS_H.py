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
    TooltipShort=u"槽式水平等径四通",
    TooltipLong=u"槽式电缆桥架水平等径四通(四向45度斜切内角)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"总长", TooltipLong=u"四通对边总长度", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_CROSS_H(s, L=350.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L = float(L)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L <= B + 20.0:
        L = B + 100.0
    cham = (L - B) / 2.0 - LJ
    if cham < 5.0:
        cham = (L - B) * 0.25
    if cham < 1.0:
        cham = 1.0
    s1 = BOX(s, L=B, W=H, H=L)
    s2 = BOX(s, L=L, W=H, H=B)
    s1.uniteWith(s2)
    s2.erase()
    for ang in (0.0, 90.0, 180.0, 270.0):
        sc = BOX(s, L=cham, W=H, H=cham).translate((B / 2.0 + cham / 2.0, B / 2.0 + cham / 2.0, 0.0))
        cut = BOX(s, L=cham * 4.0, W=H + 2.0, H=cham * 4.0).translate((cham * 2.0, 0.0, 0.0)).rotateZ(45.0).translate((B / 2.0 + cham / 2.0, B / 2.0 + cham / 2.0, 0.0))
        sc.subtractFrom(cut)
        cut.erase()
        if ang != 0.0:
            sc.rotateZ(ang)
        s1.uniteWith(sc)
        sc.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s11 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff + 1.0, H=L + 2.0).translate((0.0, 0.0, f_eff / 2.0 + 0.5))
        s12 = BOX(s, L=L + 2.0, W=H - f_eff + 1.0, H=B - 2.0 * f_eff).translate((0.0, 0.0, f_eff / 2.0 + 0.5))
        s11.uniteWith(s12)
        s12.erase()
        cham_in = cham - f_eff * (math.sqrt(2.0) - 1.0)
        if cham_in > 1.0:
            for ang in (0.0, 90.0, 180.0, 270.0):
                sci = BOX(s, L=cham_in, W=H - f_eff + 1.0, H=cham_in).translate((B / 2.0 - f_eff + cham_in / 2.0, B / 2.0 - f_eff + cham_in / 2.0, f_eff / 2.0 + 0.5))
                cuti = BOX(s, L=cham_in * 4.0, W=H + 4.0, H=cham_in * 4.0).translate((cham_in * 2.0, 0.0, 0.0)).rotateZ(45.0).translate((B / 2.0 - f_eff + cham_in / 2.0, B / 2.0 - f_eff + cham_in / 2.0, f_eff / 2.0 + 0.5))
                sci.subtractFrom(cuti)
                cuti.erase()
                if ang != 0.0:
                    sci.rotateZ(ang)
                s11.uniteWith(sci)
                sci.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1:
            s21 = BOX(s, L=B, W=f_eff, H=L).translate((0.0, 0.0, H / 2.0 - f_eff / 2.0))
            s22 = BOX(s, L=L, W=f_eff, H=B).translate((0.0, 0.0, H / 2.0 - f_eff / 2.0))
            s21.uniteWith(s22)
            s22.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((-L / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L / 2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, -L / 2.0, 0.0), (0.0, -1.0, 0.0))
    s.setPoint((0.0, L / 2.0, 0.0), (0.0, 1.0, 0.0))
    s.setLinearDimension('L', (-L / 2.0, 0.0, -H / 2.0), (L / 2.0, 0.0, -H / 2.0))
