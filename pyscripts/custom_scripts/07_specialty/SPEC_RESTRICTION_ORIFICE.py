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

@activate(Group="Valve",
          TooltipShort=u"限流孔板 (HG/T 20570.15)",
          TooltipLong=u"HG/T 20570.15 对夹式管道限流孔板，含对中夹持外环、双侧密封凸台、孔板阶梯颈环与带标识铭牌的径向手柄",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="WF")
@group("MainDimensions", TooltipLong=u"限流孔板外径、夹持总厚与标识手柄尺寸")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道外径 D (mm, HG/T 20592 系列I)")
@param(L_FACE=LENGTH, TooltipShort=u"装配总厚", TooltipLong=u"限流孔板及密封面端至端总厚度 L (mm)", Ask4Dist=True)
@param(D_PLATE=LENGTH, TooltipShort=u"孔板外径", TooltipLong=u"对夹式孔板螺栓圆内对中外径 (mm, HG/T 20592 PN16)")
@param(H_TAG=LENGTH, TooltipShort=u"手柄顶高", TooltipLong=u"管道中心至标识手柄顶端高度 (mm)", Ask4Dist=True)
@param(W_TAG=LENGTH, TooltipShort=u"手柄宽度", TooltipLong=u"径向标识手柄及铭牌宽度 (mm)")
def SPEC_RESTRICTION_ORIFICE(
    s,
    D=60.3,
    L_FACE=12.0,
    D_PLATE=107.0,
    H_TAG=155.0,
    W_TAG=32.0,
    ID=u"SPEC_RESTRICTION_ORIFICE",
    **kw
):
    u"""HG/T 20570.15 限流孔板 (中心在原点, Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X, 手柄朝 +Z)。"""
    D = max(21.3, float(D))
    L_FACE = float(L_FACE)
    if L_FACE < 4.0:
        L_FACE = 4.0
    D_PLATE = max(D + 24.0, float(D_PLATE))
    H_TAG = float(H_TAG)
    if H_TAG < D_PLATE * 0.5 + 35.0:
        H_TAG = D_PLATE * 0.5 + 35.0
    W_TAG = max(20.0, float(W_TAG))

    half_l = L_FACE / 2.0
    r_pipe = D / 2.0
    r_plate = D_PLATE / 2.0
    r_rf = max(r_pipe + 6.0, r_plate * 0.84)
    core_t = max(3.0, L_FACE * 0.56)
    rf_t = max(1.5, (L_FACE - core_t) / 2.0)

    # 1. 中心对夹孔板主盘 + 双侧突面密封环 (实心端面使双端口精确贴合表面)
    o_main = CYLINDER(s, R=r_plate, H=core_t, O=0.0).rotateY(90.0).translate((-core_t / 2.0, 0.0, 0.0))

    o_rf1 = CYLINDER(s, R=r_rf, H=rf_t + 1.5, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_rf1)
    o_rf1.erase()

    o_rf2 = CYLINDER(s, R=r_rf, H=rf_t + 1.5, O=0.0).rotateY(90.0).translate((half_l - rf_t - 1.5, 0.0, 0.0))
    o_main.uniteWith(o_rf2)
    o_rf2.erase()

    # 外缘加强阶梯环（增强限流孔板与普通垫片的辨识度）
    o_collar = CYLINDER(s, R=r_plate + 3.0, H=max(2.5, core_t * 0.45), O=0.0).rotateY(90.0).translate((-max(2.5, core_t * 0.45) / 2.0, 0.0, 0.0))
    o_main.uniteWith(o_collar)
    o_collar.erase()

    # 2. 径向 (+Z) 加强柄颈 + 矩形参数铭牌 + 端部圆头吊孔凸台
    tab_t = max(4.0, min(core_t, 8.0))
    neck_w = W_TAG * 0.72
    tip_r = W_TAG * 0.50
    z_tip_c = H_TAG - tip_r
    stem_h = max(20.0, z_tip_c - (r_plate - 6.0))

    o_stem = CORNERBOX(s, L=tab_t, W=neck_w, H=stem_h).translate((-tab_t / 2.0, -neck_w / 2.0, r_plate - 6.0))
    o_main.uniteWith(o_stem)
    o_stem.erase()

    plate_h = max(24.0, min(48.0, stem_h * 0.65))
    o_tag = CORNERBOX(s, L=tab_t + 2.0, W=W_TAG, H=plate_h).translate((-(tab_t + 2.0) / 2.0, -W_TAG / 2.0, z_tip_c - plate_h))
    o_main.uniteWith(o_tag)
    o_tag.erase()

    o_tip = CYLINDER(s, R=tip_r, H=tab_t + 2.0, O=0.0).rotateY(90.0).translate((-(tab_t + 2.0) / 2.0, 0.0, z_tip_c))
    o_main.uniteWith(o_tip)
    o_tip.erase()

    o_main.setColor(155)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TAG', (0.0, 0.0, 0.0), (0.0, 0.0, H_TAG))
