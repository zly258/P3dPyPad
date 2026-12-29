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
          TooltipShort=u"流化床干燥机 (Fluid Bed Dryer)",
          TooltipLong=u"《化工设备设计全书·干燥设备》卧式/箱式流化床干燥机，含气体分布板下风室、流化床主体、上部扩大分离室、布袋除尘顶盖、支腿及热风/进料/出料/尾气接管",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"流化床干燥机主要几何参数")
@param(L_BED=LENGTH, TooltipShort=u"床体长度", TooltipLong=u"流化床主箱体长度 L_BED (mm)", Ask4Dist=True)
@param(W_BED=LENGTH, TooltipShort=u"床体宽度", TooltipLong=u"流化床主箱体宽度 W_BED (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"设备总高", TooltipLong=u"支腿底面至顶盖尾气口法兰面总高 H_TOT (mm)", Ask4Dist=True)
@param(D_AIR=LENGTH, TooltipShort=u"热风口外径", TooltipLong=u"热风进口接管外径 D_AIR (mm)")
@param(D_EXH=LENGTH, TooltipShort=u"尾气口外径", TooltipLong=u"顶部尾气出口接管外径 D_EXH (mm)")
@param(D_MAT=LENGTH, TooltipShort=u"物料口外径", TooltipLong=u"进出料口接管外径 D_MAT (mm)")
def EQ_DRYER_FLUID_BED(
    s,
    L_BED=4200.0,
    W_BED=1400.0,
    H_TOT=3200.0,
    D_AIR=323.9,
    D_EXH=406.4,
    D_MAT=219.1,
    ID=u"EQ_DRYER_FLUID_BED",
    **kw
):
    u"""流化床干燥机 (底面 Z=0, 床体沿 X 轴对称)。"""
    L_BED = max(1800.0, float(L_BED))
    W_BED = max(600.0, float(W_BED))
    H_TOT = max(1800.0, float(H_TOT))
    D_AIR = max(100.0, float(D_AIR))
    D_EXH = max(120.0, float(D_EXH))
    D_MAT = max(80.0, float(D_MAT))

    h_leg = 550.0
    h_plen = 550.0
    h_bed = 750.0
    h_exp = H_TOT - h_leg - h_plen - h_bed - 250.0
    w_exp = W_BED * 1.28

    # 1. 四角钢架支腿
    leg_w = 120.0
    o_main = CORNERBOX(s, L=leg_w, W=leg_w, H=h_leg + 40.0).translate((-L_BED * 0.44, -W_BED * 0.42, 0.0))
    for sx, sy in ((-0.44, 0.42), (0.44, -0.42), (0.44, 0.42)):
        o_l = CORNERBOX(s, L=leg_w, W=leg_w, H=h_leg + 40.0).translate((L_BED * sx - (leg_w if sx > 0 else 0.0), W_BED * sy - (leg_w if sy > 0 else 0.0), 0.0))
        o_main.uniteWith(o_l)
        o_l.erase()

    # 2. 下风室 + 流化床主体 + 上部扩大室
    z1 = h_leg
    o_plen = CORNERBOX(s, L=L_BED, W=W_BED, H=h_plen).translate((-L_BED / 2.0, -W_BED / 2.0, z1))
    o_main.uniteWith(o_plen)
    o_plen.erase()

    z2 = z1 + h_plen
    o_bed = CORNERBOX(s, L=L_BED, W=W_BED, H=h_bed).translate((-L_BED / 2.0, -W_BED / 2.0, z2 - 5.0))
    o_main.uniteWith(o_bed)
    o_bed.erase()

    z3 = z2 + h_bed
    o_exp = CORNERBOX(s, L=L_BED, W=w_exp, H=h_exp).translate((-L_BED / 2.0, -w_exp / 2.0, z3 - 5.0))
    o_main.uniteWith(o_exp)
    o_exp.erase()

    # 3. 4 个接口（热风口在 -Y 侧下风室、进料在 -X 端、出料在 +X 端、尾气在顶面）
    x_air, y_air, z_air = 0.0, -W_BED / 2.0 - 230.0, z1 + h_plen * 0.5
    o_air = CYLINDER(s, R=D_AIR / 2.0, H=230.0, O=0.0).rotateX(90.0).translate((x_air, -W_BED / 2.0, z_air))
    o_main.uniteWith(o_air)
    o_air.erase()

    x_in = -L_BED / 2.0 - 200.0
    z_mat = z2 + h_bed * 0.45
    o_in = CYLINDER(s, R=D_MAT / 2.0, H=210.0, O=0.0).rotateY(90.0).translate((x_in, 0.0, z_mat))
    o_main.uniteWith(o_in)
    o_in.erase()

    x_out = L_BED / 2.0 + 200.0
    o_out = CYLINDER(s, R=D_MAT / 2.0, H=210.0, O=0.0).rotateY(90.0).translate((L_BED / 2.0 - 10.0, 0.0, z_mat))
    o_main.uniteWith(o_out)
    o_out.erase()

    z_exh = H_TOT
    o_exh = CYLINDER(s, R=D_EXH / 2.0, H=260.0, O=0.0).translate((0.0, 0.0, z3 + h_exp - 10.0))
    o_main.uniteWith(o_exh)
    o_exh.erase()

    o_main.setColor(155)

    # v3 refinement: fluid bed structural stiffening ribs
    _v3_ribs = None
    for _xf in (-0.34, 0.0, 0.34):
        _vr = BOX(s, L=W_BED * 1.06, W=max(60.0, L_BED * 0.022), H=H_TOT * 0.48).translate((L_BED * _xf, 0.0, H_TOT * 0.46))
        if _v3_ribs is None:
            _v3_ribs = _vr
        else:
            _v3_ribs.uniteWith(_vr); _vr.erase()
    _v3_ribs.setColor(252)

    s.setPoint((x_air, y_air, z_air), (0.0, -1.0, 0.0))
    s.setPoint((x_in, 0.0, z_mat), (-1.0, 0.0, 0.0))
    s.setPoint((x_out, 0.0, z_mat), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, z_exh), (0.0, 0.0, 1.0))

    s.setLinearDimension('L_BED', (-L_BED / 2.0, 0.0, z2), (L_BED / 2.0, 0.0, z2))
    s.setLinearDimension('W_BED', (0.0, -W_BED / 2.0, z2), (0.0, W_BED / 2.0, z2))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
