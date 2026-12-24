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
    TooltipShort=u"槽式水平等径右弯通",
    TooltipLong=u"槽式电缆桥架90度水平等径右弯通(槽口始终朝上+Z，45度斜切内角，用于右转避免翻转)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"总长", TooltipLong=u"弯通外侧边总长", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(LJ=LENGTH, TooltipShort=u"连接长度", TooltipLong=u"端口直段连接长度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_ELBOW_H90_R(s, L=200.0, B=50.0, H=25.0, LJ=30.0, F=1.2, T=0, **kw):
    L = float(L)
    B = float(B)
    H = float(H)
    LJ = float(LJ)
    F = float(F)
    T = int(T)
    if L <= B + 10.0:
        L = B + 50.0
    lj_eff = min(LJ, (L - B) * 0.45)
    if lj_eff < 1.0:
        lj_eff = 1.0
    # 沿 +X 进、向 -Y 右转，底板始终在 z=-H/2，槽口始终朝上 z=+H/2 (+Z)
    s1 = BOX(s, L=B, W=H, H=L).translate((L / 2.0, 0.0, 0.0))
    s2 = BOX(s, L=L, W=H, H=B).translate((L - B / 2.0, -(L - B) / 2.0, 0.0))
    s1.uniteWith(s2)
    s2.erase()
    # 内角 45 度斜切加强过渡（关于 XZ 镜像到 -Y 侧，Z 向不变）
    s3 = BOX(s, L=2.0 * L, W=H, H=2.0 * L).translate((L, -L, 0.0)).rotateZ(45.0).translate((lj_eff, -B / 2.0, 0.0))
    s4 = BOX(s, L=2.0 * L, W=H, H=2.0 * L).translate((-B, -(L + B / 2.0), 0.0))
    s4.intersectWith(s3)
    s1.uniteWith(s4)
    s3.erase()
    s4.erase()
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        # 内腔向上 (+Z) 开口，绝不翻转到底面
        s5 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff + 1.0, H=L - f_eff + 1.0).translate(((L - f_eff - 1.0) / 2.0, 0.0, f_eff / 2.0 + 0.5))
        s6 = BOX(s, L=L - f_eff + 1.0, W=H - f_eff + 1.0, H=B - 2.0 * f_eff).translate((L - B / 2.0, -((L - B) / 2.0 + f_eff / 2.0 + 0.5), f_eff / 2.0 + 0.5))
        s7 = BOX(s, L=2.0 * L, W=H + 2.0, H=2.0 * L).translate((L, -L, f_eff + 1.0)).rotateZ(45.0).translate((lj_eff, -(B / 2.0 - f_eff / math.sin(math.radians(45.0))), 0.0))
        s8 = BOX(s, L=2.0 * L, W=H + 2.0, H=2.0 * L).translate((-B + f_eff, -(L + B / 2.0 - f_eff), f_eff + 1.0))
        s8.intersectWith(s7)
        s5.uniteWith(s6)
        s5.uniteWith(s8)
        s6.erase()
        s7.erase()
        s8.erase()
        s1.subtractFrom(s5)
        s5.erase()
        if T == 1:
            s11 = BOX(s, L=B, W=f_eff, H=L).translate((L / 2.0, 0.0, H / 2.0 - f_eff / 2.0))
            s12 = BOX(s, L=L, W=f_eff, H=B).translate((L - B / 2.0, -(L - B) / 2.0, H / 2.0 - f_eff / 2.0))
            s11.uniteWith(s12)
            s12.erase()
            s13 = BOX(s, L=2.0 * L, W=f_eff, H=2.0 * L).translate((L, -L, 0.0)).rotateZ(45.0).translate((lj_eff, -B / 2.0, H / 2.0 - f_eff / 2.0))
            s14 = BOX(s, L=2.0 * L, W=f_eff, H=2.0 * L).translate((-B, -(L + B / 2.0), H / 2.0 - f_eff / 2.0))
            s14.intersectWith(s13)
            s11.uniteWith(s14)
            s13.erase()
            s14.erase()
            s1.uniteWith(s11)
            s11.erase()
    # Elbow origin is the tangent intersection. Use only a Z rotation to keep the tray open upward.
    arm = L - B / 2.0
    side = -1.0
    s1.translate((-arm, 0.0, 0.0)).rotateZ(-90.0 * side)
    s.setPoint((arm, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, side * arm, 0.0), (0.0, side, 0.0))
    s.setLinearDimension('L', (-B / 2.0, -side * B / 2.0, 0.0), (arm, -side * B / 2.0, 0.0))
