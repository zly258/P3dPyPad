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
          TooltipShort=u"离心/螺杆压缩机与工业汽轮机 (API 617/619/611)",
          TooltipLong=u"API 617 水平剖分/筒型离心压缩机、API 619 工艺螺杆压缩机及 API 611/612 工业驱动汽轮机机组，含公共底座、驱动机、变速箱、压缩机壳体及顶部/侧向进排气口",
          LengthUnit="mm",
          Ports="2")
@group("MainDimensions", TooltipLong=u"压缩机与工业汽轮机主要几何参数")
@param(L_BASE=LENGTH, TooltipShort=u"机组底座长", TooltipLong=u"公共钢底座总长度 L_BASE (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"机组底座宽", TooltipLong=u"公共钢底座总宽度 W_BASE (mm)", Ask4Dist=True)
@param(H_CEN=LENGTH, TooltipShort=u"主轴中心高", TooltipLong=u"底座底面至转子中心线高度 H_CEN (mm)", Ask4Dist=True)
@param(D_SUC=LENGTH, TooltipShort=u"进气口外径", TooltipLong=u"进气接管外径 D_SUC (mm)")
@param(D_DIS=LENGTH, TooltipShort=u"排气口外径", TooltipLong=u"排气接管外径 D_DIS (mm)")
@param(H_NOZ=LENGTH, TooltipShort=u"接管法兰高", TooltipLong=u"底座底面至顶面进排气法兰面高度 H_NOZ (mm)")
def EQ_COMP_TURBINE_API(
    s,
    L_BASE=4600.0,
    W_BASE=2200.0,
    H_CEN=1150.0,
    D_SUC=406.4,
    D_DIS=323.9,
    H_NOZ=2350.0,
    ID=u"EQ_COMP_TURBINE_API",
    **kw
):
    u"""API 617/619/611 离心/螺杆压缩机与汽轮机 (底面 Z=0, 中心在 XY 原点)。"""
    L_BASE = max(2000.0, float(L_BASE))
    W_BASE = max(1000.0, float(W_BASE))
    H_CEN = max(550.0, float(H_CEN))
    D_SUC = max(80.0, float(D_SUC))
    D_DIS = max(65.0, float(D_DIS))
    H_NOZ = max(H_CEN + 550.0, float(H_NOZ))

    h_base = 240.0
    o_main = CORNERBOX(s, L=L_BASE, W=W_BASE, H=h_base).translate((-L_BASE / 2.0, -W_BASE / 2.0, 0.0))

    # 底座 + 支撑鞍座 + 齿轮箱 (ACI 252)
    x_comp = -L_BASE * 0.24
    r_comp = min(W_BASE * 0.34, 650.0)
    l_comp = L_BASE * 0.34
    x_drv = L_BASE * 0.26
    l_drv = L_BASE * 0.32
    o_cped = CORNERBOX(s, L=l_comp * 0.85, W=r_comp * 1.4, H=H_CEN - h_base).translate((x_comp - l_comp * 0.425, -r_comp * 0.7, h_base))
    o_main.uniteWith(o_cped); o_cped.erase()
    o_gb = CORNERBOX(s, L=L_BASE * 0.14, W=W_BASE * 0.42, H=H_CEN * 1.15).translate((-L_BASE * 0.02, -W_BASE * 0.21, h_base))
    o_main.uniteWith(o_gb); o_gb.erase()
    o_dped = CORNERBOX(s, L=l_drv * 0.85, W=r_comp * 1.25, H=H_CEN - h_base).translate((x_drv - l_drv * 0.425, -r_comp * 0.625, h_base))
    o_main.uniteWith(o_dped); o_dped.erase()
    o_main.setColor(252)

    # 1. 压缩机缸体 (-X 侧) + 水平中分法兰筋 (ACI 152)
    o_comp = CYLINDER(s, R=r_comp, H=l_comp, O=0.0).rotateY(90.0).translate((x_comp - l_comp / 2.0, 0.0, H_CEN))
    o_rib_c = CORNERBOX(s, L=l_comp * 1.02, W=r_comp * 2.24, H=max(36.0, r_comp * 0.10)).translate((x_comp - l_comp * 0.51, -r_comp * 1.12, H_CEN - max(18.0, r_comp * 0.05)))
    o_comp.uniteWith(o_rib_c); o_rib_c.erase()
    o_comp.setColor(155)

    # 2. 驱动机 (+X 侧) + 水平中分法兰筋 (ACI 142)
    o_drv = CYLINDER(s, R=r_comp * 0.88, H=l_drv, O=0.0).rotateY(90.0).translate((x_drv - l_drv / 2.0, 0.0, H_CEN))
    o_rib_d = CORNERBOX(s, L=l_drv * 1.02, W=r_comp * 2.00, H=max(32.0, r_comp * 0.09)).translate((x_drv - l_drv * 0.51, -r_comp * 1.00, H_CEN - max(16.0, r_comp * 0.045)))
    o_drv.uniteWith(o_rib_d); o_rib_d.erase()
    o_drv.setColor(147)

    # 3. 联轴器安全罩 (ACI 40)
    x_c1 = x_comp + l_comp / 2.0 - 10.0
    x_gb0 = -L_BASE * 0.02
    x_gb1 = x_gb0 + L_BASE * 0.14
    x_d0 = x_drv - l_drv / 2.0 + 10.0
    r_grd = max(80.0, r_comp * 0.34)
    o_grd = CYLINDER(s, R=r_grd, H=max(40.0, x_gb0 - x_c1 + 20.0), O=0.0).rotateY(90.0).translate((x_c1, 0.0, H_CEN))
    o_grd2 = CYLINDER(s, R=r_grd, H=max(40.0, x_d0 - x_gb1 + 20.0), O=0.0).rotateY(90.0).translate((x_gb1 - 10.0, 0.0, H_CEN))
    o_grd.uniteWith(o_grd2); o_grd2.erase()
    o_grd.setColor(47)

    # 4. 顶进/顶排大口径工艺口 + 法兰盘 (ACI 253)
    x_suc = x_comp - l_comp * 0.22
    x_dis = x_comp + l_comp * 0.22
    o_nozs = None
    for px, d_n in ((x_suc, D_SUC), (x_dis, D_DIS)):
        fl_t = max(24.0, d_n * 0.10)
        o_n = CYLINDER(s, R=d_n / 2.0, H=H_NOZ - H_CEN, O=0.0).translate((px, 0.0, H_CEN))
        o_fl = CYLINDER(s, R=d_n * 0.68, H=fl_t, O=0.0).translate((px, 0.0, H_NOZ - fl_t))
        o_n.uniteWith(o_fl); o_fl.erase()
        if o_nozs is None:
            o_nozs = o_n
        else:
            o_nozs.uniteWith(o_n); o_n.erase()
    o_nozs.setColor(253)

    s.setPoint((x_suc, 0.0, H_NOZ), (0.0, 0.0, 1.0))
    s.setPoint((x_dis, 0.0, H_NOZ), (0.0, 0.0, 1.0))
    s.setLinearDimension('L_BASE', (-L_BASE / 2.0, 0.0, 0.0), (L_BASE / 2.0, 0.0, 0.0))
    s.setLinearDimension('W_BASE', (0.0, -W_BASE / 2.0, 0.0), (0.0, W_BASE / 2.0, 0.0))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
