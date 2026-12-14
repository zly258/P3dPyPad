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

@activate(Group="Tee",
          TooltipShort=u"卫生级卡箍/自动焊三通 (ASME BPE / DIN 11850)",
          TooltipLong=u"ASME BPE / DIN 11850 / ISO 2037 制药与食品卫生级不锈钢薄壁三通，含超短洁净支腿、快装卡箍(Tri-Clamp)翻边或自动轨道焊端",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="TC")
@group("MainDimensions", TooltipLong=u"卫生级三通主要几何参数")
@param(D=LENGTH, TooltipShort=u"管外径", TooltipLong=u"卫生级薄壁管外径 D (mm)")
@param(D_TC=LENGTH, TooltipShort=u"卡盘外径", TooltipLong=u"Tri-Clamp 卡盘外径（自动焊端等于 D）D_TC (mm)")
@param(C_LEN=LENGTH, TooltipShort=u"中心至端面距", TooltipLong=u"三通中心至各端口端面距离 C_LEN (mm)", Ask4Dist=True)
@param(WT=LENGTH, TooltipShort=u"薄壁壁厚", TooltipLong=u"卫生级不锈钢管壁厚 WT (mm)")
def FITTING_SANITARY_BPE_CLAMP(
    s,
    D=50.8,
    D_TC=64.0,
    C_LEN=76.2,
    WT=1.65,
    ID=u"FITTING_SANITARY_BPE_CLAMP",
    **kw
):
    u"""卫生级卡箍/自动焊三通 (中心在原点, 主管沿 X 轴, 支管沿 +Z 轴)。"""
    D = max(12.7, float(D))
    D_TC = max(D, float(D_TC))
    C_LEN = max(D_TC * 0.65, float(C_LEN))
    WT = max(1.0, min(D * 0.20, float(WT)))

    r_p = D / 2.0
    r_tc = D_TC / 2.0
    r_in = r_p - WT

    o_body = CYLINDER(s, R=r_p, H=2.0 * C_LEN, O=0.0).rotateY(90.0).translate((-C_LEN, 0.0, 0.0))
    o_br = CYLINDER(s, R=r_p, H=C_LEN, O=0.0)
    o_body.uniteWith(o_br)
    o_br.erase()

    if D_TC > D + 1.0:
        t_tc = 5.5
        for dx in (-C_LEN, C_LEN - t_tc):
            o_tc = CYLINDER(s, R=r_tc, H=t_tc, O=0.0).rotateY(90.0).translate((dx, 0.0, 0.0))
            o_body.uniteWith(o_tc)
            o_tc.erase()
        o_tc3 = CYLINDER(s, R=r_tc, H=t_tc, O=0.0).translate((0.0, 0.0, C_LEN - t_tc))
        o_body.uniteWith(o_tc3)
        o_tc3.erase()

    o_core = CYLINDER(s, R=r_in, H=2.0 * C_LEN + 4.0, O=0.0).rotateY(90.0).translate((-C_LEN - 2.0, 0.0, 0.0))
    o_cb = CYLINDER(s, R=r_in, H=C_LEN + 2.0, O=0.0)
    o_core.uniteWith(o_cb)
    o_cb.erase()

    o_body.subtractFrom(o_core)
    o_core.erase()

    s.setPoint((-C_LEN, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((C_LEN, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, C_LEN), (0.0, 0.0, 1.0))
    s.setLinearDimension('C_LEN', (0.0, 0.0, 0.0), (C_LEN, 0.0, 0.0))
