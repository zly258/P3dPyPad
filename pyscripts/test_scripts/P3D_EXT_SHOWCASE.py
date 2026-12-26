# -*- coding: utf-8 -*-
"""P3D_EXT_SHOWCASE — p3d_cad_ext 高级扩展外形综合展示测试脚本。

集中展示纯 Python 增强库 p3d_cad_ext 的全部高频造型能力：
  1. flange_ring        —— 带倒角/RF凸面/均布螺栓孔法兰盘
  2. rounded_slot_plate —— 圆角腰形长圆孔连接板
  3. rib_plate          —— 斜切三角形加强筋板
  4. chamfered_box      —— 四角 45° 倒角矩形块
  5. hex_prism          —— 正六棱柱（螺母/螺栓头）
  6. pipe_sweep         —— 3D 折线圆管 + 拐角圆弧扫掠
  7. revolve_profile    —— (r, z) 母线叠拼光滑回转体
  8. loft_chain         —— ELLIPSE + LOFT 双/多截面放样
  9. transition_box_round —— 天圆地方偏心/空心过渡件
 10. frustum_rect       —— 矩形四棱台过渡件
 11. helical_sweep_approx —— 螺旋管/弹簧近似扫掠

颜色采用明亮真实的工程材质 ACI 色值（避免暗灰/死黑）：
  - 9 / 254 : 亮不锈钢银灰 / 浅银白
  - 152     : 工业天蓝（法兰/阀门）
  - 144     : 浅钴蓝（过渡件/风管）
  - 40      : 黄铜/青铜（回转体/螺母）
  - 30      : 安全亮橙（弯管扫掠）
  - 92      : 工业草绿（螺旋弹簧）
"""

from __future__ import division

from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *

from p3d_cad_ext import (
    align_min_z,
    chamfered_box,
    flange_ring,
    frustum_rect,
    helical_sweep_approx,
    hex_prism,
    loft_chain,
    pipe_sweep,
    polar_array,
    revolve_profile,
    rib_plate,
    rounded_box,
    rounded_slot_plate,
    transition_box_round,
    unite_all,
)


