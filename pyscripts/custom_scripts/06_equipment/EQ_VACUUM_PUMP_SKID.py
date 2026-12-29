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
          TooltipShort=u"真空泵撬装机组 (JB/T 7255)",
          TooltipLong=u"JB/T 7255 /《化工机械手册》液环/干式螺杆/罗茨真空泵成套撬装机组，含撬装钢底座、电机、真空泵头、立式汽水分离罐、换热器与吸/排气接管",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"真空泵机组主要几何参数")
@param(L_SKID=LENGTH, TooltipShort=u"撬块长度", TooltipLong=u"公共撬装底座长度 L_SKID (mm)", Ask4Dist=True)
@param(W_SKID=LENGTH, TooltipShort=u"撬块宽度", TooltipLong=u"公共撬装底座宽度 W_SKID (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"机组总高", TooltipLong=u"底座底面至分离罐顶端总高度 H_TOT (mm)", Ask4Dist=True)
@param(D_SEP=LENGTH, TooltipShort=u"分离罐直径", TooltipLong=u"汽水分离罐外径 D_SEP (mm)")
@param(D_SUC=LENGTH, TooltipShort=u"吸气口外径", TooltipLong=u"真空吸气接管外径 D_SUC (mm)")
@param(D_EXH=LENGTH, TooltipShort=u"排气口外径", TooltipLong=u"分离罐顶部排气接管外径 D_EXH (mm)")
def EQ_VACUUM_PUMP_SKID(
    s,
    L_SKID=2200.0,
    W_SKID=1350.0,
    H_TOT=1750.0,
    D_SEP=550.0,
    D_SUC=114.3,
    D_EXH=88.9,
    ID=u"EQ_VACUUM_PUMP_SKID",
    **kw
):
    u"""真空泵撬装机组 (底面 Z=0, 撬块中心在 XY 原点)。"""
    L_SKID = max(1200.0, float(L_SKID))
    W_SKID = max(800.0, float(W_SKID))
    H_TOT = max(1000.0, float(H_TOT))
    D_SEP = max(300.0, min(W_SKID * 0.55, float(D_SEP)))
    D_SUC = max(32.0, float(D_SUC))
    D_EXH = max(32.0, float(D_EXH))

    h_base = 120.0
    o_main = CORNERBOX(s, L=L_SKID, W=W_SKID, H=h_base).translate((-L_SKID / 2.0, -W_SKID / 2.0, 0.0))

    # 1. 前侧：真空泵头 + 驱动电机
    y_pump = -W_SKID * 0.22
    h_cen = h_base + 260.0
    o_pump = CYLINDER(s, R=180.0, H=L_SKID * 0.28, O=0.0).rotateY(90.0).translate((-L_SKID * 0.36, y_pump, h_cen))
    o_main.uniteWith(o_pump)
    o_pump.erase()
    o_pfoot = CORNERBOX(s, L=L_SKID * 0.24, W=260.0, H=h_cen - h_base).translate((-L_SKID * 0.34, y_pump - 130.0, h_base))
    o_main.uniteWith(o_pfoot)
    o_pfoot.erase()

    o_mot = CYLINDER(s, R=160.0, H=L_SKID * 0.30, O=0.0).rotateY(90.0).translate((L_SKID * 0.05, y_pump, h_cen))
    o_main.uniteWith(o_mot)
    o_mot.erase()
    o_mfoot = CORNERBOX(s, L=L_SKID * 0.26, W=240.0, H=h_cen - h_base).translate((L_SKID * 0.07, y_pump - 120.0, h_base))
    o_main.uniteWith(o_mfoot)
    o_mfoot.erase()

    # 2. 后侧：立式汽水分离罐 + 管壳冷却器
    y_sep = W_SKID * 0.22
    x_sep = -L_SKID * 0.20
    r_sep = D_SEP / 2.0
    h_sep = H_TOT - h_base - 180.0
    o_sep = CYLINDER(s, R=r_sep, H=h_sep, O=0.0).translate((x_sep, y_sep, h_base))
    o_main.uniteWith(o_sep)
    o_sep.erase()
    o_head = ELLIPSOIDHEAD(s, R=r_sep).translate((x_sep, y_sep, h_base + h_sep - 2.0))
    o_main.uniteWith(o_head)
    o_head.erase()

    # 换热器
    o_hx = CYLINDER(s, R=130.0, H=L_SKID * 0.38, O=0.0).rotateY(90.0).translate((x_sep + r_sep + 60.0, y_sep, h_base + 220.0))
    o_main.uniteWith(o_hx)
    o_hx.erase()
    for sx in (0.12, 0.35):
        o_leg = CORNERBOX(s, L=60.0, W=200.0, H=220.0).translate((L_SKID * sx, y_sep - 100.0, h_base))
        o_main.uniteWith(o_leg)
        o_leg.erase()

    # 3. 吸气口（泵头上方）与排气口（分离罐顶）
    x_suc = -L_SKID * 0.25
    z_suc = h_cen + 320.0
    o_suc = CYLINDER(s, R=D_SUC / 2.0, H=320.0, O=0.0).translate((x_suc, y_pump, h_cen))
    o_main.uniteWith(o_suc)
    o_suc.erase()
    o_fl1 = CYLINDER(s, R=D_SUC / 2.0 + 50.0, H=20.0, O=0.0).translate((x_suc, y_pump, z_suc - 20.0))
    o_main.uniteWith(o_fl1)
    o_fl1.erase()

    o_exh = CYLINDER(s, R=D_EXH / 2.0, H=220.0, O=0.0).translate((x_sep, y_sep, H_TOT - 220.0))
    o_main.uniteWith(o_exh)
    o_exh.erase()
    o_fl2 = CYLINDER(s, R=D_EXH / 2.0 + 45.0, H=20.0, O=0.0).translate((x_sep, y_sep, H_TOT - 20.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    o_main.setColor(252)
    s.setPoint((x_suc, y_pump, z_suc), (0.0, 0.0, 1.0))
    s.setPoint((x_sep, y_sep, H_TOT), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_SKID', (-L_SKID / 2.0, 0.0, 0.0), (L_SKID / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_SKID', (0.0, -W_SKID / 2.0, 0.0), (0.0, W_SKID / 2.0, 0.0))
    s.setLinearDimension('H_TOT', (x_sep, y_sep, 0.0), (x_sep, y_sep, H_TOT))
