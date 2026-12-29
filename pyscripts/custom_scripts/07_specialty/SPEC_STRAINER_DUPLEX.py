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
          TooltipShort=u"双联切换过滤器 (Duplex Strainer)",
          TooltipLong=u"石油化工与公用工程不停机切换双联篮式过滤器，含双并联滤筒、顶部快开盲盖、上下三通切换阀及切换手柄",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"双联切换过滤器主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"进出口法兰端面距 L_FACE (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(D_BASKET=LENGTH, TooltipShort=u"单筒外径", TooltipLong=u"单个过滤筒体外径 D_BASKET (mm)")
@param(W_SPAN=LENGTH, TooltipShort=u"双筒中心距", TooltipLong=u"左右两个滤筒中心距 W_SPAN (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"过滤器总高", TooltipLong=u"滤筒底面至顶部盲盖手柄总高 H_TOT (mm)", Ask4Dist=True)
def SPEC_STRAINER_DUPLEX(
    s,
    D=114.3,
    L_FACE=460.0,
    D_FL=230.0,
    C_FL=24.0,
    D_BASKET=219.1,
    W_SPAN=340.0,
    H_TOT=680.0,
    ID=u"SPEC_STRAINER_DUPLEX",
    **kw
):
    u"""双联切换过滤器 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(32.0, float(D))
    L_FACE = max(220.0, float(L_FACE))
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    D_BASKET = max(D + 40.0, float(D_BASKET))
    W_SPAN = max(D_BASKET + 50.0, float(W_SPAN))
    H_TOT = max(360.0, float(H_TOT))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_bsk = D_BASKET / 2.0
    half_w = W_SPAN / 2.0
    z_bot = -H_TOT * 0.55
    z_top = H_TOT * 0.45

    # 1. 左右端法兰 + 进出口中心主通道
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()
    o_pipe = CYLINDER(s, R=r_p * 1.15, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 2. 横向三通分流主管 + 切换阀箱 + 手柄
    o_hdr = CYLINDER(s, R=r_p * 1.15, H=W_SPAN, O=0.0).rotateX(-90.0).translate((0.0, -half_w, 0.0))
    o_main.uniteWith(o_hdr)
    o_hdr.erase()
    o_sw = CYLINDER(s, R=r_p * 1.35, H=D * 1.6, O=0.0).translate((0.0, 0.0, -D * 0.7))
    o_main.uniteWith(o_sw)
    o_sw.erase()
    o_hdl = CORNERBOX(s, L=D * 1.6, W=24.0, H=20.0).translate((-D * 0.8, -12.0, D * 0.9))
    o_main.uniteWith(o_hdl)
    o_hdl.erase()

    # 3. 左右双并联滤筒 + 顶部快开盲盖
    for sy in (-1.0, 1.0):
        py = sy * half_w
        o_bsk = CYLINDER(s, R=r_bsk, H=z_top - z_bot - 30.0, O=0.0).translate((0.0, py, z_bot))
        o_main.uniteWith(o_bsk)
        o_bsk.erase()
        o_cap = CYLINDER(s, R=r_bsk * 1.14, H=36.0, O=0.0).translate((0.0, py, z_top - 36.0))
        o_main.uniteWith(o_cap)
        o_cap.erase()

    o_main.setColor(155)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('W_SPAN', (0.0, -half_w, 0.0), (0.0, half_w, 0.0))
    s.setLinearDimension('H_TOT', (0.0, half_w, z_bot), (0.0, half_w, z_top))
