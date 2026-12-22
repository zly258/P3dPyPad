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
    TooltipShort=u"上角垂直等径三通",
    TooltipLong=u"槽式电缆桥架上角垂直等径三通(水平90度转角带向下垂直分支)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L1=LENGTH, TooltipShort=u"水平边长", TooltipLong=u"水平转角外侧边总长", Ask4Dist=True)
@param(L2=LENGTH, TooltipShort=u"垂面长度", TooltipLong=u"向下垂直分支总长度")
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_TEE_VC_UP(s, L1=200.0, L2=150.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L1 = float(L1)
    L2 = float(L2)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L1 <= B + 10.0:
        L1 = B + 50.0
    if L2 <= H + 10.0:
        L2 = H + 50.0
    lj_eff = min(LJ, (L1 - B) * 0.4, (L2 - H) * 0.4)
    if lj_eff < 1.0:
        lj_eff = 1.0
    # Horizontal 90-deg corner
    s1 = BOX(s, L=B, W=H, H=L1).translate((L1 / 2.0, 0.0, 0.0))
    s2 = BOX(s, L=L1, W=H, H=B).translate((L1 - B / 2.0, (L1 - B) / 2.0, 0.0))
    s3 = BOX(s, L=2.0 * L1, W=H, H=2.0 * L1).translate((L1, L1, 0.0)).rotateZ(-45.0).translate((lj_eff, B / 2.0, 0.0))
    s4 = BOX(s, L=2.0 * L1, W=H, H=2.0 * L1).translate((-B, L1 + B / 2.0, 0.0))
    s4.intersectWith(s3)
    # Downward vertical branch at corner
    s5 = BOX(s, L=L2 - H, W=H, H=B).rotateX(-90.0).translate((L1 - B / 2.0, -(B - H) / 2.0, -L2 / 2.0))
    s6 = BOX(s, L=2.0 * L1, W=H, H=2.0 * L1).translate((L1, -L1, 0.0)).rotateZ(45.0).rotateX(90.0).translate((lj_eff, -(B - H) / 2.0, -H / 2.0))
    s7 = BOX(s, L=2.0 * L1, W=H, H=2.0 * L1).translate((L1, -L1, 0.0)).rotateX(90.0).translate((-L1 - B, -(B - H) / 2.0, -H / 2.0))
    s7.intersectWith(s6)
    s1.uniteWith(s2)
    s1.uniteWith(s4)
    s1.uniteWith(s5)
    s1.uniteWith(s7)
    s2.erase()
    s3.erase()
    s4.erase()
    s5.erase()
    s6.erase()
    s7.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s11 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff + 1.0, H=L1 - f_eff + 1.0).translate(((L1 - f_eff - 1.0) / 2.0, 0.0, f_eff / 2.0 + 0.5))
        s12 = BOX(s, L=L1 - f_eff + 1.0, W=H - f_eff + 1.0, H=B - 2.0 * f_eff).translate((L1 - B / 2.0, (L1 - B) / 2.0 + f_eff / 2.0 + 0.5, f_eff / 2.0 + 0.5))
        s13 = BOX(s, L=2.0 * L1, W=H + 2.0, H=2.0 * L1).translate((L1, L1, f_eff + 1.0)).rotateZ(-45.0).translate((lj_eff, B / 2.0 - f_eff / math.sin(math.radians(45.0)), 0.0))
        s14 = BOX(s, L=2.0 * L1, W=H + 2.0, H=2.0 * L1).translate((-B + f_eff, L1 + B / 2.0 - f_eff, f_eff + 1.0))
        s14.intersectWith(s13)
        s15 = BOX(s, L=L2 - H + f_eff + 1.0, W=H - 2.0 * f_eff, H=B - 2.0 * f_eff).rotateX(-90.0).translate((L1 - B / 2.0, -(B - H) / 2.0, -L2 / 2.0 - 0.5))
        s16 = BOX(s, L=2.0 * L1, W=H - 2.0 * f_eff, H=2.0 * L1).translate((L1, -L1, 0.0)).rotateZ(45.0).rotateX(90.0).translate((lj_eff, -(B - H) / 2.0, -H / 2.0 + f_eff / math.sin(math.radians(45.0))))
        s17 = BOX(s, L=2.0 * L1, W=H - 2.0 * f_eff, H=2.0 * L1).translate((L1, -L1, 0.0)).rotateX(90.0).translate((-L1 - B + f_eff, -(B - H) / 2.0, -H / 2.0 + f_eff))
        s17.intersectWith(s16)
        s11.uniteWith(s12)
        s11.uniteWith(s14)
        s11.uniteWith(s15)
        s11.uniteWith(s17)
        s12.erase()
        s13.erase()
        s14.erase()
        s15.erase()
        s16.erase()
        s17.erase()
        s1.subtractFrom(s11)
        s11.erase()
        if T == 1:
            s21 = BOX(s, L=B, W=f_eff, H=L1).translate((L1 / 2.0, 0.0, H / 2.0 - f_eff / 2.0))
            s22 = BOX(s, L=L1, W=f_eff, H=B).translate((L1 - B / 2.0, (L1 - B) / 2.0, H / 2.0 - f_eff / 2.0))
            s21.uniteWith(s22)
            s22.erase()
            s1.uniteWith(s21)
            s21.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L1 - B / 2.0, L1 - B / 2.0, 0.0), (0.0, 1.0, 0.0))
    s.setPoint((L1 - B / 2.0, -(B - H) / 2.0, -(L2 - H / 2.0)), (0.0, 0.0, -1.0))
    s.setLinearDimension('L1', (0.0, -B / 2.0, 0.0), (L1, -B / 2.0, 0.0))
