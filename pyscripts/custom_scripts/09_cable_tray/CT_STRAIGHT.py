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
    Group="Coupling, Sleeve",  # Sleeve(Custom) 支持在 3D 模型中插入并改写长度 L
    FirstPortEndtypes="BV",
    Ports="2",
    TooltipShort=u"槽式直通",
    TooltipLong=u"槽式电缆桥架直线段(支持薄壁挖空与可选盖板)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"长度", TooltipLong=u"直通段长度", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(F=LENGTH0, TooltipShort=u"厚度", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_STRAIGHT(s, L=2000.0, B=50.0, H=25.0, F=1.2, T=0, **kw):
    L = float(L)
    B = float(B)
    H = float(H)
    F = float(F)
    T = int(T)
    if L <= 0.0:
        L = 2000.0
    if B <= 0.0:
        B = 50.0
    if H <= 0.0:
        H = 25.0
    s1 = BOX(s, L=B, W=H, H=L).translate((L / 2.0, 0.0, 0.0))
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s2 = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff, H=L + 2.0).translate((L / 2.0, 0.0, f_eff / 2.0))
        s1.subtractFrom(s2)
        s2.erase()
        if T == 1:
            s3 = BOX(s, L=B, W=f_eff, H=L).translate((L / 2.0, 0.0, H / 2.0 - f_eff / 2.0))
            s1.uniteWith(s3)
            s3.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
