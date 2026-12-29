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

@activate(Group="Equipment",
          TooltipShort=u"塔器圆筒/圆锥裙座 (NB/T 47065.5)",
          TooltipLong=u"NB/T 47065.5 塔式容器标准圆筒形与圆锥形裙式支座，含基础底环、上压环、地脚螺栓座板筋板、裙座人孔加强圈与引出管开孔包络",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"塔器裙座主要几何参数")
@param(D_TOP=LENGTH, TooltipShort=u"裙座顶径", TooltipLong=u"裙座顶部对接塔体直径 D_TOP (mm)")
@param(D_BOT=LENGTH, TooltipShort=u"裙座底径", TooltipLong=u"裙座底部筒体直径（圆筒型时等于 D_TOP）D_BOT (mm)")
@param(H_SKIRT=LENGTH, TooltipShort=u"裙座总高", TooltipLong=u"基础环底面至裙座顶缘高度 H_SKIRT (mm)", Ask4Dist=True)
@param(D_BASE=LENGTH, TooltipShort=u"基础环外径", TooltipLong=u"地脚螺栓基础环外径 D_BASE (mm)")
@param(T_SKIRT=LENGTH, TooltipShort=u"裙座壁厚", TooltipLong=u"裙座筒体壁厚 T_SKIRT (mm)")
def EQ_SUPPORT_SKIRT_NBT47065(
    s,
    D_TOP=1800.0,
    D_BOT=1800.0,
    H_SKIRT=3200.0,
    D_BASE=2150.0,
    T_SKIRT=16.0,
    ID=u"EQ_SUPPORT_SKIRT_NBT47065",
    **kw
):
    u"""塔器圆筒/圆锥裙座 (基础环底面在 Z=0, 顶面在 Z=H_SKIRT)。"""
    D_TOP = max(500.0, float(D_TOP))
    D_BOT = max(D_TOP, float(D_BOT))
    H_SKIRT = max(800.0, float(H_SKIRT))
    D_BASE = max(D_BOT + 150.0, float(D_BASE))
    T_SKIRT = max(8.0, min(60.0, float(T_SKIRT)))

    r_top = D_TOP / 2.0
    r_bot = D_BOT / 2.0
    r_base = D_BASE / 2.0
    r_in_ring = max(100.0, r_bot - 120.0)
    t_base = max(24.0, T_SKIRT * 1.6)
    h_chair = max(160.0, t_base * 6.0)

    # 1. 基础环 + 顶部压环
    o_main = CYLINDER(s, R=r_base, H=t_base, O=r_in_ring)
    o_ring = CYLINDER(s, R=r_base, H=18.0, O=r_bot - 20.0).translate((0.0, 0.0, h_chair))
    o_main.uniteWith(o_ring)
    o_ring.erase()

    # 2. 裙座筒体/圆锥体
    if abs(r_bot - r_top) < 1.0:
        o_sk = CYLINDER(s, R=r_top, H=H_SKIRT - t_base + 4.0, O=r_top - T_SKIRT).translate((0.0, 0.0, t_base - 4.0))
        o_main.uniteWith(o_sk)
        o_sk.erase()
    else:
        o_sk_out = CONE(s, R1=r_bot, R2=r_top, H=H_SKIRT - t_base + 4.0, E=0.0).translate((0.0, 0.0, t_base - 4.0))
        o_sk_in = CONE(s, R1=r_bot - T_SKIRT, R2=r_top - T_SKIRT, H=H_SKIRT - t_base + 12.0, E=0.0).translate((0.0, 0.0, t_base - 8.0))
        o_sk_out.subtractFrom(o_sk_in)
        o_sk_in.erase()
        o_main.uniteWith(o_sk_out)
        o_sk_out.erase()

    # 3. 地脚螺栓座板立筋（均布 8 处）
    for i in range(8):
        ang = i * 45.0
        o_rib = CORNERBOX(s, L=r_base - r_bot + 20.0, W=14.0, H=h_chair).translate((r_bot - 10.0, -7.0, t_base - 4.0)).rotateZ(ang)
        o_main.uniteWith(o_rib)
        o_rib.erase()

    # 4. 裙座人孔加强短节 (Z=H_SKIRT*0.35, +X 侧)
    z_mh = min(H_SKIRT - 450.0, max(600.0, H_SKIRT * 0.35))
    o_mh = CYLINDER(s, R=250.0, H=160.0, O=220.0).rotateY(90.0).translate((r_bot - 60.0, 0.0, z_mh))
    o_main.uniteWith(o_mh)
    o_mh.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, H_SKIRT), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_SKIRT', (0.0, 0.0, 0.0), (0.0, 0.0, H_SKIRT))
