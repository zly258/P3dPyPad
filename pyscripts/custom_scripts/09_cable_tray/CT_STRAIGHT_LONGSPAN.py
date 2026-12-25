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
    TooltipShort=u"槽式大跨距电缆桥架",
    TooltipLong=u"型槽式大跨距电缆桥架直通段(含加强边槽与可选盖板)",
    LengthUnit="mm",
)
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(L=LENGTH, TooltipShort=u"长度", TooltipLong=u"桥架直段长度", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"宽度", TooltipLong=u"桥架槽体宽度")
@param(H=LENGTH, TooltipShort=u"高度", TooltipLong=u"桥架槽体高度")
@param(F=LENGTH0, TooltipShort=u"板厚", TooltipLong=u"槽体板厚(小于等于0时生成实心体)")
@param(FL=LENGTH0, TooltipShort=u"翻边宽", TooltipLong=u"顶部加强翻边宽度(小于等于0时无翻边)")
@param(T=INT, TooltipShort=u"是否带盖", TooltipLong=u"0为无盖板，1为带盖板")
def CT_STRAIGHT_LONGSPAN(s, L=6000.0, B=200.0, H=100.0, F=2.0, FL=15.0, T=0, **kw):
    L = float(L)
    B = float(B)
    H = float(H)
    F = float(F)
    FL = float(FL)
    T = int(T)
    if L <= 0.0:
        L = 6000.0
    if B <= 0.0:
        B = 200.0
    if H <= 0.0:
        H = 100.0
    s1 = BOX(s, L=B, W=H, H=L).translate((L / 2.0, 0.0, 0.0))
    if F > 0.0:
        f_eff = min(F, B / 4.0, H / 3.0)
        s_in = BOX(s, L=B - 2.0 * f_eff, W=H - f_eff, H=L + 2.0).translate((L / 2.0, 0.0, f_eff / 2.0))
        s1.subtractFrom(s_in)
        s_in.erase()
        if FL > 0.0:
            fl_eff = min(FL, B / 4.0)
            s_fl1 = BOX(s, L=fl_eff, W=f_eff, H=L).translate((L / 2.0, B / 2.0 + fl_eff / 2.0 - f_eff, H / 2.0 - f_eff / 2.0))
            s_fl2 = BOX(s, L=fl_eff, W=f_eff, H=L).translate((L / 2.0, -(B / 2.0 + fl_eff / 2.0 - f_eff), H / 2.0 - f_eff / 2.0))
            s1.uniteWith(s_fl1)
            s_fl1.erase()
            s1.uniteWith(s_fl2)
            s_fl2.erase()
        if T == 1:
            cov_w = B + (2.0 * min(FL, B / 4.0) if FL > 0.0 else 0.0)
            s_cov = BOX(s, L=cov_w, W=f_eff, H=L).translate((L / 2.0, 0.0, H / 2.0 + f_eff / 2.0))
            s1.uniteWith(s_cov)
            s_cov.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (L, 0.0, 0.0))
