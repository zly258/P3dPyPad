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

@activate(Group="Instrument",
          TooltipShort=u"超声波/涡轮流量计 (Inline Flowmeter)",
          TooltipLong=u"管段式超声波流量计与液体/气体涡轮流量计，含双端法兰测量管段、斜插式换能器/传感器颈座及顶部智能变送器表头",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"超声波/涡轮流量计主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"测量管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面总长 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(H_TOT=LENGTH, TooltipShort=u"表头总高", TooltipLong=u"管道中心至变送器表头顶端高度 H_TOT (mm)", Ask4Dist=True)
def INST_FLOW_ULTRASONIC_TURBINE(
    s,
    D=114.3,
    L_FACE=360.0,
    D_FL=230.0,
    C_FL=24.0,
    H_TOT=290.0,
    ID=u"INST_FLOW_ULTRASONIC_TURBINE",
    **kw
):
    u"""超声波/涡轮流量计 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(25.0, float(D))
    L_FACE = max(160.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    H_TOT = max(D * 0.8 + 140.0, float(H_TOT))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0

    # 1. 双端法兰 + 测量管段
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.12, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 斜插换能器凸台（两侧倾斜声道特征）
    for sx in (-1.0, 1.0):
        o_tx = CYLINDER(s, R=18.0, H=r_p + 55.0, O=0.0).rotateY(sx * 45.0).translate((sx * L_FACE * 0.16, 0.0, 0.0))
        o_main.uniteWith(o_tx)
        o_tx.erase()

    # 3. 顶部颈座 + 变送器表头
    r_head = 65.0
    z_head = H_TOT - r_head
    o_neck = CYLINDER(s, R=22.0, H=z_head, O=0.0)
    o_main.uniteWith(o_neck)
    o_neck.erase()
    o_head = CYLINDER(s, R=r_head, H=110.0, O=0.0).rotateX(-90.0).translate((0.0, -55.0, z_head))
    o_main.uniteWith(o_head)
    o_head.erase()

    o_main.setColor(145)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
