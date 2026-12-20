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

@activate(Group="Reducer",
          TooltipShort=u"对焊偏心大小头 (GB/T 12459)",
          TooltipLong=u"GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊偏心异径管 (底平, 系列I)，含两端直边与贯通偏心内腔",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"偏心大小头主要几何参数")
@param(D1=LENGTH, TooltipShort=u"大端外径", TooltipLong=u"大端管子公称外径 D1 (mm)")
@param(D2=LENGTH, TooltipShort=u"小端外径", TooltipLong=u"小端管子公称外径 D2 (mm)")
@param(H_LEN=LENGTH, TooltipShort=u"总长度", TooltipLong=u"大小头端面至端面总长度 H (mm)", Ask4Dist=True)
@param(WT=LENGTH, TooltipShort=u"壁厚", TooltipLong=u"公称壁厚 T (mm)")
def REDUCER_ECC_GBT12459(
    s,
    D1=168.3,
    D2=114.3,
    H_LEN=140.0,
    WT=7.11,
    ID=u"REDUCER_ECC_GBT12459",
    **kw
):
    u"""对焊偏心大小头 (底平, Port 1=(0,0,0), Port 2=(H_LEN,0,-E))。"""

    D1 = max(25.0, float(D1))
    D2 = max(15.0, min(D1 - 2.0, float(D2)))
    H_LEN = float(H_LEN)
    if H_LEN < 1.0:
        H_LEN = 1.0
    WT = max(1.5, min(D2 / 2.0 - 2.0, float(WT)))

    r1, r2 = D1 / 2.0, D2 / 2.0
    ecc = (D1 - D2) / 2.0
    r1_in, r2_in = r1 - WT, r2 - WT
    lip = min(12.0, H_LEN * 0.14)
    cone_l = max(10.0, H_LEN - 2.0 * lip)

    o_out = CYLINDER(s, R=r1, H=lip, O=0.0).rotateY(90.0)
    o_c = CONE(s, R1=r1, R2=r2, H=cone_l, E=ecc).rotateY(90.0).translate((lip, 0.0, 0.0))
    o_s = CYLINDER(s, R=r2, H=lip, O=0.0).rotateY(90.0).translate((lip + cone_l, 0.0, -ecc))
    o_out.uniteWith(o_c)
    o_c.erase()
    o_out.uniteWith(o_s)
    o_s.erase()

    # 内腔必须与外形同构：直段 + 偏心锥段 + 直段。
    # 以前用一根贯穿全长的偏心锥去减，锥的偏心量按 H+4 均摊，
    # 到小端只走到 ecc*H/(H+4)，内孔中心比外圆中心高 0.4~0.8 mm，
    # 端口处壁厚一侧薄一侧厚，剖切/出图看起来就是内腔"穿"出外形。
    o_in = CYLINDER(s, R=r1_in, H=lip + 2.0, O=0.0).rotateY(90.0).translate((-2.0, 0.0, 0.0))
    o_ic = CONE(s, R1=r1_in, R2=r2_in, H=cone_l, E=ecc).rotateY(90.0).translate((lip, 0.0, 0.0))
    o_in.uniteWith(o_ic)
    o_ic.erase()
    o_is = CYLINDER(s, R=r2_in, H=lip + 2.0, O=0.0).rotateY(90.0).translate((lip + cone_l, 0.0, -ecc))
    o_in.uniteWith(o_is)
    o_is.erase()

    o_out.subtractFrom(o_in)
    o_in.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((H_LEN, 0.0, -ecc), (1.0, 0.0, 0.0))
    s.setLinearDimension('H_LEN', (0.0, 0.0, 0.0), (H_LEN, 0.0, 0.0))
