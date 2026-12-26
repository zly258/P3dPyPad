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

from p3d_cad_ext import chamfered_cylinder

@activate(Group="Valve",
          TooltipShort=u"暗杆闸阀/柱塞阀/四通换向球阀 (AWWA C509 / JB/T 7928)",
          TooltipLong=u"AWWA C509 消防/埋地暗杆闸阀(NRS)、JB/T 7928 柱塞阀及四通换向球阀通用包络模型",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"暗杆闸阀/柱塞阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面距 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"固定总高", TooltipLong=u"暗杆阀门固定操作总高 H_TOT (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 D_HW (mm)")
def VALVE_SPECIAL_NRS_PLUG_4WAY(
    s,
    D=168.3,
    L_FACE=267.0,
    D_FL=285.0,
    C_FL=24.0,
    H_TOT=480.0,
    D_HW=300.0,
    ID=u"VALVE_SPECIAL_NRS_PLUG_4WAY",
    **kw
):
    u"""暗杆闸阀/柱塞阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = max(120.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_TOT = max(D * 1.8, float(H_TOT))
    D_HW = max(140.0, float(D_HW))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_hw = D_HW / 2.0

    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.15, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 暗杆紧凑阀体与无外伸明杆手轮
    o_cav = CYLINDER(s, R=max(r_p * 1.35, 65.0), H=H_TOT * 0.72 + r_p * 1.1, O=0.0).translate((0.0, 0.0, -r_p * 1.1))
    o_main.uniteWith(o_cav)
    o_cav.erase()
    o_stem = CYLINDER(s, R=max(14.0, r_p * 0.25), H=H_TOT * 0.35, O=0.0).translate((0.0, 0.0, H_TOT * 0.65))

    o_rim = TORUS(s, R1=r_hw, R2=max(8.0, r_hw * 0.065)).translate((0.0, 0.0, H_TOT - 12.0))
    o_hw_grp = o_rim
    for ang in (0.0, 90.0):
        o_sp = CYLINDER(s, R=6.0, H=r_hw * 2.0, O=0.0).rotateY(90.0).rotateZ(ang).translate((-r_hw * math.cos(math.radians(ang)), -r_hw * math.sin(math.radians(ang)), H_TOT - 12.0))
        o_hw_grp.uniteWith(o_sp)
        o_sp.erase()

    o_main.setColor(155)
    o_stem.setColor(254)
    o_hw_grp.setColor(12)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
