# -*- coding: utf-8 -*-
# CD-ZD2010 309 六角螺母（兼容 310 六角薄螺母）：正六棱柱外廓（圆柱切6个平面）+ 中心螺纹孔 + 端面微倒角
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Support", TooltipShort="309六角螺母", TooltipLong="CD-ZD2010 309/310 六角螺母与薄螺母", LengthUnit="mm", Ports="1")
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(Hex_S=LENGTH, TooltipShort="对边宽", TooltipLong="六角对边宽度 S", Ask4Dist=True)
@param(H=LENGTH, TooltipShort="螺母高", TooltipLong="螺母厚度 m")
@param(Thread_d=LENGTH, TooltipShort="公称径", TooltipLong="螺纹公称直径 D")
def ZD_309(s, Hex_S=24.0, H=14.8, Thread_d=16.0, ID=u"ZD_309", **kw):
    Hex_S = float(Hex_S); H = float(H); Thread_d = float(Thread_d)
    if Thread_d < 6.0: Thread_d = 12.0
    if Hex_S < Thread_d * 1.2: Hex_S = Thread_d * 1.5
    if H < 3.0: H = max(4.0, Thread_d * 0.5)

    # 1. 外接圆柱（半径 e/2 = S/sqrt(3)），切去6个正六边平面形成标准六角柱
    r_circ = Hex_S / 1.7320508
    o1 = CYLINDER(s, R=r_circ, H=H, O=0.0)
    cut_t = Hex_S * 0.6
    cut_w = Hex_S * 1.4
    cut_h = H + 4.0
    dist = Hex_S * 0.5 + cut_t * 0.5
    for ang_deg in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0):
        rad = radians(ang_deg)
        o_cut = BOX(s, L=cut_w, W=cut_h, H=cut_t).rotateZ(ang_deg).translate(
            (dist * cos(rad), dist * sin(rad), H * 0.5)
        )
        o1.subtractFrom(o_cut); o_cut.erase()

    # 2. 中心螺纹通孔（略小于公称径表现内螺纹轮廓）
    o_bore = CYLINDER(s, R=Thread_d * 0.45, H=H + 6.0, O=0.0).translate((0.0, 0.0, -3.0))
    o1.subtractFrom(o_bore); o_bore.erase()

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, H))
