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
          TooltipShort=u"立式长轴液下泵 (API 610 VS1/VS4)",
          TooltipLong=u"API 610 VS1/VS4 型立式长轴液下泵，含安装底板(Z=0)、立式驱动电机、联轴器支架、长轴保护管、液下涡壳及底部吸入口/底板上侧排出口",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"立式长轴液下泵主要几何参数")
@param(D_PLATE=LENGTH, TooltipShort=u"安装底板外径", TooltipLong=u"方形/圆形安装底板直径或边长 D_PLATE (mm)")
@param(L_SUMP=LENGTH, TooltipShort=u"液下插深", TooltipLong=u"安装底板底面至吸入口底端总插深 L_SUMP (mm)", Ask4Dist=True)
@param(H_MOTOR=LENGTH, TooltipShort=u"水上电机总高", TooltipLong=u"安装底板顶面至电机顶部吊环总高 H_MOTOR (mm)", Ask4Dist=True)
@param(D_DIS=LENGTH, TooltipShort=u"排出口外径", TooltipLong=u"排出接管公称外径 D_DIS (mm)")
@param(D_FL_DIS=LENGTH, TooltipShort=u"排出法兰外径", TooltipLong=u"排出口连接法兰外径 D_FL_DIS (mm)")
@param(X_DIS=LENGTH, TooltipShort=u"排出口水平距", TooltipLong=u"泵中心线至排出口法兰面水平距离 X_DIS (mm)", Ask4Dist=True)
@param(Z_DIS=LENGTH, TooltipShort=u"排出口中心高", TooltipLong=u"安装底板顶面至排出口中心线高度 Z_DIS (mm)")
def EQ_PUMP_SUMP_VS4(
    s,
    D_PLATE=700.0,
    L_SUMP=1800.0,
    H_MOTOR=1100.0,
    D_DIS=88.9,
    D_FL_DIS=200.0,
    X_DIS=420.0,
    Z_DIS=260.0,
    ID=u"EQ_PUMP_SUMP_VS4",
    **kw
):
    u"""立式长轴液下泵 (安装底板底面在 Z=0, 泵轴沿 Z 轴, 排出口朝 +X, 吸入口在 -Z 底部)。"""
    D_PLATE = max(350.0, float(D_PLATE))
    L_SUMP = max(600.0, float(L_SUMP))
    H_MOTOR = max(500.0, float(H_MOTOR))
    D_DIS = max(32.0, float(D_DIS))
    D_FL_DIS = max(D_DIS + 40.0, float(D_FL_DIS))
    X_DIS = max(D_PLATE * 0.45, float(X_DIS))
    Z_DIS = max(80.0, min(H_MOTOR * 0.45, float(Z_DIS)))

    r_pl = D_PLATE / 2.0
    r_dis = D_DIS / 2.0
    r_fl = D_FL_DIS / 2.0
    r_col = max(55.0, D_DIS * 0.85)
    r_cas = max(140.0, D_DIS * 1.95)
    r_mot = max(130.0, D_PLATE * 0.30)

    # 1. 安装底板 (Z=0..25)
    o_main = CYLINDER(s, R=r_pl, H=25.0, O=0.0)

    # 2. 水上支架 + 立式电机
    h_ped = max(220.0, H_MOTOR * 0.32)
    o_ped = CYLINDER(s, R=r_mot * 0.72, H=h_ped, O=0.0).translate((0.0, 0.0, 20.0))
    o_main.uniteWith(o_ped)
    o_ped.erase()

    o_mot = CYLINDER(s, R=r_mot, H=H_MOTOR - h_ped, O=0.0).translate((0.0, 0.0, h_ped))
    o_main.uniteWith(o_mot)
    o_mot.erase()

    # 3. 液下长轴保护管 + 泵壳涡壳 + 底部吸入口短管
    z_cas = -L_SUMP + r_cas * 0.85 + 80.0
    o_col = CYLINDER(s, R=r_col, H=abs(z_cas) + 10.0, O=0.0).translate((0.0, 0.0, z_cas))
    o_main.uniteWith(o_col)
    o_col.erase()

    o_cas = CYLINDER(s, R=r_cas, H=r_cas * 1.1, O=0.0).translate((0.0, 0.0, z_cas - r_cas * 0.55))
    o_main.uniteWith(o_cas)
    o_cas.erase()

    o_suc = CYLINDER(s, R=r_dis * 1.15, H=abs(z_cas - (-L_SUMP)) + 20.0, O=0.0).translate((0.0, 0.0, -L_SUMP))
    o_main.uniteWith(o_suc)
    o_suc.erase()

    # 4. 旁侧立式排出管 + 水平弯转出口法兰
    x_pipe = min(X_DIS - 110.0, r_pl * 0.68)
    o_riser = CYLINDER(s, R=r_dis, H=Z_DIS - z_cas + r_dis, O=0.0).translate((x_pipe, 0.0, z_cas))
    o_main.uniteWith(o_riser)
    o_riser.erase()
    o_tie = CORNERBOX(s, L=x_pipe, W=r_dis * 1.6, H=r_dis * 1.6).translate((0.0, -r_dis * 0.8, z_cas - r_dis * 0.8))
    o_main.uniteWith(o_tie)
    o_tie.erase()

    o_out = CYLINDER(s, R=r_dis, H=X_DIS - x_pipe, O=0.0).rotateY(90.0).translate((x_pipe, 0.0, Z_DIS))
    o_main.uniteWith(o_out)
    o_out.erase()
    o_fl = CYLINDER(s, R=r_fl, H=20.0, O=0.0).rotateY(90.0).translate((X_DIS - 20.0, 0.0, Z_DIS))
    o_main.uniteWith(o_fl)
    o_fl.erase()

    o_main.setColor(147)
    s.setPoint((X_DIS, 0.0, Z_DIS), (1.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, -L_SUMP), (0.0, 0.0, -1.0))
    s.setLinearDimension('L_SUMP', (0.0, 0.0, 0.0), (0.0, 0.0, -L_SUMP))
    s.setLinearDimension('H_MOTOR', (0.0, 0.0, 25.0), (0.0, 0.0, 25.0 + H_MOTOR))
    s.setLinearDimension('X_DIS', (0.0, 0.0, Z_DIS), (X_DIS, 0.0, Z_DIS))
