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
          TooltipShort=u"高压螺纹法兰与透镜垫密封面 (JB/T 2768~2778)",
          TooltipLong=u"JB/T 2768~2778 PN160~320 高压双头螺柱连接螺纹法兰及透镜垫密封面，适用于合成氨、尿素、加氢高压管路",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"高压螺纹法兰主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"高压管道外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"高压法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"高压法兰盘厚度 C_FL (mm)")
@param(Y_LEN=LENGTH, TooltipShort=u"法兰总高", TooltipLong=u"密封端至背面颈端总长度 Y_LEN (mm)", Ask4Dist=True)
@param(D_HUB=LENGTH, TooltipShort=u"颈部外径", TooltipLong=u"高压螺纹颈部外径 D_HUB (mm)")
def FLANGE_HP_LENS_JBT2768(
    s,
    D=60.3,
    D_FL=195.0,
    C_FL=45.0,
    Y_LEN=75.0,
    D_HUB=95.0,
    ID=u"FLANGE_HP_LENS_JBT2768",
    **kw
):
    u"""JB/T 2768~2778 高压螺纹法兰与透镜垫密封面 (Port 1 在 X=0 朝 -X, Port 2 在 X=Y_LEN 朝 +X)。"""
    D = max(18.0, float(D))
    D_FL = max(D + 60.0, float(D_FL))
    C_FL = max(22.0, float(C_FL))
    Y_LEN = max(C_FL + 15.0, float(Y_LEN))
    D_HUB = max(D + 16.0, min(D_FL - 16.0, float(D_HUB)))

    r_in = max(4.0, D / 2.0 - 7.0)
    r_fl = D_FL / 2.0
    r_hub = D_HUB / 2.0
    r_lens = D / 2.0 + 12.0

    # 透镜垫密封凸肩 + 厚重法兰盘 + 高压螺纹颈
    o_main = CYLINDER(s, R=r_lens, H=6.0, O=0.0).rotateY(90.0)
    o_disc = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((4.0, 0.0, 0.0))
    o_main.uniteWith(o_disc)
    o_disc.erase()
    o_hub = CYLINDER(s, R=r_hub, H=Y_LEN - C_FL, O=0.0).rotateY(90.0).translate((C_FL, 0.0, 0.0))
    o_main.uniteWith(o_hub)
    o_hub.erase()

    o_bore = CYLINDER(s, R=r_in, H=Y_LEN + 6.0, O=0.0).rotateY(90.0).translate((-3.0, 0.0, 0.0))
    o_main.subtractFrom(o_bore)
    o_bore.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((Y_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('Y_LEN', (0.0, 0.0, 0.0), (Y_LEN, 0.0, 0.0))
