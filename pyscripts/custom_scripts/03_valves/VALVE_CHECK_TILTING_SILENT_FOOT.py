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

from p3d_cad_ext import chamfered_cylinder

@activate(Group="Valve",
          TooltipShort=u"斜盘式/缓闭消声止回阀与底阀 (API 594 / CJ/T 154)",
          TooltipLong=u"API 594 / GB/T 12236 / CJ/T 154 斜盘式止回阀(Tilting Disc)、水泵出口缓闭消声止回阀及吸入口立式底阀(Foot Valve)",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"斜盘/缓闭止回阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(D_BELLY=LENGTH, TooltipShort=u"中腔外径", TooltipLong=u"斜盘扩大中腔或阻尼缸包络外径 D_BELLY (mm)")
def VALVE_CHECK_TILTING_SILENT_FOOT(
    s,
    D=168.3,
    L_FACE=356.0,
    D_FL=285.0,
    C_FL=24.0,
    D_BELLY=255.0,
    ID=u"VALVE_CHECK_TILTING_SILENT_FOOT",
    **kw
):
    u"""斜盘式/缓闭消声止回阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(32.0, float(D))
    L_FACE = max(140.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    D_BELLY = max(D + 20.0, float(D_BELLY))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_bel = D_BELLY / 2.0

    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    o_pipe = CYLINDER(s, R=r_p * 1.15, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 鼓肚中腔 + 侧向斜盘枢轴/液压缓冲缸凸台
    o_bel = CYLINDER(s, R=r_bel, H=L_FACE * 0.48, O=0.0).rotateY(90.0).translate((-L_FACE * 0.24, 0.0, 0.0))
    o_main.uniteWith(o_bel)
    o_bel.erase()
    o_dash = CYLINDER(s, R=24.0, H=r_bel + 95.0, O=0.0).rotateX(90.0).translate((0.0, 0.0, 0.0))

    o_main.setColor(155)
    o_dash.setColor(43)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
