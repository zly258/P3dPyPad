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
          TooltipShort=u"水力控制阀与紧急拉断阀 (CJ/T 219 / HG/T 20570)",
          TooltipLong=u"CJ/T 219 / GB/T 21385 / HG/T 20570 遥控浮球阀、持压/泄压水力控制阀(带先导膜片室与导流管)及装卸臂紧急拉断阀/过流阀",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"水力控制阀/紧急拉断阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面距 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"膜片室总高", TooltipLong=u"流道中心至顶部膜片控制盖总高 H_TOT (mm)", Ask4Dist=True)
def VALVE_HYDRAULIC_BREAKAWAY(
    s,
    D=114.3,
    L_FACE=350.0,
    D_FL=220.0,
    C_FL=20.0,
    H_TOT=280.0,
    ID=u"VALVE_HYDRAULIC_BREAKAWAY",
    **kw
):
    u"""水力控制阀与紧急拉断阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = max(140.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_TOT = max(D * 1.3, float(H_TOT))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0

    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.18, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 膜片控制室 + 先导控制管包络
    r_diap = max(r_p * 1.65, 85.0)
    o_diap = CYLINDER(s, R=r_diap, H=H_TOT * 0.55, O=0.0).translate((0.0, 0.0, H_TOT * 0.45))
    o_stem = CYLINDER(s, R=r_p * 0.65, H=H_TOT * 0.50, O=0.0)

    o_main.setColor(155)
    o_diap.setColor(43)
    o_stem.setColor(254)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
