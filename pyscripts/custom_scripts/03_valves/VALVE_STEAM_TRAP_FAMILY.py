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
          TooltipShort=u"疏水阀全家族 (热动力圆盘/杠杆浮球/热静力式)",
          TooltipLong=u"GB/T 22654 / ISO 6552 蒸汽疏水阀扩展家族，覆盖热动力圆盘式(TD)、杠杆浮球式(F/T)与双金属片/波纹管热静力式疏水阀",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"疏水阀家族主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接蒸汽疏水管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"进出口端面距 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径（螺纹/承插端时取 0）D_FL (mm)")
@param(D_BODY=LENGTH, TooltipShort=u"疏水室直径", TooltipLong=u"阀体/浮球室包络直径 D_BODY (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"总高度", TooltipLong=u"疏水阀底部至顶盖总高度 H_TOT (mm)", Ask4Dist=True)
def VALVE_STEAM_TRAP_FAMILY(
    s,
    D=26.7,
    L_FACE=150.0,
    D_FL=105.0,
    D_BODY=110.0,
    H_TOT=160.0,
    ID=u"VALVE_STEAM_TRAP_FAMILY",
    **kw
):
    u"""疏水阀全家族 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(15.0, float(D))
    L_FACE = max(70.0, float(L_FACE))
    D_FL = float(D_FL)
    D_BODY = max(D + 20.0, float(D_BODY))
    H_TOT = max(60.0, float(H_TOT))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_body = D_BODY / 2.0

    o_main = CYLINDER(s, R=r_p * 1.25, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    if D_FL > D + 15.0:
        r_fl = D_FL / 2.0
        for dx in (-half_l, half_l - 16.0):
            o_fl = chamfered_cylinder(s, r=r_fl, h=16.0, c_bot=min(2.5, (16.0) * 0.16), c_top=min(2.5, (16.0) * 0.16)).rotateY(90.0).translate((dx, 0.0, 0.0))
            o_main.uniteWith(o_fl)
            o_fl.erase()

    # 偏心下垂浮球室/热动力阀帽包络
    z_bot = -H_TOT * 0.62
    z_top = H_TOT * 0.38
    o_chamber = CYLINDER(s, R=r_body, H=z_top - z_bot, O=0.0).translate((0.0, 0.0, z_bot))

    o_main.setColor(155)
    o_chamber.setColor(155)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, z_bot), (0.0, 0.0, z_top))
