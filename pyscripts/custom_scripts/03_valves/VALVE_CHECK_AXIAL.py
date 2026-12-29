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
          TooltipShort=u"轴流式止回阀 (API 594 / API 6D)",
          TooltipLong=u"API 594 / API 6D 压缩机出口与防喘振用流线型短筒轴流式止回阀，含突面端法兰、鼓肚文丘里流线外廓与内部流道",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"轴流式止回阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(D_BELLY=LENGTH, TooltipShort=u"鼓肚外径", TooltipLong=u"阀体中部流线型鼓肚外径 D_BELLY (mm)")
def VALVE_CHECK_AXIAL(
    s,
    D=168.3,
    L_FACE=254.0,
    D_FL=280.0,
    C_FL=25.5,
    D_BELLY=235.0,
    ID=u"VALVE_CHECK_AXIAL",
    **kw
):
    u"""轴流式止回阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(40.0, float(D))
    L_FACE = max(120.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    D_BELLY = max(D + 20.0, min(D_FL * 0.92, float(D_BELLY)))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_bel = D_BELLY / 2.0
    body_l = L_FACE - 2.0 * C_FL
    l_cone = body_l * 0.32
    l_mid = body_l - 2.0 * l_cone

    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    x0 = -half_l + C_FL
    o_c1 = CONE(s, R1=r_p * 1.12, R2=r_bel, H=l_cone + 2.0, E=0.0).rotateY(90.0).translate((x0 - 1.0, 0.0, 0.0))
    o_main.uniteWith(o_c1)
    o_c1.erase()
    o_mid = CYLINDER(s, R=r_bel, H=l_mid + 2.0, O=0.0).rotateY(90.0).translate((x0 + l_cone - 1.0, 0.0, 0.0))
    o_main.uniteWith(o_mid)
    o_mid.erase()
    o_c2 = CONE(s, R1=r_bel, R2=r_p * 1.12, H=l_cone + 2.0, E=0.0).rotateY(90.0).translate((x0 + l_cone + l_mid - 1.0, 0.0, 0.0))
    o_main.uniteWith(o_c2)
    o_c2.erase()

    o_main.setColor(155)

    # v3 refinement: silver center body split band & bronze flow-arrow boss
    _v3_cb = CYLINDER(s, R=D_BELLY * 0.515, H=max(14.0, L_FACE * 0.08), O=D * 0.51).rotateY(90.0).translate((L_FACE * 0.46, 0.0, 0.0))
    _v3_cb.setColor(253)

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