@activate(
    Group="Support",
    TooltipShort="p3d_cad_ext 高级扩展外形展示",
    TooltipLong="集中展示基于 pyvariant 封装的高级参数化造型（法兰/倒角/筋板/3D弯管扫掠/回转体/放样/天圆地方/棱台/螺旋）",
    LengthUnit="mm",
    Ports="1",
)
@group("MainDimensions")
@param(SPAN_X=LENGTH, TooltipShort="展台横向间距")
@param(SPAN_Y=LENGTH, TooltipShort="展台纵向间距")
@param(BASE_T=LENGTH, TooltipShort="底板厚度")
@param(FLG_OD=LENGTH, TooltipShort="示例法兰外径")
@param(FLG_ID=LENGTH, TooltipShort="示例法兰通径")
@param(FLG_PCD=LENGTH, TooltipShort="示例法兰螺栓节圆直径")
@param(PIPE_OD=LENGTH, TooltipShort="示例弯管扫掠外径")
@param(SCALE=LENGTH, TooltipShort="整体外形缩放系数(1.0=默认)")
def P3D_EXT_SHOWCASE(
    s,
    SPAN_X=260.0,
    SPAN_Y=260.0,
    BASE_T=12.0,
    FLG_OD=190.0,
    FLG_ID=90.0,
    FLG_PCD=150.0,
    PIPE_OD=34.0,
    SCALE=1.0,
    ID="P3D_EXT_SHOWCASE",
    **kw
):
    k = max(0.3, float(SCALE))
    sx = float(SPAN_X) * k
    sy = float(SPAN_Y) * k
    bt = max(4.0, float(BASE_T) * k)

    # 明亮工程展台圆角底板（浅银灰，避免暗色）
    base = rounded_box(s, sx * 3.85, sy * 2.15, bt, r=28.0 * k, anchor="bottom")
    base.setColor(254)

    z0 = bt
    # 排布 4 列 × 2 行网格坐标
    cols = [-1.5 * sx, -0.5 * sx, 0.5 * sx, 1.5 * sx]
    rows = [0.52 * sy, -0.52 * sy]

    # 1. [上左1] 带倒角、RF 凸面、8 孔螺栓阵列法兰盘（工业天蓝）
    flg = flange_ring(
        s,
        od=float(FLG_OD) * k,
        id=float(FLG_ID) * k,
        t=24.0 * k,
        pcd=float(FLG_PCD) * k,
        bolt_d=18.0 * k,
        bolt_n=8,
        rf_od=float(FLG_ID + 38.0) * k,
        rf_h=4.0 * k,
        chamfer=3.0 * k,
    )
    flg.translate((cols[0], rows[0], z0))
    flg.setColor(152)

    # 2. [上左2] 四角圆角 + 腰形长圆孔连接板 + 4 块加强筋板（亮不锈钢 + 浅钢蓝）
    slot_p = rounded_slot_plate(
        s,
        dx=185.0 * k,
        dy=135.0 * k,
        t=18.0 * k,
        slot_len=92.0 * k,
        slot_w=28.0 * k,
        corner_r=22.0 * k,
    )
    slot_p.translate((cols[1], rows[0], z0))
    slot_p.setColor(9)

    # 加强筋圆周阵列（黄铜色高对比）
    ribs = polar_array(
        s,
        lambda h: rib_plate(h, length=52.0 * k, height=62.0 * k, thickness=10.0 * k),
        count=4,
        radius=26.0 * k,
        start_deg=45.0,
        axis="Z",
    )
    ribs.translate((cols[1], rows[0], z0 + 18.0 * k))
    ribs.setColor(40)

    # 3. [上右2] 3D 折线圆管 + 拐角圆弧扫掠（安全亮橙）
    pipe_pts = [
        (-72.0 * k, -55.0 * k, 0.0),
        (-72.0 * k, 45.0 * k, 0.0),
        (-72.0 * k, 45.0 * k, 118.0 * k),
        (55.0 * k, 45.0 * k, 118.0 * k),
        (55.0 * k, -50.0 * k, 65.0 * k),
    ]
    sw = pipe_sweep(s, pipe_pts, od=float(PIPE_OD) * k, bend_r=36.0 * k, id=float(PIPE_OD) * 0.65 * k)
    align_min_z(sw, z0)
    sw.translate((cols[2], rows[0], 0.0))
    sw.setColor(30)

    # 4. [上右1] (r, z) 母线叠拼回转体（阀门/阶梯套筒，黄铜色）
    rz_pts = [
        (36.0 * k, 0.0),
        (68.0 * k, 0.0),
        (68.0 * k, 22.0 * k),
        (46.0 * k, 34.0 * k),
        (46.0 * k, 72.0 * k),
        (64.0 * k, 88.0 * k),
        (64.0 * k, 116.0 * k),
        (32.0 * k, 134.0 * k),
        (32.0 * k, 152.0 * k),
    ]
    rev = revolve_profile(s, rz_pts, r_inner=20.0 * k)
    rev.translate((cols[3], rows[0], z0))
    rev.setColor(40)

    # 5. [下左1] 四角 45° 倒角箱体 + 顶部六角螺母（浅银灰 + 亮黄铜）
    cbox = chamfered_box(s, dx=165.0 * k, dy=125.0 * k, dz=72.0 * k, c=22.0 * k, anchor="bottom")
    cbox.translate((cols[0], rows[1], z0))
    cbox.setColor(253)

    nut = hex_prism(s, across_flats=68.0 * k, h=36.0 * k, anchor="bottom")
    nut.translate((cols[0], rows[1], z0 + 72.0 * k))
    nut.setColor(42)

    # 6. [下左2] 原生 ELLIPSE + LOFT 链式变截面放样（浅海蓝，保持长轴同向避免 AcDbEllipse 起点跳变）
    loft_obj = loft_chain(
        s,
        [
            {"r1": 74.0 * k, "r2": 42.0 * k, "z": 0.0},
            {"r1": 62.0 * k, "r2": 52.0 * k, "z": 78.0 * k},
            {"r1": 52.0 * k, "r2": 52.0 * k, "z": 146.0 * k},
        ],
    )
    if loft_obj is not None:
        loft_obj.translate((cols[1], rows[1], z0))
        loft_obj.setColor(144)

    # 7. [下右2] 天圆地方空心过渡件（工业天蓝）
    tr = transition_box_round(
        s, L=168.0 * k, W=132.0 * k, H=115.0 * k, R=52.0 * k, ecc=18.0 * k, wall_t=6.0 * k
    )
    tr.translate((cols[2], rows[1], z0))
    tr.setColor(150)

    # 8. [下右1] 矩形四棱台 + 螺旋管近似扫掠（亮青蓝 + 工业草绿）
    fr = frustum_rect(
        s, L1=160.0 * k, W1=120.0 * k, H=62.0 * k, L2=98.0 * k, W2=76.0 * k, wall_t=5.0 * k
    )
    fr.translate((cols[3], rows[1], z0))
    fr.setColor(142)

    coil = helical_sweep_approx(
        s, major_r=38.0 * k, pitch=28.0 * k, turns=2.5, tube_d=14.0 * k, segs_per_turn=28
    )
    if coil is not None:
        align_min_z(coil, z0 + 62.0 * k)
        coil.translate((cols[3], rows[1], 0.0))
        coil.setColor(92)

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))


if __name__ == "__main__":
    pass
