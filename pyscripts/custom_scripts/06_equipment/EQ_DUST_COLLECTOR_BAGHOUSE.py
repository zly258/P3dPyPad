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
          TooltipShort=u"脉冲袋式除尘器 (GB/T 6719 / HJ 2020)",
          TooltipLong=u"GB/T 6719 / HJ 2020 脉冲喷吹袋式除尘器，含四立柱支腿、锥形灰斗、加强筋滤袋箱体、顶部净气室与喷吹气包，及进气/净气/压缩空气/灰斗出口四法兰接管",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"脉冲袋式除尘器箱体外形、灰斗支腿高度及四接口尺寸")
@param(L_BOX=LENGTH, TooltipShort=u"箱体长度", TooltipLong=u"除尘器滤袋箱体沿 X 方向长度 L (mm)", Ask4Dist=True)
@param(W_BOX=LENGTH, TooltipShort=u"箱体宽度", TooltipLong=u"除尘器滤袋箱体沿 Y 方向宽度 W (mm)", Ask4Dist=True)
@param(H_BOX=LENGTH, TooltipShort=u"箱体高度", TooltipLong=u"滤袋箱体及顶部净气室总高 (mm)", Ask4Dist=True)
@param(H_HOPPER=LENGTH, TooltipShort=u"灰斗高度", TooltipLong=u"锥形灰斗竖向高度 (mm)")
@param(H_LEG=LENGTH, TooltipShort=u"支腿净高", TooltipLong=u"地面 Z=0 至灰斗出口法兰面高度 (mm)")
@param(D_GAS=LENGTH, TooltipShort=u"进出风管径", TooltipLong=u"含尘进气/净气出口圆管外径 (mm)")
@param(D_AIR=LENGTH, TooltipShort=u"压缩空气管径", TooltipLong=u"脉冲喷吹气包压缩空气接管外径 (mm)")
@param(D_ASH=LENGTH, TooltipShort=u"灰斗出口径", TooltipLong=u"灰斗底部卸灰法兰口外径 (mm)")
def EQ_DUST_COLLECTOR_BAGHOUSE(
    s,
    L_BOX=1800.0,
    W_BOX=1400.0,
    H_BOX=2800.0,
    H_HOPPER=1100.0,
    H_LEG=1200.0,
    D_GAS=323.9,
    D_AIR=60.3,
    D_ASH=273.0,
    ID=u"EQ_DUST_COLLECTOR_BAGHOUSE",
    **kw
):
    u"""GB/T 6719 / HJ 2020 脉冲袋式除尘器 (支腿底面在 Z=0；Port1 进气 -X，Port2 净气 +X，Port3 压缩空气 +Y，Port4 灰斗出口 -Z)。"""
    L_BOX = max(1200.0, float(L_BOX))
    W_BOX = max(900.0, float(W_BOX))
    H_BOX = max(1800.0, float(H_BOX))
    H_HOPPER = max(700.0, float(H_HOPPER))
    H_LEG = max(700.0, float(H_LEG))
    D_GAS = max(160.0, float(D_GAS))
    D_AIR = max(32.0, float(D_AIR))
    D_ASH = max(160.0, float(D_ASH))

    z_hop_top = H_LEG + H_HOPPER
    z_box_top = z_hop_top + H_BOX

    # 1. 主滤袋箱体 (Z: z_hop_top -> z_box_top)
    o_main = CORNERBOX(s, L=L_BOX, W=W_BOX, H=H_BOX).translate((-L_BOX * 0.5, -W_BOX * 0.5, z_hop_top))

    # 箱体外部垂直加强筋与顶部净气室压檐
    rib_t = max(35.0, min(80.0, L_BOX * 0.022))
    o_plenum = CORNERBOX(s, L=L_BOX + 2.0 * rib_t, W=W_BOX + 2.0 * rib_t, H=max(260.0, H_BOX * 0.14)).translate(
        (-L_BOX * 0.5 - rib_t, -W_BOX * 0.5 - rib_t, z_box_top - max(260.0, H_BOX * 0.14))
    )
    o_main.uniteWith(o_plenum)
    o_plenum.erase()

    for sx in (-0.30, 0.0, 0.30):
        o_rib = CORNERBOX(s, L=rib_t, W=W_BOX + 2.0 * rib_t, H=H_BOX * 0.85).translate(
            (sx * L_BOX - rib_t * 0.5, -W_BOX * 0.5 - rib_t, z_hop_top + 20.0)
        )
        o_main.uniteWith(o_rib)
        o_rib.erase()

    # 2. 锥形灰斗（四棱台锥体等效多段圆锥/过渡斗 + 灰斗底口短节与法兰，底口法兰面精确位于 Z = H_LEG）
    r_ash = D_ASH * 0.5
    r_ash_fl = r_ash + max(45.0, D_ASH * 0.18)
    t_ash_fl = max(20.0, min(32.0, D_ASH * 0.08))
    h_ash_neck = max(120.0, H_HOPPER * 0.12)
    r_hop_top = min(L_BOX, W_BOX) * 0.48
    o_hop = CONE(s, R1=r_ash * 1.15, R2=r_hop_top, H=H_HOPPER - h_ash_neck + 40.0).translate(
        (0.0, 0.0, H_LEG + h_ash_neck - 10.0)
    )
    o_main.uniteWith(o_hop)
    o_hop.erase()

    # 灰斗与矩形箱体底部过渡裙座框（保证箱体四角与灰斗无缝融合）
    o_skirt = CORNERBOX(s, L=L_BOX * 0.92, W=W_BOX * 0.92, H=max(140.0, H_HOPPER * 0.18)).translate(
        (-L_BOX * 0.46, -W_BOX * 0.46, z_hop_top - max(140.0, H_HOPPER * 0.18) + 20.0)
    )
    o_main.uniteWith(o_skirt)
    o_skirt.erase()

    # 灰斗底部卸灰接管与法兰 (Port 4, Z = H_LEG, dir = (0, 0, -1))
    o_ash_n = CYLINDER(s, R=r_ash, H=h_ash_neck + 40.0, O=0.0).translate((0.0, 0.0, H_LEG))
    o_main.uniteWith(o_ash_n)
    o_ash_n.erase()
    o_ash_fl = CYLINDER(s, R=r_ash_fl, H=t_ash_fl, O=0.0).translate((0.0, 0.0, H_LEG))
    o_main.uniteWith(o_ash_fl)
    o_ash_fl.erase()

    # 3. 四角立柱支腿（从 Z=0 向上延伸并接入箱体底部）+ 底板
    leg_w = max(90.0, min(240.0, min(L_BOX, W_BOX) * 0.075))
    bp_w = leg_w * 1.8
    bp_t = max(20.0, min(36.0, leg_w * 0.18))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx = sx * (L_BOX * 0.5 - leg_w * 0.5)
            ly = sy * (W_BOX * 0.5 - leg_w * 0.5)
            o_leg = CORNERBOX(s, L=leg_w, W=leg_w, H=z_hop_top + 60.0).translate(
                (lx - leg_w * 0.5, ly - leg_w * 0.5, 0.0)
            )
            o_main.uniteWith(o_leg)
            o_leg.erase()
            o_bp = CORNERBOX(s, L=bp_w, W=bp_w, H=bp_t).translate((lx - bp_w * 0.5, ly - bp_w * 0.5, 0.0))
            o_main.uniteWith(o_bp)
            o_bp.erase()

    # 4. 含尘气体进口 (-X, Port 1) 与净气出口 (+X, Port 2)
    r_gas = D_GAS * 0.5
    r_gas_fl = r_gas + max(55.0, D_GAS * 0.16)
    t_gas_fl = max(22.0, min(36.0, D_GAS * 0.06))
    ext_gas = max(260.0, D_GAS * 0.65)
    x_in_port = -L_BOX * 0.5 - ext_gas
    x_out_port = L_BOX * 0.5 + ext_gas
    z_in = z_hop_top + max(r_gas_fl + 80.0, H_BOX * 0.22)
    z_out = z_box_top - max(r_gas_fl + 80.0, H_BOX * 0.18)

    o_in = CYLINDER(s, R=r_gas, H=ext_gas + 80.0, O=0.0).rotateY(90.0).translate((x_in_port, 0.0, z_in))
    o_main.uniteWith(o_in)
    o_in.erase()
    o_in_fl = CYLINDER(s, R=r_gas_fl, H=t_gas_fl, O=0.0).rotateY(90.0).translate((x_in_port, 0.0, z_in))
    o_main.uniteWith(o_in_fl)
    o_in_fl.erase()

    o_out = CYLINDER(s, R=r_gas, H=ext_gas + 80.0, O=0.0).rotateY(90.0).translate((L_BOX * 0.5 - 80.0, 0.0, z_out))
    o_main.uniteWith(o_out)
    o_out.erase()
    o_out_fl = CYLINDER(s, R=r_gas_fl, H=t_gas_fl, O=0.0).rotateY(90.0).translate((x_out_port - t_gas_fl, 0.0, z_out))
    o_main.uniteWith(o_out_fl)
    o_out_fl.erase()

    # 5. 侧挂脉冲喷吹气包 (+Y 侧上部) + 压缩空气法兰接口 (+Y, Port 3)
    r_tank = max(90.0, min(200.0, W_BOX * 0.08))
    y_tank = W_BOX * 0.5 + rib_t + r_tank + 45.0
    z_tank = z_box_top - max(220.0, H_BOX * 0.14)
    l_tank = L_BOX * 0.78
    o_tank = CYLINDER(s, R=r_tank, H=l_tank, O=0.0).rotateY(90.0).translate((-l_tank * 0.5, y_tank, z_tank))
    o_main.uniteWith(o_tank)
    o_tank.erase()

    # 脉冲喷吹支管将气包与箱体净气室刚性连接
    for sx in (-0.30, 0.0, 0.30):
        o_p = CYLINDER(s, R=max(24.0, r_tank * 0.28), H=r_tank + rib_t + 100.0, O=0.0).rotateX(-90.0).translate(
            (sx * l_tank, W_BOX * 0.5 - 40.0, z_tank)
        )
        o_main.uniteWith(o_p)
        o_p.erase()

    r_air = D_AIR * 0.5
    r_air_fl = r_air + max(42.0, D_AIR * 0.65)
    t_air_fl = max(18.0, min(26.0, D_AIR * 0.25))
    ext_air = max(150.0, r_tank + 90.0)
    y_air_port = y_tank + ext_air
    o_air = CYLINDER(s, R=r_air, H=ext_air + 20.0, O=0.0).rotateX(-90.0).translate((0.0, y_tank - 20.0, z_tank))
    o_main.uniteWith(o_air)
    o_air.erase()
    o_air_fl = CYLINDER(s, R=r_air_fl, H=t_air_fl, O=0.0).rotateX(-90.0).translate((0.0, y_air_port - t_air_fl, z_tank))
    o_main.uniteWith(o_air_fl)
    o_air_fl.erase()

    # 4 个法兰端口
    o_main.setColor(155)
    s.setPoint((x_in_port, 0.0, z_in), (-1.0, 0.0, 0.0))
    s.setPoint((x_out_port, 0.0, z_out), (1.0, 0.0, 0.0))
    s.setPoint((0.0, y_air_port, z_tank), (0.0, 1.0, 0.0))
    s.setPoint((0.0, 0.0, H_LEG), (0.0, 0.0, -1.0))

    s.setLinearDimension('L_BOX', (-L_BOX * 0.5, 0.0, z_box_top), (L_BOX * 0.5, 0.0, z_box_top))
    s.setLinearDimension('W_BOX', (0.0, -W_BOX * 0.5, z_box_top), (0.0, W_BOX * 0.5, z_box_top))
    s.setLinearDimension('H_BOX', (0.0, 0.0, z_hop_top), (0.0, 0.0, z_box_top))
