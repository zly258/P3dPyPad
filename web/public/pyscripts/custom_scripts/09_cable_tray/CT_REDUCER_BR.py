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
    Group="Reducer",
    FirstPortEndtypes="BV",
    Ports="2",
    TooltipShort=u"异径接头_右下",
    TooltipLong=u"T_REDUCER_BR槽式电缆桥架异径接头_右下(支持宽与高同时变径)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"长度", TooltipLong=u"异径接头总长度", Ask4Dist=True)
@param(A1=LENGTH, TooltipShort=u"端1宽度", TooltipLong=u"入口端桥架宽度")
@param(B1=LENGTH, TooltipShort=u"端1高度", TooltipLong=u"入口端桥架高度")
@param(A2=LENGTH, TooltipShort=u"端2宽度", TooltipLong=u"出口端桥架宽度")
@param(B2=LENGTH, TooltipShort=u"端2高度", TooltipLong=u"出口端桥架高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"两端直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_REDUCER_BR(s, L=300.0, A1=100.0, B1=50.0, A2=50.0, B2=25.0, LJ=40.0, F=1.2, T=0, **kw):
    L = float(L)
    A1 = float(A1)
    B1 = float(B1)
    A2 = float(A2)
    B2 = float(B2)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    ys = -1.0
    zs = -1.0
    if L <= 20.0:
        L = 200.0
    lj_eff = min(LJ, L * 0.35)
    lt = L - 2.0 * lj_eff
    fz = (L + A1 + B1 + A2 + B2) * 2.0
    ang_z = math.degrees(math.atan2(A2 - A1, lt))
    ang_y = math.degrees(math.atan2(B2 - B1, lt))
    s1 = BOX(s, H=lj_eff, L=A1, W=B1).translate((lj_eff / 2.0, ys * A1 / 2.0, zs * B1 / 2.0))
    s2 = BOX(s, H=lj_eff, L=A2, W=B2).translate((L - lj_eff / 2.0, ys * A2 / 2.0, zs * B2 / 2.0))
    s3 = BOX(s, H=lt, L=fz, W=fz).translate((lj_eff + lt / 2.0, ys * fz / 2.0, zs * fz / 2.0))
    s4 = BOX(s, H=fz, L=fz, W=fz).translate((0.0, 0.0, -zs * fz / 2.0)).rotateY(-zs * ang_y).translate((lj_eff, 0.0, zs * B1))
    s5 = BOX(s, H=fz, L=fz, W=fz).translate((0.0, -ys * fz / 2.0, 0.0)).rotateZ(ys * ang_z).translate((lj_eff, ys * A1, 0.0))
    s3.intersectWith(s4)
    s3.intersectWith(s5)
    s1.uniteWith(s2)
    s1.uniteWith(s3)
    s2.erase()
    s3.erase()
    s4.erase()
    s5.erase()
    if F > 0.0:
        f_eff = min(F, A1 / 4.0, A2 / 4.0, B1 / 3.0, B2 / 3.0)
        z_top_shift = (f_eff / 2.0 + 0.5) if zs < 0.0 else (f_eff / 2.0 + 0.5)
        s11 = BOX(s, H=lj_eff + 1.0, L=A1 - 2.0 * f_eff, W=B1 - f_eff + 1.0).translate(((lj_eff - 1.0) / 2.0, ys * A1 / 2.0, zs * B1 / 2.0 + z_top_shift))
        s12 = BOX(s, H=lj_eff + 1.0, L=A2 - 2.0 * f_eff, W=B2 - f_eff + 1.0).translate((L - (lj_eff - 1.0) / 2.0, ys * A2 / 2.0, zs * B2 / 2.0 + z_top_shift))
        s13 = BOX(s, H=lt + 0.2, L=fz, W=fz).translate((lj_eff + lt / 2.0, ys * (fz / 2.0 + f_eff), zs * fz / 2.0 + (f_eff if zs > 0.0 else 1.0)))
        s14 = BOX(s, H=fz, L=fz, W=fz).translate((0.0, 0.0, -zs * fz / 2.0)).rotateY(-zs * ang_y).translate((lj_eff, 0.0, zs * B1 + (1.0 if zs > 0.0 else f_eff)))
        s15 = BOX(s, H=fz, L=fz, W=fz).translate((0.0, -ys * fz / 2.0, 0.0)).rotateZ(ys * ang_z).translate((lj_eff, ys * (A1 - f_eff), 0.0))
        s13.intersectWith(s14)
        s13.intersectWith(s15)
        s11.uniteWith(s12)
        s11.uniteWith(s13)
        s12.erase()
        s13.erase()
        s14.erase()
        s15.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1 and zs < 0.0:
            s21 = BOX(s, H=lj_eff, L=A1, W=f_eff).translate((lj_eff / 2.0, ys * A1 / 2.0, -f_eff / 2.0))
            s22 = BOX(s, H=lj_eff, L=A2, W=f_eff).translate((L - lj_eff / 2.0, ys * A2 / 2.0, -f_eff / 2.0))
            s21.uniteWith(s22)
            s22.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((0.0, ys * A1 / 2.0, zs * B1 / 2.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, ys * A2 / 2.0, zs * B2 / 2.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
