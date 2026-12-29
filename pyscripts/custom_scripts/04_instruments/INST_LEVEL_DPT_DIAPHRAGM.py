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
          TooltipShort=u"双法兰远传差压液位计 (Dual-Flange DPT)",
          TooltipLong=u"储罐/塔器液位测量用双法兰远传差压液位变送器，含上下膜片密封安装法兰、远传毛细管保护槽及差压变送器表头",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"双法兰远传差压液位计主要几何参数")
@param(D_FL=LENGTH, TooltipShort=u"安装法兰外径", TooltipLong=u"上下膜片密封法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"膜片法兰厚度 C_FL (mm)")
@param(H_SPAN=LENGTH, TooltipShort=u"液位测量跨距", TooltipLong=u"下法兰中心至上法兰中心竖向跨距 H_SPAN (mm)", Ask4Dist=True)
@param(X_OFF=LENGTH, TooltipShort=u"变送器外伸距", TooltipLong=u"法兰密封面至变送器中心线水平外伸距离 X_OFF (mm)", Ask4Dist=True)
def INST_LEVEL_DPT_DIAPHRAGM(
    s,
    D_FL=200.0,
    C_FL=24.0,
    H_SPAN=1500.0,
    X_OFF=240.0,
    ID=u"INST_LEVEL_DPT_DIAPHRAGM",
    **kw
):
    u"""双法兰远传差压液位计 (Port 1 在 (0,0,0) 朝 -X 下取压, Port 2 在 (0,0,H_SPAN) 朝 -X 上取压)。"""
    D_FL = max(120.0, float(D_FL))
    C_FL = max(14.0, float(C_FL))
    H_SPAN = max(400.0, float(H_SPAN))
    X_OFF = max(140.0, float(X_OFF))

    r_fl = D_FL / 2.0

    # 1. 下膜片法兰 (Z=0) + 上膜片法兰 (Z=H_SPAN)
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0)
    o_fl_top = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((0.0, 0.0, H_SPAN))
    o_main.uniteWith(o_fl_top)
    o_fl_top.erase()

    # 2. 膜盒过渡肩 + 毛细管保护管连接至中部变送器
    z_tx = H_SPAN * 0.45
    for pz in (0.0, H_SPAN):
        o_cap = CYLINDER(s, R=32.0, H=X_OFF, O=0.0).rotateY(90.0).translate((0.0, 0.0, pz))
        o_main.uniteWith(o_cap)
        o_cap.erase()
    o_tube = CYLINDER(s, R=12.0, H=H_SPAN, O=0.0).translate((X_OFF, 0.0, 0.0))
    o_main.uniteWith(o_tube)
    o_tube.erase()

    # 3. 差压变送器膜盒体 + 顶部表头
    o_cell = CORNERBOX(s, L=110.0, W=110.0, H=120.0).translate((X_OFF - 55.0, -55.0, z_tx - 60.0))
    o_main.uniteWith(o_cell)
    o_cell.erase()
    o_head = CYLINDER(s, R=55.0, H=110.0, O=0.0).rotateX(-90.0).translate((X_OFF, -55.0, z_tx + 120.0))
    o_main.uniteWith(o_head)
    o_head.erase()
    o_neck = CYLINDER(s, R=20.0, H=80.0, O=0.0).translate((X_OFF, 0.0, z_tx + 50.0))
    o_main.uniteWith(o_neck)
    o_neck.erase()

    o_main.setColor(145)

    # v3 refinement: silver flange face rings & muted bronze cap bolts
    _v3_d1 = CYLINDER(s, R=D_FL * 0.51, H=max(4.0, C_FL * 0.25), O=D_FL * 0.35).rotateY(90.0).translate((C_FL * 0.75, 0.0, 0.0))
    _v3_d2 = CYLINDER(s, R=D_FL * 0.51, H=max(4.0, C_FL * 0.25), O=D_FL * 0.35).rotateY(90.0).translate((C_FL * 0.75, 0.0, H_SPAN))
    _v3_d1.uniteWith(_v3_d2); _v3_d2.erase()
    _v3_d1.setColor(253)

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, H_SPAN), (-1.0, 0.0, 0.0))
    s.setLinearDimension('H_SPAN', (0.0, 0.0, 0.0), (0.0, 0.0, H_SPAN))
    s.setLinearDimension('X_OFF', (0.0, 0.0, z_tx), (X_OFF, 0.0, z_tx))
