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

@activate(Group="Equipment",
          TooltipShort=u"环保与水处理成套设备 (洗涤塔/RTO/RO撬块)",
          TooltipLong=u"湿式酸碱废气洗涤塔、三床式 RTO 蓄热焚烧炉及反渗透(RO)/多介质水处理成套撬块，含撬座/塔体及进出口接管",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"环保与水处理成套设备主要几何参数")
@param(L_SKID=LENGTH, TooltipShort=u"撬块/塔基长度", TooltipLong=u"设备或撬座总长度 L_SKID (mm)", Ask4Dist=True)
@param(W_SKID=LENGTH, TooltipShort=u"撬块/塔基宽度", TooltipLong=u"设备或撬座总宽度 W_SKID (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"设备总高", TooltipLong=u"地面(Z=0)至设备顶端总高度 H_TOT (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"进出口外径", TooltipLong=u"进出水/废气接口外径 D_NOZ (mm)")
def EQ_ENV_SCRUBBER_RTO_RO(
    s,
    L_SKID=4200.0,
    W_SKID=2000.0,
    H_TOT=2800.0,
    D_NOZ=168.3,
    ID=u"EQ_ENV_SCRUBBER_RTO_RO",
    **kw
):
    u"""湿式洗涤塔/RTO蓄热焚烧炉/RO水处理撬块 (底面 Z=0, 中心在 XY 原点)。"""
    L_SKID = max(1500.0, float(L_SKID))
    W_SKID = max(900.0, float(W_SKID))
    H_TOT = max(1400.0, float(H_TOT))
    D_NOZ = max(50.0, float(D_NOZ))

    h_base = 150.0
    o_main = CORNERBOX(s, L=L_SKID, W=W_SKID, H=h_base).translate((-L_SKID / 2.0, -W_SKID / 2.0, 0.0))

    # 主工艺腔体 / 膜壳 / 蓄热室阵列
    o_box = CORNERBOX(s, L=L_SKID * 0.86, W=W_SKID * 0.82, H=H_TOT - h_base - 350.0).translate((-L_SKID * 0.43, -W_SKID * 0.41, h_base))
    o_main.uniteWith(o_box)
    o_box.erase()
    o_top = CYLINDER(s, R=min(W_SKID * 0.25, 420.0), H=420.0, O=0.0).translate((0.0, 0.0, H_TOT - 420.0))
    o_main.uniteWith(o_top)
    o_top.erase()

    x_in = -L_SKID / 2.0 - 150.0
    x_out = L_SKID / 2.0 + 150.0
    z_p = h_base + (H_TOT - h_base) * 0.42
    o_in = CYLINDER(s, R=D_NOZ / 2.0, H=abs(x_in - (-L_SKID * 0.43)) + 20.0, O=0.0).rotateY(90.0).translate((x_in, 0.0, z_p))
    o_main.uniteWith(o_in)
    o_in.erase()
    o_out = CYLINDER(s, R=D_NOZ / 2.0, H=x_out - L_SKID * 0.43 + 20.0, O=0.0).rotateY(90.0).translate((L_SKID * 0.43 - 20.0, 0.0, z_p))
    o_main.uniteWith(o_out)
    o_out.erase()

    o_main.setColor(155)
    s.setPoint((x_in, 0.0, z_p), (-1.0, 0.0, 0.0))
    s.setPoint((x_out, 0.0, z_p), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_SKID', (-L_SKID / 2.0, 0.0, 0.0), (L_SKID / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_SKID', (0.0, -W_SKID / 2.0, 0.0), (0.0, W_SKID / 2.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
