# -*- coding: utf-8 -*-
import math
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange",
          TooltipShort=u"齿形组合垫 (HG/T 20611 PN100)",
          TooltipLong=u"HG/T 20611-2009 具有覆盖层的齿形组合垫，金属齿形骨架外覆石墨或 PTFE 层，适用于高温高压及临氢工况",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"齿形组合垫主要几何尺寸参数")
@param(D_IN=LENGTH, TooltipShort=u"垫片内径", TooltipLong=u"垫片内径 Di (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"垫片外径", TooltipLong=u"垫片外径 Do (mm)")
@param(T_G=LENGTH, TooltipShort=u"骨架厚度", TooltipLong=u"金属齿形骨架本体厚度 T (mm)，常用 3.0~4.0 mm", Ask4Dist=True)
@param(H_TOOTH=LENGTH, TooltipShort=u"齿高", TooltipLong=u"密封齿凸起高度 Ht (mm)，常用 0.8~1.0 mm")
@param(N_TOOTH=INT, TooltipShort=u"齿数", TooltipLong=u"径向同心密封齿数量，常用 3~6 道")
def GASKET_CAMPROFILE_20611(
    s,
    D_IN=61.0,
    D_OUT=107.0,
    T_G=3.5,
    H_TOOTH=0.9,
    N_TOOTH=4,
    ID=u"GASKET_CAMPROFILE_20611",
    **kw
):
    u"""HG/T 20611 齿形组合垫 (金属骨架 + 同心密封齿，Port 1 在 X=0，Port 2 在 X=T_G+2*H_TOOTH)。"""
    D_IN = max(10.0, float(D_IN))
    D_OUT = max(D_IN + 10.0, float(D_OUT))
    T_G = float(T_G)
    if T_G < 1.0:
        T_G = 1.0
    H_TOOTH = float(H_TOOTH)
    if H_TOOTH < 0.2:
        H_TOOTH = 0.2
    N_TOOTH = int(N_TOOTH)
    if N_TOOTH < 1:
        N_TOOTH = 1
    if N_TOOTH > 12:
        N_TOOTH = 12

    r_in = D_IN / 2.0
    r_out = D_OUT / 2.0

    # 1. 金属齿形骨架本体
    o_main = CYLINDER(s, R=r_out, H=T_G, O=r_in).rotateY(90.0).translate((H_TOOTH, 0.0, 0.0))

    # 2. 径向同心密封齿（上下各 N 道），按半径均布
    band = (r_out - r_in - 4.0) / N_TOOTH
    if band < 1.5:
        band = 1.5
    r_start = r_in + 2.0
    for i in range(N_TOOTH):
        r_mid = r_start + band * (i + 0.5)
        if r_mid + band * 0.25 > r_out:
            break
        r_tooth_out = min(r_out, r_mid + band * 0.25)
        r_tooth_in = max(r_in, r_mid - band * 0.25)
        o_tu = CYLINDER(s, R=r_tooth_out, H=H_TOOTH, O=r_tooth_in).rotateY(90.0).translate((T_G + H_TOOTH, 0.0, 0.0))
        o_main.uniteWith(o_tu)
        o_tu.erase()
        o_tl = CYLINDER(s, R=r_tooth_out, H=H_TOOTH, O=r_tooth_in).rotateY(90.0)
        o_main.uniteWith(o_tl)
        o_tl.erase()

    t_total = T_G + 2.0 * H_TOOTH
    o_main.setColor(34)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((t_total, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('T_G', (H_TOOTH, 0.0, 0.0), (H_TOOTH + T_G, 0.0, 0.0))
