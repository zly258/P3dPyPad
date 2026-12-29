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

@activate(Group="Valve",
          TooltipShort=u"密闭取样箱 (Closed-Loop Sampling System)",
          TooltipLong=u"石化有毒有害/易挥发介质在线密闭取样箱，含不锈钢防爆箱体、视窗门框、顶置盘管样品冷却器、取样钢瓶占位与进出吹扫接管",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="SW")
@group("MainDimensions", TooltipLong=u"密闭取样箱主要几何参数")
@param(W_BOX=LENGTH, TooltipShort=u"箱体宽度", TooltipLong=u"密闭取样箱宽度 W_BOX (mm)", Ask4Dist=True)
@param(D_BOX=LENGTH, TooltipShort=u"箱体厚度", TooltipLong=u"密闭取样箱前后进深 D_BOX (mm)")
@param(H_BOX=LENGTH, TooltipShort=u"箱体高度", TooltipLong=u"密闭取样箱高度 H_BOX (mm)", Ask4Dist=True)
@param(D_NOZ=LENGTH, TooltipShort=u"接管外径", TooltipLong=u"工艺取样进出口接管外径 D_NOZ (mm)")
@param(L_SPAN=LENGTH, TooltipShort=u"接管跨距", TooltipLong=u"左右进出取样接管端面总跨距 L_SPAN (mm)", Ask4Dist=True)
def SPEC_SAMPLING_CLOSED_LOOP(
    s,
    W_BOX=500.0,
    D_BOX=320.0,
    H_BOX=700.0,
    D_NOZ=21.3,
    L_SPAN=640.0,
    ID=u"SPEC_SAMPLING_CLOSED_LOOP",
    **kw
):
    u"""密闭取样箱 (中心在原点, Port 1 在 X=-L_SPAN/2 朝 -X, Port 2 在 X=+L_SPAN/2 朝 +X)。"""
    W_BOX = max(300.0, float(W_BOX))
    D_BOX = max(180.0, float(D_BOX))
    H_BOX = max(400.0, float(H_BOX))
    D_NOZ = max(12.0, float(D_NOZ))
    L_SPAN = max(W_BOX + 60.0, float(L_SPAN))

    half_span = L_SPAN / 2.0

    # 1. 不锈钢箱体 + 顶部冷却器筒体
    o_main = CORNERBOX(s, L=W_BOX, W=D_BOX, H=H_BOX).translate((-W_BOX / 2.0, -D_BOX / 2.0, -H_BOX / 2.0))
    o_cool = CYLINDER(s, R=min(100.0, D_BOX * 0.35), H=240.0, O=0.0).translate((-W_BOX * 0.25, 0.0, H_BOX / 2.0 - 10.0))
    o_main.uniteWith(o_cool)
    o_cool.erase()

    # 2. 前侧视窗框 + 操作手柄凸出包络
    o_door = CORNERBOX(s, L=W_BOX * 0.85, W=24.0, H=H_BOX * 0.82).translate((-W_BOX * 0.425, -D_BOX / 2.0 - 20.0, -H_BOX * 0.41))
    o_main.uniteWith(o_door)
    o_door.erase()

    # 3. 左右工艺取样进出口接管
    o_in = CYLINDER(s, R=D_NOZ / 2.0, H=L_SPAN, O=0.0).rotateY(90.0).translate((-half_span, 0.0, 0.0))
    o_main.uniteWith(o_in)
    o_in.erase()

    o_main.setColor(155)
    s.setPoint((-half_span, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_span, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('W_BOX', (-W_BOX / 2.0, 0.0, 0.0), (W_BOX / 2.0, 0.0, 0.0))
    s.setLinearDimension('H_BOX', (0.0, 0.0, -H_BOX / 2.0), (0.0, 0.0, H_BOX / 2.0))
    s.setLinearDimension('L_SPAN', (-half_span, 0.0, 0.0), (half_span, 0.0, 0.0))
