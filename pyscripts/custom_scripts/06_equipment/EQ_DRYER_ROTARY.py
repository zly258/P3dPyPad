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
          TooltipShort=u"回转圆筒干燥机 (干燥设备)",
          TooltipLong=u"卧式回转圆筒干燥机总成，含回转主筒体、双滚圈与托轮底座、大齿圈及传动底座、前进料罩(湿料进+热风进)与后出料罩(干料出+尾气出)",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"回转圆筒干燥机筒体直径、筒长、中心高及进出口包络尺寸")
@param(D_DRUM=LENGTH, TooltipShort=u"筒体直径", TooltipLong=u"回转圆筒公称直径 D (mm)")
@param(L_DRUM=LENGTH, TooltipShort=u"筒体长度", TooltipLong=u"回转圆筒有效长度 L (mm)", Ask4Dist=True)
@param(H_CENTER=LENGTH, TooltipShort=u"中心高度", TooltipLong=u"基础底面至筒体中心线高度 H (mm)", Ask4Dist=True)
@param(L_HOOD=LENGTH, TooltipShort=u"端罩长度", TooltipLong=u"进料罩与出料罩轴向长度 (mm)")
@param(D_GAS=LENGTH, TooltipShort=u"风口直径", TooltipLong=u"热风进口与尾气出口接管直径 (mm)")
@param(D_MAT=LENGTH, TooltipShort=u"料口直径", TooltipLong=u"湿料进口与干料出口接管直径 (mm)")
def EQ_DRYER_ROTARY(
    s,
    D_DRUM=800.0,
    L_DRUM=6000.0,
    H_CENTER=1100.0,
    L_HOOD=750.0,
    D_GAS=350.0,
    D_MAT=250.0,
    ID=u"EQ_DRYER_ROTARY",
    **kw
):
    u"""卧式回转圆筒干燥机 (筒体沿 X:[0, L_DRUM], 底座底面在 Z=-H_CENTER, 4 端口: 湿料进/干料出/热风进/尾气出)。"""
    D_DRUM = max(600.0, float(D_DRUM))
    R_D = D_DRUM / 2.0
    L_DRUM = max(2500.0, float(L_DRUM))
    H_CENTER = max(R_D + 380.0, float(H_CENTER))
    L_HOOD = max(450.0, float(L_HOOD))
    D_GAS = max(150.0, min(D_DRUM * 0.65, float(D_GAS)))
    D_MAT = max(120.0, min(D_DRUM * 0.45, float(D_MAT)))

    # 1. 回转主筒体 (x: 0 -> L_DRUM)
    o_main = CYLINDER(s, R=R_D, H=L_DRUM, O=0.0).rotateY(90.0)

    # 2. 双滚圈 (Tyres) + 托轮支座底座 + 传动大齿圈与减速机台
    tyre_r = R_D + max(70.0, D_DRUM * 0.08)
    tyre_w = max(140.0, D_DRUM * 0.14)
    base_h = max(180.0, H_CENTER - tyre_r + 40.0)
    for x_t in (L_DRUM * 0.22, L_DRUM * 0.78):
        o_tyre = CYLINDER(s, R=tyre_r, H=tyre_w, O=0.0).rotateY(90.0).translate((x_t - tyre_w / 2.0, 0.0, 0.0))
        o_main.uniteWith(o_tyre)
        o_tyre.erase()

        # 托轮底座（左右双托轮支墩 + 公共底板）
        ped_l = tyre_w * 1.8
        ped_w = tyre_r * 2.15
        o_base = CORNERBOX(s, L=ped_l, W=ped_w, H=max(80.0, base_h * 0.35)).translate((x_t - ped_l / 2.0, -ped_w / 2.0, -H_CENTER))
        o_main.uniteWith(o_base)
        o_base.erase()

        for sy in (-1.0, 1.0):
            o_rol = CYLINDER(s, R=max(110.0, D_DRUM * 0.13), H=tyre_w * 1.15, O=0.0).rotateY(90.0).translate((x_t - tyre_w * 0.575, sy * (tyre_r * 0.72), -(tyre_r * 0.72)))
            o_main.uniteWith(o_rol)
            o_rol.erase()
            o_col = CORNERBOX(s, L=tyre_w * 1.35, W=max(140.0, D_DRUM * 0.16), H=H_CENTER - tyre_r * 0.55).translate((x_t - tyre_w * 0.675, sy * (tyre_r * 0.72) - max(70.0, D_DRUM * 0.08), -H_CENTER))
            o_main.uniteWith(o_col)
            o_col.erase()

    # 传动大齿圈 (靠进料侧) + 驱动箱
    x_gear = L_DRUM * 0.36
    gear_r = R_D + max(110.0, D_DRUM * 0.11)
    gear_w = max(120.0, D_DRUM * 0.11)
    o_gear = CYLINDER(s, R=gear_r, H=gear_w, O=0.0).rotateY(90.0).translate((x_gear - gear_w / 2.0, 0.0, 0.0))
    o_main.uniteWith(o_gear)
    o_gear.erase()

    drv_w = max(280.0, D_DRUM * 0.32)
    drv_l = max(550.0, D_DRUM * 0.55)
    drv_h = max(260.0, H_CENTER - gear_r * 0.25)
    o_drv = CORNERBOX(s, L=drv_l, W=drv_w, H=drv_h).translate((x_gear - drv_l / 2.0, gear_r * 0.75, -H_CENTER))
    o_main.uniteWith(o_drv)
    o_drv.erase()

    # 3. 前进料密封罩 (-X) 与后出料密封罩 (+X)
    hood_w = D_DRUM + max(180.0, D_DRUM * 0.18)
    hood_h = D_DRUM + max(240.0, D_DRUM * 0.24)
    z_hbot = -hood_h / 2.0
    z_htop = hood_h / 2.0

    o_hf = CORNERBOX(s, L=L_HOOD, W=hood_w, H=hood_h).translate((-L_HOOD + 20.0, -hood_w / 2.0, z_hbot))
    o_main.uniteWith(o_hf)
    o_hf.erase()

    o_hr = CORNERBOX(s, L=L_HOOD, W=hood_w, H=hood_h).translate((L_DRUM - 20.0, -hood_w / 2.0, z_hbot))
    o_main.uniteWith(o_hr)
    o_hr.erase()

    # 4. 四个工艺接管与法兰:
    # Port 1: 湿料进口 (前进料罩顶部 +Z)
    # Port 2: 干料出口 (后出料罩底部 -Z)
    # Port 3: 热风进口 (前进料罩前端 -X)
    # Port 4: 尾气出口 (后出料罩顶部 +Z)
    noz_ext = max(200.0, D_DRUM * 0.18)
    fl_t = 24.0
    r_mat = D_MAT / 2.0
    r_gas = D_GAS / 2.0

    # Port 1: 湿料进
    x_p1 = -L_HOOD * 0.48 + 20.0
    z_p1 = z_htop + noz_ext
    o_p1 = CYLINDER(s, R=r_mat, H=noz_ext + 40.0, O=0.0).translate((x_p1, 0.0, z_htop - 40.0))
    o_p1f = CYLINDER(s, R=r_mat + 45.0, H=fl_t, O=0.0).translate((x_p1, 0.0, z_p1 - fl_t))
    o_main.uniteWith(o_p1); o_p1.erase()
    o_main.uniteWith(o_p1f); o_p1f.erase()

    # Port 2: 干料出
    x_p2 = L_DRUM + L_HOOD * 0.48 - 20.0
    z_p2 = z_hbot - noz_ext
    o_p2 = CYLINDER(s, R=r_mat, H=noz_ext + 40.0, O=0.0).translate((x_p2, 0.0, z_p2))
    o_p2f = CYLINDER(s, R=r_mat + 45.0, H=fl_t, O=0.0).translate((x_p2, 0.0, z_p2))
    o_main.uniteWith(o_p2); o_p2.erase()
    o_main.uniteWith(o_p2f); o_p2f.erase()

    # Port 3: 热风进 (-X 端)
    x_p3 = -L_HOOD + 20.0 - noz_ext
    o_p3 = CYLINDER(s, R=r_gas, H=noz_ext + 40.0, O=0.0).rotateY(90.0).translate((x_p3, 0.0, 0.0))
    o_p3f = CYLINDER(s, R=r_gas + 50.0, H=fl_t, O=0.0).rotateY(90.0).translate((x_p3, 0.0, 0.0))
    o_main.uniteWith(o_p3); o_p3.erase()
    o_main.uniteWith(o_p3f); o_p3f.erase()

    # Port 4: 尾气出 (后出料罩顶部 +Z)
    x_p4 = L_DRUM + L_HOOD * 0.48 - 20.0
    z_p4 = z_htop + noz_ext
    o_p4 = CYLINDER(s, R=r_gas, H=noz_ext + 40.0, O=0.0).translate((x_p4, 0.0, z_htop - 40.0))
    o_p4f = CYLINDER(s, R=r_gas + 50.0, H=fl_t, O=0.0).translate((x_p4, 0.0, z_p4 - fl_t))
    o_main.uniteWith(o_p4); o_p4.erase()
    o_main.uniteWith(o_p4f); o_p4f.erase()

    o_main.setColor(155)
    s.setPoint((x_p1, 0.0, z_p1), (0.0, 0.0, 1.0))
    s.setPoint((x_p2, 0.0, z_p2), (0.0, 0.0, -1.0))
    s.setPoint((x_p3, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_p4, 0.0, z_p4), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_DRUM', (0.0, 0.0, 0.0), (L_DRUM, 0.0, 0.0))
    s.setLinearDimension('H_CENTER', (L_DRUM * 0.5, 0.0, -H_CENTER), (L_DRUM * 0.5, 0.0, 0.0))
