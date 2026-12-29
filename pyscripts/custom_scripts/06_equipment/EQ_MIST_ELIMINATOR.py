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
          TooltipShort=u"丝网除沫器 (HG/T 21586)",
          TooltipLong=u"HG/T 21586 抽屉式丝网除沫器，含丝网块、上下格栅与支撑圈，安装于塔器顶部或容器气相出口以分离雾滴",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"丝网除沫器主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"塔内径", TooltipLong=u"塔器筒体内径 Di (mm)")
@param(H_MESH=LENGTH, TooltipShort=u"丝网层厚", TooltipLong=u"丝网块总厚度 H (mm)，常用 100~150", Ask4Dist=True)
@param(T_GRID=LENGTH, TooltipShort=u"格栅厚度", TooltipLong=u"上下格栅扁钢厚度 (mm)")
@param(W_BAR=LENGTH, TooltipShort=u"格栅扁钢宽", TooltipLong=u"格栅扁钢高度 / 栅隙宽度 (mm)")
@param(N_SEG=INT, TooltipShort=u"分块数", TooltipLong=u"丝网分块（抽屉）数量，便于人孔装入")
def EQ_MIST_ELIMINATOR(
    s,
    D=1200.0,
    H_MESH=120.0,
    T_GRID=25.0,
    W_BAR=40.0,
    N_SEG=4,
    ID=u"EQ_MIST_ELIMINATOR",
    **kw
):
    u"""丝网除沫器 (丝网层中心在 Z=0，上下格栅夹持)。"""
    D = max(200.0, float(D))
    R = D / 2.0
    H_MESH = max(40.0, float(H_MESH))
    T_GRID = max(10.0, float(T_GRID))
    W_BAR = max(15.0, float(W_BAR))
    N_SEG = int(N_SEG)
    if N_SEG < 1:
        N_SEG = 1
    if N_SEG > 8:
        N_SEG = 8

    r_mesh = R - 6.0
    t_total = H_MESH + 2.0 * T_GRID

    # 1. 丝网层（多片丝网叠加的同心薄环，表现丝网块分层）
    n_layer = 3
    layer_t = H_MESH / n_layer
    o_main = None
    for i in range(n_layer):
        z0 = -H_MESH / 2.0 + layer_t * i
        r_l = r_mesh - (2.0 if (i % 2 == 1) else 0.0)
        o_lay = CYLINDER(s, R=r_l, H=layer_t * 0.92, O=0.0).translate((0.0, 0.0, z0 + layer_t * 0.04))
        if o_main is None:
            o_main = o_lay
        else:
            o_main.uniteWith(o_lay)
            o_lay.erase()

    # 2. 上下格栅（扁钢纵横交错，用同心环 + 径向条近似）
    for sz in (-1.0, 1.0):
        z_g = (H_MESH / 2.0) if sz > 0 else (-H_MESH / 2.0 - T_GRID)
        # 格栅同心环
        n_ring = int(r_mesh / W_BAR)
        if n_ring < 1:
            n_ring = 1
        for ir in range(1, n_ring + 1):
            rr = W_BAR * ir - T_GRID * 0.3
            if rr > r_mesh:
                break
            o_ring = CYLINDER(s, R=rr + T_GRID * 0.3, H=T_GRID, O=rr - T_GRID * 0.3).translate((0.0, 0.0, z_g))
            o_main.uniteWith(o_ring)
            o_ring.erase()
        # 径向扁钢条
        n_rad = max(4, N_SEG * 2)
        bar_l = r_mesh
        for i in range(n_rad):
            ang = 360.0 / n_rad * i
            o_bar = CORNERBOX(s, L=bar_l, W=T_GRID * 0.6, H=T_GRID).translate(
                (0.0, -T_GRID * 0.3, z_g))
            o_bar.rotateZ(ang)
            o_main.uniteWith(o_bar)
            o_bar.erase()

    # 3. 外支撑圈（与塔壁焊接）
    for sz in (-1.0, 1.0):
        z_s = (H_MESH / 2.0) if sz > 0 else (-H_MESH / 2.0 - T_GRID)
        o_sup = CYLINDER(s, R=R - 1.0, H=T_GRID * 0.8, O=r_mesh - 2.0).translate((0.0, 0.0, z_s))
        o_main.uniteWith(o_sup)
        o_sup.erase()

    # 4. 分块隔板（抽屉式除沫器的分块挡板）
    if N_SEG > 1:
        bar_l2 = r_mesh * 1.9
        for i in range(N_SEG):
            ang = 360.0 / N_SEG * i
            o_div = CORNERBOX(s, L=bar_l2, W=T_GRID * 0.5, H=H_MESH).translate(
                (-bar_l2 / 2.0, -T_GRID * 0.25, -H_MESH / 2.0))
            o_div.rotateZ(ang)
            o_main.uniteWith(o_div)
            o_div.erase()

    o_main.setColor(155)

    # v3 refinement: mist eliminator peripheral clamp ring
    _v3_mr = D * 0.5
    _v3_mring = CYLINDER(s, R=_v3_mr * 1.02, H=max(16.0, H_MESH * 0.16), O=_v3_mr * 0.95).translate((0.0, 0.0, H_MESH * 0.42))
    _v3_mring.setColor(253)

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension('D', (-R, 0.0, 0.0), (R, 0.0, 0.0))
    s.setLinearDimension('H_MESH', (R - 20.0, 0.0, -H_MESH / 2.0), (R - 20.0, 0.0, H_MESH / 2.0))
