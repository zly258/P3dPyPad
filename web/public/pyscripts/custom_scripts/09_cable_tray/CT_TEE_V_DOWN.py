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
    Group="Tee",
    FirstPortEndtypes="BV",
    Ports="3",
    TooltipShort=u"下垂直等径三通",
    TooltipLong=u"槽式电缆桥架下垂直等径三通(水平主管向上分出垂直支管)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L1=LENGTH, TooltipShort=u"长面长度", TooltipLong=u"主管方向总长度", Ask4Dist=True)
@param(L2=LENGTH, TooltipShort=u"高出长度", TooltipLong=u"垂直支管总高度")
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_TEE_V_DOWN(s, L1=300.0, L2=150.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L1 = float(L1)
    L2 = float(L2)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L1 <= H + 20.0:
        L1 = H + 80.0
    if L2 <= H + 10.0:
        L2 = H + 50.0
    lj_eff = min(LJ, (L1 - H) * 0.35)
    diag = (L1 - 2.0 * lj_eff) * math.sin(math.radians(45.0))
    if diag < H:
        diag = H
    s1 = BOX(s, H=L1, L=B, W=H).translate((0.0, 0.0, -H / 2.0))
    s2 = BOX(s, H=H, L=B, W=L2).translate((0.0, 0.0, L2 / 2.0 - H))
    s3 = BOX(s, H=diag, L=B, W=diag).rotateY(45.0)
    s4 = BOX(s, H=L1, L=B, W=L2).translate((0.0, 0.0, L2 / 2.0 - H))
    s3.intersectWith(s4)
    s1.uniteWith(s2)
    s1.uniteWith(s3)
    s2.erase()
    s3.erase()
    s4.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s11 = BOX(s, H=L1 + 2.0, L=B - 2.0 * f_eff, W=H - 2.0 * f_eff).translate((0.0, 0.0, -H / 2.0))
        s12 = BOX(s, H=H - f_eff + 1.0, L=B - 2.0 * f_eff, W=L2 - f_eff + 1.0).translate((-f_eff / 2.0 - 0.5, 0.0, L2 / 2.0 - H + f_eff / 2.0 + 0.5))
        s13 = BOX(s, H=L1 * math.sin(math.radians(45.0)), L=B - 2.0 * f_eff, W=L1 * math.sin(math.radians(45.0))).rotateY(45.0).translate((-lj_eff, 0.0, -f_eff))
        s14 = BOX(s, H=L1, L=B, W=L2 - f_eff + 1.0).translate((0.0, 0.0, L2 / 2.0 - H + f_eff / 2.0 + 0.5))
        s13.intersectWith(s14)
        s11.uniteWith(s12)
        s11.uniteWith(s13)
        s12.erase()
        s13.erase()
        s14.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1:
            s21 = BOX(s, H=lj_eff, L=B, W=f_eff).translate((lj_eff / 2.0 - L1 / 2.0, 0.0, -f_eff / 2.0))
            s22 = BOX(s, H=f_eff, L=B, W=lj_eff).translate((-H / 2.0 + f_eff / 2.0, 0.0, L2 - H - lj_eff / 2.0))
            s21.uniteWith(s22)
            s22.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((-L1 / 2.0, 0.0, -H / 2.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, L2 - H), (0.0, 0.0, 1.0))
    s.setPoint((L1 / 2.0, 0.0, -H / 2.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L1', (-L1 / 2.0, 0.0, -H), (L1 / 2.0, 0.0, -H))
