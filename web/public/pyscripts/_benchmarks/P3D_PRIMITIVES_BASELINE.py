# -*- coding: utf-8 -*-
# P3D 基准脚本：覆盖 BOX / CYLINDER / CONE / TORUS 与并集、差集的基本组合，
# 用于建模内核回归和视口冒烟测试。inspect_script 按 P3D_ 前缀跳过，绝不进元件库。
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *


@activate(Group="Support",
          TooltipShort=u"内核基准测试座",
          TooltipLong=u"覆盖常用原语与布尔运算的建模内核基准件，仅用于回归测试",
          LengthUnit="mm",
          Ports=1)
@group("MainDimensions", TooltipLong=u"基准件主要尺寸")
@param(D=LENGTH, TooltipShort=u"中心孔径", TooltipLong=u"中心通孔直径")
@param(H=LENGTH, TooltipShort=u"总高", TooltipLong=u"底板底面至锥台顶面的高度", Ask4Dist=True)
@param(B=LENGTH, TooltipShort=u"底板宽", TooltipLong=u"矩形底板宽度")
@param(T=LENGTH, TooltipShort=u"底板厚", TooltipLong=u"矩形底板厚度")
def P3D_PRIMITIVES_BASELINE(s, D=60.0, H=180.0, B=160.0, T=16.0, ID=u"P3D_BASE", **kw):
    u"""基准测试座：底板 + 圆台 + 锥台 + 环形凸缘，中心通孔与四角螺栓孔。"""
    D = max(12.0, float(D))
    H = max(70.0, float(H))
    B = max(70.0, float(B))
    T = max(6.0, float(T))

    plate_l = B * 1.2
    r_bore = D / 2.0
    r_boss = max(r_bore + 6.0, B * 0.26)
    h_boss = max(20.0, (H - T) * 0.58)
    h_cone = max(12.0, (H - T) - h_boss)

    # 1. 矩形底板
    o_body = BOX(s, L=plate_l, W=B, H=T).translate((0.0, 0.0, T / 2.0))

    # 2. 中央圆台
    o_boss = CYLINDER(s, R=r_boss, H=h_boss, O=0.0).translate((0.0, 0.0, T))
    o_body.uniteWith(o_boss)
    o_boss.erase()

    # 3. 顶部锥台
    o_cone = CONE(s, R1=r_boss, R2=r_boss * 0.55, H=h_cone, E=0.0).translate(
        (0.0, 0.0, T + h_boss))
    o_body.uniteWith(o_cone)
    o_cone.erase()

    # 4. 圆台腰部环形凸缘
    o_ring = TORUS(s, R1=r_boss, R2=r_boss * 0.2).translate(
        (0.0, 0.0, T + h_boss * 0.45))
    o_body.uniteWith(o_ring)
    o_ring.erase()

    # 5. 中心通孔（贯穿底板与圆台）
    o_bore = CYLINDER(s, R=r_bore, H=H * 3.0, O=0.0).translate(
        (0.0, 0.0, -H * 0.5))
    o_body.subtractFrom(o_bore)
    o_bore.erase()

    # 6. 四角螺栓孔
    hole_r = max(4.0, B * 0.045)
    px = plate_l / 2.0 - B * 0.14
    py = B / 2.0 - B * 0.14
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            o_hole = CYLINDER(s, R=hole_r, H=T * 4.0, O=0.0).translate(
                (sx * px, sy * py, -T))
            o_body.subtractFrom(o_hole)
            o_hole.erase()

    s.setPoint((r_boss, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, H))
    return o_body
