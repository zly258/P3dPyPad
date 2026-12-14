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

def _hex_z(s, af, h):
    o_hex = CYLINDER(s, R=af * 0.62, H=h, O=0.0)
    for ang in (0.0, 60.0, 120.0):
        o_slab = BOX(s, L=af * 1.6, W=af, H=h + 2.0).rotateZ(ang).translate((0.0, 0.0, h / 2.0))
        o_hex.intersectWith(o_slab)
        o_slab.erase()
    return o_hex

@activate(Group="Valve",
          TooltipShort=u"锻钢针型阀/仪表根部阀 (JB/T 7747)",
          TooltipLong=u"JB/T 7747 / ASME B16.34 锻钢直通针型阀与一次仪表取压根部阀，含六角锻钢连接端、阀盖填料螺母、阀杆与 T 形手柄",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"锻钢针型阀/仪表根部阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接仪表管外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"端面至端面长度 L_FACE (mm)", Ask4Dist=True)
@param(H_OPEN=LENGTH, TooltipShort=u"全开总高", TooltipLong=u"流道中心至 T 形手柄顶端高度 H_OPEN (mm)", Ask4Dist=True)
@param(L_BAR=LENGTH, TooltipShort=u"T形手柄长", TooltipLong=u"T 形操作手柄总长 L_BAR (mm)", Ask4Dist=True)
def VALVE_NEEDLE_ROOT(
    s,
    D=21.3,
    L_FACE=76.0,
    H_OPEN=115.0,
    L_BAR=80.0,
    ID=u"VALVE_NEEDLE_ROOT",
    **kw
):
    u"""锻钢针型阀/仪表根部阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(12.0, float(D))
    L_FACE = max(45.0, float(L_FACE))
    H_OPEN = max(65.0, float(H_OPEN))
    L_BAR = max(45.0, float(L_BAR))

    half_l = L_FACE / 2.0
    r_end = max(14.0, D * 0.78)
    af_body = max(28.0, D * 1.45)

    # 1. 阀体主体 + 左右连接端
    o_main = CORNERBOX(s, L=L_FACE * 0.45, W=af_body, H=af_body).translate((-L_FACE * 0.225, -af_body / 2.0, -af_body / 2.0))
    o_pipe = CYLINDER(s, R=r_end, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 六角填料螺母 + 阀盖 + 阀杆 + T 形手柄
    z_bon = af_body * 0.5
    o_bon = _hex_z(s, af_body * 0.92, 24.0).translate((0.0, 0.0, z_bon - 2.0))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    z_top = H_OPEN - 8.0
    o_stem = CYLINDER(s, R=max(5.0, D * 0.22), H=z_top - z_bon, O=0.0).translate((0.0, 0.0, z_bon))
    o_main.uniteWith(o_stem)
    o_stem.erase()

    o_bar = CYLINDER(s, R=6.0, H=L_BAR, O=0.0).rotateX(-90.0).translate((0.0, -L_BAR / 2.0, z_top))
    o_main.uniteWith(o_bar)
    o_bar.erase()

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_OPEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_OPEN))
    s.setLinearDimension('L_BAR', (0.0, -L_BAR / 2.0, z_top), (0.0, L_BAR / 2.0, z_top))
