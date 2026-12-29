# -*- coding: utf-8 -*-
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
          TooltipShort=u"外浮顶立式储罐 (API 650 / GB 50341)",
          TooltipLong=u"API 650 / GB 50341 大型外浮顶立式钢制储罐工程包络模型，含平底边缘环、敞口罐壁、顶部抗风圈与加强圈、浮船式外浮顶、罐底人孔及顶部量油平台（0 端口中心基准）",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"外浮顶储罐直径、罐壁高度、浮顶标高及抗风圈包络尺寸")
@param(D=LENGTH, TooltipShort=u"储罐公称直径", TooltipLong=u"外浮顶储罐罐体公称直径 D (mm)")
@param(H_SHELL=LENGTH, TooltipShort=u"罐壁总高", TooltipLong=u"罐底至顶包边角钢罐壁高度 H (mm)", Ask4Dist=True)
@param(H_ROOF=LENGTH, TooltipShort=u"浮顶标高", TooltipLong=u"浮顶浮船顶面距罐底标高 (mm)", Ask4Dist=True)
@param(W_GIRDER=LENGTH, TooltipShort=u"抗风圈宽度", TooltipLong=u"顶部抗风圈/走道环径向伸出宽度 (mm)")
@param(H_PONTOON=LENGTH, TooltipShort=u"浮船高度", TooltipLong=u"外浮顶环形浮船截面高度 (mm)")
def EQ_STORAGE_TANK_FLOATING(
    s,
    D=8000.0,
    H_SHELL=10000.0,
    H_ROOF=8200.0,
    W_GIRDER=650.0,
    H_PONTOON=550.0,
    ID=u"EQ_STORAGE_TANK_FLOATING",
    **kw
):
    u"""API 650 / GB 50341 外浮顶立式储罐 (0 端口中心基准，罐底底面在 Z=0，+Z 向上)。"""
    D = max(4000.0, float(D))
    R_V = D * 0.5
    H_SHELL = max(4000.0, float(H_SHELL))
    H_PONTOON = max(300.0, min(1200.0, float(H_PONTOON)))
    H_ROOF = max(H_PONTOON + 1200.0, min(H_SHELL - 400.0, float(H_ROOF)))
    W_GIRDER = max(350.0, min(1500.0, float(W_GIRDER)))

    t_bot = max(60.0, min(180.0, D * 0.004))
    t_wall = max(120.0, min(420.0, D * 0.012))
    r_inner = max(1000.0, R_V - t_wall)

    # 1. 罐底边缘环板 + 实心下部罐体至浮顶底面 + 敞口上部环形罐壁（呈现外浮顶凹井特征）
    o_main = CYLINDER(s, R=R_V + max(120.0, D * 0.008), H=t_bot, O=0.0)

    z_deck_bot = H_ROOF - H_PONTOON * 0.65
    o_lower = CYLINDER(s, R=R_V, H=z_deck_bot, O=0.0).translate((0.0, 0.0, t_bot * 0.5))
    o_main.uniteWith(o_lower)
    o_lower.erase()

    # 上部敞口罐壁（由浮顶底面延伸至 H_SHELL）
    upper_h = max(400.0, H_SHELL - z_deck_bot + 100.0)
    o_upper = CYLINDER(s, R=R_V, H=upper_h, O=r_inner).translate((0.0, 0.0, z_deck_bot - 100.0))
    o_main.uniteWith(o_upper)
    o_upper.erase()

    # 2. 外浮顶环形浮船（与罐壁内侧整体相连保证单实体）+ 中心单盘与检修罩
    w_pontoon = max(900.0, min(3200.0, R_V * 0.22))
    o_pontoon = CYLINDER(s, R=R_V - t_wall * 0.35, H=H_PONTOON, O=max(600.0, r_inner - w_pontoon)).translate(
        (0.0, 0.0, H_ROOF - H_PONTOON)
    )
    o_main.uniteWith(o_pontoon)
    o_pontoon.erase()

    # 中心盘排水井/量油导向柱凸台
    r_hub = max(450.0, min(1400.0, R_V * 0.08))
    o_hub = CYLINDER(s, R=r_hub, H=H_PONTOON * 0.85, O=0.0).translate((0.0, 0.0, z_deck_bot - 50.0))
    o_main.uniteWith(o_hub)
    o_hub.erase()

    # 3. 顶部抗风圈走道（距罐顶约 1000 mm）与中部加强圈
    z_girder = H_SHELL - max(850.0, min(1400.0, H_SHELL * 0.08))
    h_girder = max(140.0, min(320.0, D * 0.008))
    o_girder = CYLINDER(s, R=R_V + W_GIRDER, H=h_girder, O=r_inner).translate((0.0, 0.0, z_girder))
    o_main.uniteWith(o_girder)
    o_girder.erase()

    # 顶部包边角钢环
    o_top_ring = CYLINDER(s, R=R_V + max(100.0, W_GIRDER * 0.22), H=h_girder * 0.8, O=r_inner).translate(
        (0.0, 0.0, H_SHELL - h_girder * 0.8)
    )
    o_main.uniteWith(o_top_ring)
    o_top_ring.erase()

    # 4. 罐壁下部清扫/人孔凸台 (+X) 与顶部转动梯入口平台块 (+Y)
    mh_r = max(320.0, min(500.0, D * 0.02))
    mh_ext = max(380.0, min(650.0, D * 0.025))
    o_mh = CYLINDER(s, R=mh_r, H=mh_ext + t_wall, O=0.0).rotateY(90.0).translate((R_V - t_wall, 0.0, max(900.0, mh_r * 2.2)))
    o_main.uniteWith(o_mh)
    o_mh.erase()
    o_mh_fl = CYLINDER(s, R=mh_r * 1.24, H=max(60.0, mh_r * 0.18), O=0.0).rotateY(90.0).translate(
        (R_V + mh_ext - max(60.0, mh_r * 0.18), 0.0, max(900.0, mh_r * 2.2))
    )
    o_main.uniteWith(o_mh_fl)
    o_mh_fl.erase()

    plat_l = max(1400.0, min(2800.0, D * 0.09))
    plat_w = max(900.0, W_GIRDER * 1.35)
    o_plat = CORNERBOX(s, L=plat_l, W=plat_w + t_wall, H=h_girder * 1.1).translate(
        (-plat_l * 0.5, R_V - t_wall, z_girder)
    )
    o_main.uniteWith(o_plat)
    o_plat.erase()

    o_main.setColor(155)
    s.setPoint((R_V + mh_ext, 0.0, max(900.0, mh_r * 2.2)), (1.0, 0.0, 0.0))
    s.setLinearDimension('D', (-R_V, 0.0, 0.0), (R_V, 0.0, 0.0))
    s.setLinearDimension('H_SHELL', (0.0, 0.0, 0.0), (0.0, 0.0, H_SHELL))
    s.setLinearDimension('H_ROOF', (0.0, 0.0, 0.0), (0.0, 0.0, H_ROOF))
