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
          TooltipShort=u"顶装式球阀与轨道球阀 (Top-Entry / Orbit)",
          TooltipLong=u"API 6D / API 608 在线维修顶装式球阀(Top-Entry)与无摩擦升降杆轨道球阀(Orbit)，含一体式阀体、大顶盖检修法兰及操作手轮",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"顶装式/轨道球阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面长度 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"阀体总高", TooltipLong=u"流道中心至手轮顶端高度 H_TOT (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"操作手轮外径 D_HW (mm)", Ask4Dist=True)
def VALVE_BALL_TOP_ENTRY_ORBIT(
    s,
    D=114.3,
    L_FACE=305.0,
    D_FL=230.0,
    C_FL=24.0,
    H_TOT=420.0,
    D_HW=300.0,
    ID=u"VALVE_BALL_TOP_ENTRY_ORBIT",
    **kw
):
    u"""顶装式/轨道球阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = max(140.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_TOT = max(D * 2.0, float(H_TOT))
    D_HW = max(140.0, float(D_HW))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_hw = D_HW / 2.0

    # 1. 左右端法兰 + 整体铸造流道
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.18, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 顶装式大检修顶盖圆筒 + 顶法兰
    r_top = max(r_p * 1.45, 75.0)
    z_top_fl = max(r_p * 1.55, 110.0)
    o_bowl = CYLINDER(s, R=r_top, H=z_top_fl + r_p * 1.1, O=0.0).translate((0.0, 0.0, -r_p * 1.1))
    o_main.uniteWith(o_bowl)
    o_bowl.erase()
    o_bon = CYLINDER(s, R=r_top * 1.24, H=24.0, O=0.0).translate((0.0, 0.0, z_top_fl))
    o_main.uniteWith(o_bon)
    o_bon.erase()

    # 3. 轨道支架 + 升降杆 + 手轮
    z_hw = H_TOT - 20.0
    o_yoke = CYLINDER(s, R=max(26.0, r_p * 0.45), H=z_hw - z_top_fl, O=0.0).translate((0.0, 0.0, z_top_fl))
    o_main.uniteWith(o_yoke)
    o_yoke.erase()

    o_rim = TORUS(s, R1=r_hw, R2=max(8.0, r_hw * 0.07)).translate((0.0, 0.0, z_hw))
    o_hw_grp = o_rim
    for ang in (0.0, 90.0):
        o_sp = CYLINDER(s, R=max(6.0, r_hw * 0.045), H=r_hw * 2.0, O=0.0).rotateY(90.0).rotateZ(ang).translate((-r_hw * math.cos(math.radians(ang)), -r_hw * math.sin(math.radians(ang)), z_hw))
        o_hw_grp.uniteWith(o_sp)
        o_sp.erase()

    o_main.setColor(155)
    o_hw_grp.setColor(14)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
    s.setLinearDimension('D_HW', (0.0, -r_hw, z_hw), (0.0, r_hw, z_hw))
