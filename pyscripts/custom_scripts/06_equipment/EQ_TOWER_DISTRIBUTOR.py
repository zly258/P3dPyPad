# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

import math
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *


@activate(Group="Equipment",
          TooltipShort=u"塔内件液体分布器 (HG/T 21518)",
          TooltipLong=u"填料塔槽盘式液体分布器内件总成，含外支承托圈、主分液槽、多排二级布液槽、升气管防液帽及顶部进液防冲挡箱（中心基准 0 端口）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"液体分布器塔内径、槽盘高度、主副槽宽及升气管高度")
@param(D_TOWER=LENGTH, TooltipShort=u"塔内径", TooltipLong=u"填料塔筒体内径 Di (mm)")
@param(H_DIST=LENGTH, TooltipShort=u"分布器总高", TooltipLong=u"槽底至升气管防液帽顶面总高 H (mm)", Ask4Dist=True)
@param(H_TROUGH=LENGTH, TooltipShort=u"布液槽高度", TooltipLong=u"主分液槽与二级布液槽槽体高度 (mm)")
@param(N_TROUGH=INT, TooltipShort=u"二级槽排数", TooltipLong=u"平行二级布液槽数量")
@param(D_FEED=LENGTH, TooltipShort=u"进液口直径", TooltipLong=u"顶部中心进液防冲管外径 (mm)")
def EQ_TOWER_DISTRIBUTOR(
    s,
    D_TOWER=600.0,
    H_DIST=320.0,
    H_TROUGH=160.0,
    N_TROUGH=4,
    D_FEED=88.9,
    ID=u"EQ_TOWER_DISTRIBUTOR",
    **kw
):
    u"""填料塔槽盘式液体分布器总成 (0 端口中心基准，底面在 Z=0，顶面在 Z=H_DIST)。"""
    D_TOWER = max(400.0, float(D_TOWER))
    R = D_TOWER * 0.5
    H_DIST = max(220.0, float(H_DIST))
    H_TROUGH = max(100.0, min(H_DIST * 0.72, float(H_TROUGH)))
    n_tr = max(2, min(10, int(round(N_TROUGH))))
    D_FEED = max(48.0, min(D_TOWER * 0.25, float(D_FEED)))

    r_ring = R - 4.0
    ring_w = max(26.0, min(90.0, R * 0.10))
    ring_h = max(45.0, min(110.0, H_TROUGH * 0.55))

    # 1. 外围支承托圈 (Z: 0 -> ring_h)
    o_main = CYLINDER(s, R=r_ring, H=ring_h, O=max(40.0, r_ring - ring_w))

    # 2. 中央主分液槽（沿 X 轴贯通并接入外支承圈）
    w_prim = max(55.0, min(220.0, D_TOWER * 0.10))
    l_prim = max(200.0, (r_ring - ring_w * 0.35) * 2.0)
    o_prim = CORNERBOX(s, L=l_prim, W=w_prim, H=H_TROUGH).translate((-l_prim * 0.5, -w_prim * 0.5, 0.0))
    o_main.uniteWith(o_prim)
    o_prim.erase()

    # 3. N_TROUGH 条平行二级布液槽（沿 Y 轴正交跨越主槽并接入外支承圈）
    w_sec = max(32.0, min(110.0, D_TOWER * 0.055))
    h_sec = max(80.0, H_TROUGH * 0.85)
    span_x = (r_ring - ring_w * 0.6) * 1.48
    for i in range(n_tr):
        frac = (float(i) + 0.5) / float(n_tr) - 0.5
        tx = frac * span_x
        chord_half = math.sqrt(max(400.0, (r_ring - ring_w * 0.35) ** 2 - tx * tx))
        o_sec = CORNERBOX(s, L=w_sec, W=2.0 * chord_half, H=h_sec).translate((tx - w_sec * 0.5, -chord_half, 0.0))
        o_main.uniteWith(o_sec)
        o_sec.erase()

    # 4. 升气管与防液帽（对称布置在二级槽之间，底部与主槽顶/支承梁连接保证单实体）
    r_riser = max(24.0, min(95.0, D_TOWER * 0.048))
    z_hat = H_DIST - max(18.0, H_DIST * 0.07)
    h_riser = max(80.0, z_hat + 6.0)
    r_hat = r_riser * 1.32
    y_riser = min(r_ring * 0.48, max(w_prim * 0.5 + r_riser + 20.0, R * 0.36))
    for sy in (-1.0, 1.0):
        # 横向连接梁将升气管与主槽稳固连成单实体
        o_tie = CORNERBOX(s, L=l_prim * 0.72, W=max(16.0, w_sec * 0.45), H=max(24.0, ring_h * 0.5)).translate(
            (-l_prim * 0.36, sy * y_riser - max(8.0, w_sec * 0.225), 0.0)
        )
        o_main.uniteWith(o_tie)
        o_tie.erase()

        for sx in (-0.28, 0.28):
            rx = sx * (r_ring * 1.2)
            o_ris = CYLINDER(s, R=r_riser, H=h_riser, O=0.0).translate((rx, sy * y_riser, 0.0))
            o_main.uniteWith(o_ris)
            o_ris.erase()
            o_hat = CYLINDER(s, R=r_hat, H=max(18.0, H_DIST - z_hat), O=0.0).translate((rx, sy * y_riser, z_hat))
            o_main.uniteWith(o_hat)
            o_hat.erase()

    # 5. 中心顶部进液防冲箱与进液短节（顶部对齐 Z = H_DIST）
    r_feed = D_FEED * 0.5
    o_fbox = CORNERBOX(s, L=w_prim * 1.45, W=w_prim * 1.45, H=H_TROUGH * 1.05).translate(
        (-w_prim * 0.725, -w_prim * 0.725, 0.0)
    )
    o_main.uniteWith(o_fbox)
    o_fbox.erase()
    o_fpipe = CYLINDER(s, R=r_feed, H=H_DIST - H_TROUGH * 0.6, O=0.0).translate((0.0, 0.0, H_TROUGH * 0.6))
    o_main.uniteWith(o_fpipe)
    o_fpipe.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, H_DIST), (0.0, 0.0, 1.0))
    s.setLinearDimension('D_TOWER', (-R, 0.0, 0.0), (R, 0.0, 0.0))
    s.setLinearDimension('H_DIST', (0.0, 0.0, 0.0), (0.0, 0.0, H_DIST))
