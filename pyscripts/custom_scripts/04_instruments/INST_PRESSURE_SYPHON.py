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

@activate(Group="Instrument",
          TooltipShort=u"压力表环形冷凝缓冲管/表弯 (HG/T 20514 / DIN 16282)",
          TooltipLong=u"HG/T 20514 / DIN 16282 压力表环形冷凝弯管(Pigtail Syphon)，含底部过程螺纹六角接头、下立管、360度环形冷凝盘管、上立管及顶部内螺纹活接螺母座",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"压力表冷凝弯管外径、总高度及环形盘管直径")
@param(D=LENGTH, TooltipShort=u"管外径", TooltipLong=u"冷凝弯管钢管外径 D (mm, DIN 16282 / HG/T 20514)")
@param(H_TOTAL=LENGTH, TooltipShort=u"总高度", TooltipLong=u"底部过程端口至顶部仪表端口中心总高 H (mm)", Ask4Dist=True)
@param(D_COIL=LENGTH, TooltipShort=u"盘管中心径", TooltipLong=u"360度环形冷凝圈中心圆直径 (mm)", Ask4Dist=True)
@param(H_HEX=LENGTH, TooltipShort=u"接头高度", TooltipLong=u"顶部/底部螺纹六角接头高度 (mm)")
def INST_PRESSURE_SYPHON(
    s,
    D=21.3,
    H_TOTAL=240.0,
    D_COIL=80.0,
    H_HEX=24.0,
    ID=u"INST_PRESSURE_SYPHON",
    **kw
):
    u"""压力表环形冷凝缓冲管 (Port 1 在 (0,0,0) 朝 -Z, Port 2 在 (0,0,H_TOTAL) 朝 +Z)。"""
    D = max(12.0, float(D))
    H_TOTAL = float(H_TOTAL)
    if H_TOTAL < 140.0:
        H_TOTAL = 140.0
    D_COIL = max(D * 2.5, float(D_COIL))
    H_HEX = max(14.0, min(40.0, float(H_HEX)))

    r_tube = D / 2.0
    r_coil = D_COIL / 2.0
    z_mid = H_TOTAL * 0.50
    hex_r = max(r_tube + 5.0, D * 0.72)

    # 1. 底部螺纹接头与六角锁母 (Z=0 精确贴合 Port 1)
    o_main = CYLINDER(s, R=r_tube * 1.12, H=H_HEX, O=0.0)
    o_bhex = CYLINDER(s, R=hex_r, H=H_HEX * 0.55, O=0.0).translate((0.0, 0.0, H_HEX * 0.45))
    o_main.uniteWith(o_bhex)
    o_bhex.erase()

    # 2. 贯通立管段 (连接底部接头、环形盘管与顶部接头，确保单实体无间隙)
    o_leg = CYLINDER(s, R=r_tube, H=H_TOTAL - H_HEX * 1.2, O=0.0).translate((0.0, 0.0, H_HEX * 0.6))
    o_main.uniteWith(o_leg)
    o_leg.erase()

    # 3. 360 度环形冷凝盘管 (绕 Y 轴立置在 X-Z 平面，中心偏移 +X 使圆环内侧切合立管)
    # 偏心距离 r_coil - r_tube*0.35 保证圆环与立管平滑重合焊合为单一有效 B-Rep 实体
    # 盘管与立管汇合加强套环（先并入套环再并入盘管，避免等径相切奇异）
    o_collar = CYLINDER(s, R=r_tube * 1.32, H=r_tube * 2.8, O=0.0).translate((0.0, 0.0, z_mid - r_tube * 1.4))
    o_main.uniteWith(o_collar)
    o_collar.erase()

    x_coil_c = r_coil + r_tube * 0.25
    o_stub = CYLINDER(s, R=r_tube * 0.85, H=r_tube * 1.8, O=0.0).rotateY(90.0).translate((0.0, 0.0, z_mid))
    o_main.uniteWith(o_stub)
    o_stub.erase()

    o_coil = TORUS(s, R1=r_coil, R2=r_tube * 0.92).rotateX(90.0).translate((x_coil_c, 0.0, z_mid))
    o_main.uniteWith(o_coil)
    o_coil.erase()

    # 4. 顶部仪表内螺纹接头与活接六角螺母 (Z=H_TOTAL 精确贴合 Port 2)
    o_thex = CYLINDER(s, R=hex_r * 1.10, H=H_HEX * 0.65, O=0.0).translate((0.0, 0.0, H_TOTAL - H_HEX))
    o_main.uniteWith(o_thex)
    o_thex.erase()

    o_top = CYLINDER(s, R=r_tube * 1.22, H=H_HEX, O=0.0).translate((0.0, 0.0, H_TOTAL - H_HEX))
    o_main.uniteWith(o_top)
    o_top.erase()

    o_main.setColor(253)

    # v3 refinement: true 6-sided bronze hex wrench nut at base of syphon
    _v3_hw = max(24.0, D * 1.45)
    _v3_hx = BOX(s, L=_v3_hw, W=_v3_hw * 0.5774, H=H_HEX).translate((0.0, 0.0, H_HEX * 0.5))
    _v3_hx2 = BOX(s, L=_v3_hw, W=_v3_hw * 0.5774, H=H_HEX).rotateZ(60.0).translate((0.0, 0.0, H_HEX * 0.5))
    _v3_hx3 = BOX(s, L=_v3_hw, W=_v3_hw * 0.5774, H=H_HEX).rotateZ(120.0).translate((0.0, 0.0, H_HEX * 0.5))
    _v3_hx.uniteWith(_v3_hx2); _v3_hx2.erase()
    _v3_hx.uniteWith(_v3_hx3); _v3_hx3.erase()
    _v3_hx.setColor(47)

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, H_TOTAL), (0.0, 0.0, 1.0))
    s.setLinearDimension('H_TOTAL', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOTAL))
    s.setLinearDimension('D_COIL', (x_coil_c - r_coil, 0.0, z_mid), (x_coil_c + r_coil, 0.0, z_mid))
