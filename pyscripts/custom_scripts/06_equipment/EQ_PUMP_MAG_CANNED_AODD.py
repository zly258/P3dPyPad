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
          TooltipShort=u"无泄漏磁力泵/屏蔽泵与气动双隔膜泵 (API 685)",
          TooltipLong=u"API 685 / JB/T 7742 无泄漏磁力驱动泵、屏蔽电泵及气动双隔膜泵(AODD)，含公共底座、隔离套/屏蔽电机筒、泵头与端吸/顶排法兰",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"磁力泵/屏蔽泵/隔膜泵主要几何参数")
@param(L_BASE=LENGTH, TooltipShort=u"底座长度", TooltipLong=u"公共底座长度 L_BASE (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底座宽度", TooltipLong=u"公共底座宽度 W_BASE (mm)")
@param(H_CEN=LENGTH, TooltipShort=u"中心高", TooltipLong=u"底座底面至泵轴中心线高度 H_CEN (mm)", Ask4Dist=True)
@param(D_SUC=LENGTH, TooltipShort=u"吸入口外径", TooltipLong=u"吸入口接管外径 D_SUC (mm)")
@param(D_DIS=LENGTH, TooltipShort=u"排出口外径", TooltipLong=u"排出口接管外径 D_DIS (mm)")
@param(H_DIS=LENGTH, TooltipShort=u"排出口总高", TooltipLong=u"底座底面至排出口法兰面高度 H_DIS (mm)")
def EQ_PUMP_MAG_CANNED_AODD(
    s,
    L_BASE=1150.0,
    W_BASE=450.0,
    H_CEN=260.0,
    D_SUC=88.9,
    D_DIS=60.3,
    H_DIS=520.0,
    ID=u"EQ_PUMP_MAG_CANNED_AODD",
    **kw
):
    u"""磁力泵/屏蔽泵/气动双隔膜泵 (底面 Z=0, 端吸口在 -X, 顶排出口朝 +Z)。"""
    L_BASE = max(500.0, float(L_BASE))
    W_BASE = max(250.0, float(W_BASE))
    H_CEN = max(130.0, float(H_CEN))
    D_SUC = max(25.0, float(D_SUC))
    D_DIS = max(20.0, float(D_DIS))
    H_DIS = max(H_CEN + 120.0, float(H_DIS))

    h_base = 70.0
    o_main = CORNERBOX(s, L=L_BASE, W=W_BASE, H=h_base).translate((-L_BASE / 2.0, -W_BASE / 2.0, 0.0))

    # 泵壳 + 隔离套/屏蔽电机一体筒
    x_cas = -L_BASE * 0.28
    r_cas = max(120.0, W_BASE * 0.34)
    o_cas = CYLINDER(s, R=r_cas, H=140.0, O=0.0).rotateY(90.0).translate((x_cas - 70.0, 0.0, H_CEN))
    o_main.uniteWith(o_cas)
    o_cas.erase()
    o_foot = CORNERBOX(s, L=L_BASE * 0.65, W=W_BASE * 0.60, H=H_CEN - h_base).translate((x_cas - 40.0, -W_BASE * 0.30, h_base))
    o_main.uniteWith(o_foot)
    o_foot.erase()

    o_can = CYLINDER(s, R=r_cas * 0.85, H=L_BASE * 0.52, O=0.0).rotateY(90.0).translate((x_cas + 60.0, 0.0, H_CEN))
    o_main.uniteWith(o_can)
    o_can.erase()

    # 端吸口 (-X) + 顶排出口 (+Z)
    x_suc = -L_BASE / 2.0 - 90.0
    o_suc = CYLINDER(s, R=D_SUC / 2.0, H=abs(x_suc - x_cas), O=0.0).rotateY(90.0).translate((x_suc, 0.0, H_CEN))
    o_main.uniteWith(o_suc)
    o_suc.erase()
    o_fl1 = CYLINDER(s, R=D_SUC / 2.0 + 48.0, H=20.0, O=0.0).rotateY(90.0).translate((x_suc, 0.0, H_CEN))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_dis = CYLINDER(s, R=D_DIS / 2.0, H=H_DIS - H_CEN, O=0.0).translate((x_cas, 0.0, H_CEN))
    o_main.uniteWith(o_dis)
    o_dis.erase()
    o_fl2 = CYLINDER(s, R=D_DIS / 2.0 + 45.0, H=20.0, O=0.0).translate((x_cas, 0.0, H_DIS - 20.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    o_main.setColor(147)
    s.setPoint((x_suc, 0.0, H_CEN), (-1.0, 0.0, 0.0))
    s.setPoint((x_cas, 0.0, H_DIS), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_BASE', (-L_BASE / 2.0, 0.0, 0.0), (L_BASE / 2.0, 0.0, 0.0))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
