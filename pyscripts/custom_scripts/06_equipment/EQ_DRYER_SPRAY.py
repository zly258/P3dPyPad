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
          TooltipShort=u"喷雾干燥塔 (Spray Dryer Tower)",
          TooltipLong=u"《化工设备设计全书·干燥设备》立式离心/压力喷雾干燥塔，含顶部热风蜗壳分配器、高速雾化器电机、圆柱主干燥室、大锥角锥底、支腿及热风/尾气/出料接管",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"喷雾干燥塔主要几何参数")
@param(D=LENGTH, TooltipShort=u"干燥塔直径", TooltipLong=u"主干燥室圆柱筒体外径 D (mm)")
@param(H_CYL=LENGTH, TooltipShort=u"直筒段高", TooltipLong=u"圆柱主干燥室直段高度 H_CYL (mm)", Ask4Dist=True)
@param(H_CONE=LENGTH, TooltipShort=u"锥底高度", TooltipLong=u"下部锥形卸料段高度 H_CONE (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"设备总高", TooltipLong=u"地面(Z=0)至顶部雾化器顶端总高度 H_TOT (mm)", Ask4Dist=True)
@param(D_AIR=LENGTH, TooltipShort=u"热风口外径", TooltipLong=u"顶部切向热风进口外径 D_AIR (mm)")
@param(D_EXH=LENGTH, TooltipShort=u"尾气口外径", TooltipLong=u"底部/侧向尾气出口外径 D_EXH (mm)")
@param(D_OUT=LENGTH, TooltipShort=u"出料口外径", TooltipLong=u"锥底干粉出料口外径 D_OUT (mm)")
def EQ_DRYER_SPRAY(
    s,
    D=3600.0,
    H_CYL=4200.0,
    H_CONE=2800.0,
    H_TOT=8800.0,
    D_AIR=508.0,
    D_EXH=508.0,
    D_OUT=219.1,
    ID=u"EQ_DRYER_SPRAY",
    **kw
):
    u"""喷雾干燥塔 (地面 Z=0, 塔中心线沿 Z 轴)。"""
    D = max(1200.0, float(D))
    H_CYL = max(1500.0, float(H_CYL))
    H_CONE = max(1000.0, float(H_CONE))
    H_TOT = max(H_CYL + H_CONE + 1200.0, float(H_TOT))
    D_AIR = max(150.0, float(D_AIR))
    D_EXH = max(150.0, float(D_EXH))
    D_OUT = max(100.0, float(D_OUT))

    r_v = D / 2.0
    z_out = 550.0
    z_cyl_bot = z_out + H_CONE
    z_cyl_top = z_cyl_bot + H_CYL

    # 1. 圆柱干燥室 + 锥底
    o_main = CYLINDER(s, R=r_v, H=H_CYL, O=0.0).translate((0.0, 0.0, z_cyl_bot))
    o_cone = CONE(s, R1=D_OUT / 2.0, R2=r_v, H=H_CONE, E=0.0).translate((0.0, 0.0, z_out))
    o_main.uniteWith(o_cone)
    o_cone.erase()

    # 2. 顶部热风蜗壳 + 雾化器驱动头
    h_vol = 550.0
    o_vol = CYLINDER(s, R=r_v * 0.42, H=h_vol, O=0.0).translate((0.0, 0.0, z_cyl_top - 10.0))
    o_main.uniteWith(o_vol)
    o_vol.erase()
    o_atom = CYLINDER(s, R=r_v * 0.16, H=max(400.0, H_TOT - z_cyl_top - h_vol), O=0.0).translate((0.0, 0.0, z_cyl_top + h_vol - 10.0))
    o_main.uniteWith(o_atom)
    o_atom.erase()

    # 3. 4 根落地支撑柱
    r_leg_pos = r_v * 0.92
    for px, py in ((r_leg_pos, 0.0), (-r_leg_pos, 0.0), (0.0, r_leg_pos), (0.0, -r_leg_pos)):
        o_leg = CYLINDER(s, R=95.0, H=z_cyl_bot + 120.0, O=0.0).translate((px, py, 0.0))
        o_main.uniteWith(o_leg)
        o_leg.erase()

    # 4. 3 个端口：顶部热风口 (+X)、侧向尾气口 (-X)、底部出料口 (-Z)
    x_air = r_v * 0.35 + 360.0
    z_air = z_cyl_top + h_vol * 0.5
    o_air = CYLINDER(s, R=D_AIR / 2.0, H=360.0, O=0.0).rotateY(90.0).translate((r_v * 0.35, 0.0, z_air))
    o_main.uniteWith(o_air)
    o_air.erase()

    x_exh = -r_v - 350.0
    z_exh = z_cyl_bot + 400.0
    o_exh = CYLINDER(s, R=D_EXH / 2.0, H=380.0, O=0.0).rotateY(90.0).translate((x_exh, 0.0, z_exh))
    o_main.uniteWith(o_exh)
    o_exh.erase()

    o_out = CYLINDER(s, R=D_OUT / 2.0, H=280.0, O=0.0).translate((0.0, 0.0, z_out - 250.0))
    o_main.uniteWith(o_out)
    o_out.erase()

    o_main.setColor(155)

    # v3 refinement: spray dryer chamber stiffening rings
    _v3_sr = D * 0.5
    _v3_srings = None
    for _zf in (0.18, 0.52, 0.86):
        _vr = CYLINDER(s, R=_v3_sr * 1.035, H=max(45.0, H_CYL * 0.018), O=_v3_sr * 0.99).translate((0.0, 0.0, H_CONE + H_CYL * _zf))
        if _v3_srings is None:
            _v3_srings = _vr
        else:
            _v3_srings.uniteWith(_vr); _vr.erase()
    _v3_srings.setColor(252)

    s.setPoint((x_air, 0.0, z_air), (1.0, 0.0, 0.0))
    s.setPoint((x_exh, 0.0, z_exh), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, z_out - 250.0), (0.0, 0.0, -1.0))

    s.setLinearDimension('H_CYL', (r_v, 0.0, z_cyl_bot), (r_v, 0.0, z_cyl_top))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
