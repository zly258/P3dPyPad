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

@activate(Group="Flange",
          TooltipShort=u"设备甲型/乙型平焊法兰 (NB/T 47021/47022)",
          TooltipLong=u"NB/T 47021 / NB/T 47022 压力容器甲型平焊法兰与乙型带衬环平焊设备法兰，含突面密封盘与筒体过渡段",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"设备甲型/乙型平焊法兰主要几何参数")
@param(D=LENGTH, TooltipShort=u"设备公称直径", TooltipLong=u"容器筒体公称直径 DN (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"设备法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"法兰环厚度 C_FL (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"法兰总高", TooltipLong=u"密封面至背面衬环/总高度 H_TOT (mm)", Ask4Dist=True)
@param(D_HUB=LENGTH, TooltipShort=u"衬环外径", TooltipLong=u"乙型法兰衬环外径（甲型等于 D）D_HUB (mm)")
def FLANGE_EQ_NBT47021_22(
    s,
    D=800.0,
    D_FL=960.0,
    C_FL=38.0,
    H_TOT=75.0,
    D_HUB=840.0,
    ID=u"FLANGE_EQ_NBT47021_22",
    **kw
):
    u"""设备甲型/乙型平焊法兰 (Port 1 在 X=0 朝 -X, Port 2 在 X=H_TOT 朝 +X)。"""
    D = max(250.0, float(D))
    D_FL = max(D + 70.0, float(D_FL))
    C_FL = max(18.0, float(C_FL))
    H_TOT = max(C_FL + 10.0, float(H_TOT))
    D_HUB = max(D + 8.0, min(D_FL - 12.0, float(D_HUB)))

    r_in = D / 2.0
    r_fl = D_FL / 2.0
    r_hub = D_HUB / 2.0

    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=r_in).rotateY(90.0)
    o_hub = CYLINDER(s, R=r_hub, H=H_TOT - C_FL + 2.0, O=r_in).rotateY(90.0).translate((C_FL - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_hub)
    o_hub.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((H_TOT, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (H_TOT, 0.0, 0.0))
