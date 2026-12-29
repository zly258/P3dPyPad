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
          TooltipShort=u"塔内件收集/再分布器 (HG/T 21518)",
          TooltipLong=u"填料塔液体收集再分布器内件总成，含外围集液支承裙圈、上部斜叶片集液盘与升气管防液帽、中央集液混合槽及下部二次布液槽盘（中心基准 0 端口）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"收集再分布器塔内径、总高、集液盘高及布液槽排数")
@param(D_TOWER=LENGTH, TooltipShort=u"塔内径", TooltipLong=u"填料塔筒体内径 Di (mm)")
@param(H_TOTAL=LENGTH, TooltipShort=u"总成高度", TooltipLong=u"下部再分布槽底面至上部集液防液帽顶面总高 H (mm)", Ask4Dist=True)
@param(H_COLL=LENGTH, TooltipShort=u"集液段高度", TooltipLong=u"上部液体收集盘与升气管段高度 (mm)")
@param(N_TROUGH=INT, TooltipShort=u"再分布槽数", TooltipLong=u"下部平行再分布布液槽排数")
def EQ_TOWER_COLLECTOR_REDISTRIBUTOR(
    s,
    D_TOWER=600.0,
    H_TOTAL=460.0,
    H_COLL=200.0,
    N_TROUGH=4,
    ID=u"EQ_TOWER_COLLECTOR_REDISTRIBUTOR",
    **kw
):
    u"""填料塔液体收集/再分布器总成 (0 端口中心基准，底面在 Z=0，顶面在 Z=H_TOTAL)。"""
    D_TOWER = max(400.0, float(D_TOWER))
    R = D_TOWER * 0.5
    H_TOTAL = max(320.0, float(H_TOTAL))
    H_COLL = max(120.0, min(H_TOTAL * 0.58, float(H_COLL)))
    n_tr = max(2, min(10, int(round(N_TROUGH))))

    r_ring = R - 4.0
    ring_w = max(28.0, min(95.0, R * 0.11))
    h_redist = H_TOTAL - H_COLL

    # 1. 外围连续支承/集液壁圈 (Z: 0 -> H_TOTAL * 0.86)
    o_main = CYLINDER(s, R=r_ring, H=H_TOTAL * 0.86, O=max(40.0, r_ring - ring_w))

    # 2. 下部二次再分布层 (Z: 0 -> h_redist * 0.72): 中央主混液槽 + N_TROUGH 条平行再分布槽
    h_pan = max(80.0, h_redist * 0.65)
    w_sump = max(65.0, min(240.0, D_TOWER * 0.12))
    l_sump = max(200.0, (r_ring - ring_w * 0.35) * 2.0)
    o_sump = CORNERBOX(s, L=l_sump, W=w_sump, H=h_pan).translate((-l_sump * 0.5, -w_sump * 0.5, 0.0))
    o_main.uniteWith(o_sump)
    o_sump.erase()

    w_sec = max(30.0, min(105.0, D_TOWER * 0.052))
    span_x = (r_ring - ring_w * 0.6) * 1.48
    for i in range(n_tr):
        frac = (float(i) + 0.5) / float(n_tr) - 0.5
        tx = frac * span_x
        chord_half = math.sqrt(max(400.0, (r_ring - ring_w * 0.35) ** 2 - tx * tx))
        o_sec = CORNERBOX(s, L=w_sec, W=2.0 * chord_half, H=h_pan * 0.82).translate((tx - w_sec * 0.5, -chord_half, 0.0))
        o_main.uniteWith(o_sec)
        o_sec.erase()

    # 3. 中部集液隔板与下液导流箱（连接上下两层，保证单实体且形成收集再分布阶梯轮廓）
    z_deck = h_redist
    t_deck = max(22.0, min(55.0, H_TOTAL * 0.06))
    o_deck = CYLINDER(s, R=r_ring - 2.0, H=t_deck, O=max(35.0, r_ring * 0.22)).translate((0.0, 0.0, z_deck - t_deck * 0.5))
    o_main.uniteWith(o_deck)
    o_deck.erase()

    # 中心混液下液箱（自集液盘向下联通至下部主混液槽）
    o_down = CORNERBOX(s, L=w_sump * 1.35, W=w_sump * 1.35, H=z_deck - h_pan * 0.4 + t_deck).translate(
        (-w_sump * 0.675, -w_sump * 0.675, h_pan * 0.4)
    )
    o_main.uniteWith(o_down)
    o_down.erase()

    # 4. 上部集液升气管与防液帽 (Z: z_deck -> H_TOTAL)
    r_ch = max(32.0, min(115.0, D_TOWER * 0.055))
    t_hat = max(18.0, H_COLL * 0.12)
    z_hat = H_TOTAL - t_hat
    h_ch = max(60.0, z_hat - z_deck + 12.0)
    r_hat = r_ch * 1.35
    pos_r = min(r_ring - ring_w - r_ch * 0.6, R * 0.52)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx = sx * pos_r * 0.68
            cy = sy * pos_r * 0.68
            o_ch = CYLINDER(s, R=r_ch, H=h_ch, O=0.0).translate((cx, cy, z_deck - 6.0))
            o_main.uniteWith(o_ch)
            o_ch.erase()
            o_ht = CYLINDER(s, R=r_hat, H=t_hat, O=0.0).translate((cx, cy, z_hat))
            o_main.uniteWith(o_ht)
            o_ht.erase()

    # 顶部集液防溅连接梁（横跨两排升气管防液帽，确保单实体融合）
    bar_w = max(16.0, w_sec * 0.45)
    bar_l = max(120.0, pos_r * 1.36)
    for sy in (-1.0, 1.0):
        o_bar = CORNERBOX(s, L=bar_l, W=bar_w, H=t_hat * 0.8).translate(
            (-bar_l * 0.5, sy * pos_r * 0.68 - bar_w * 0.5, z_hat)
        )
        o_main.uniteWith(o_bar)
        o_bar.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension('D_TOWER', (-R, 0.0, 0.0), (R, 0.0, 0.0))
    s.setLinearDimension('H_TOTAL', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOTAL))
