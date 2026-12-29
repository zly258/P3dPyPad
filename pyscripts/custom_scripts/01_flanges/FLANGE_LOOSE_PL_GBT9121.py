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

@activate(Group="Flange",
          TooltipShort=u"平焊环板式松套法兰 (GB/T 9121)",
          TooltipLong=u"GB/T 9121-2010 平焊环板式松套钢制管法兰，法兰环可自由旋转便于对孔，常与翻边短节或平焊环配套用于腐蚀介质管道",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"平焊环板式松套法兰主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"管子外径", TooltipLong=u"所连接管道外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"松套法兰环外径 Df (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"法兰环厚度 C (mm)", Ask4Dist=True)
@param(D_RING=LENGTH, TooltipShort=u"焊环外径", TooltipLong=u"定位焊环外径 Dr (mm)，略小于法兰环内孔以防脱出")
@param(T_RING=LENGTH, TooltipShort=u"焊环厚度", TooltipLong=u"定位焊环焊接厚度 Tr (mm)")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管壁厚 t (mm)，0 表示实心建模")
def FLANGE_LOOSE_PL_GBT9121(
    s,
    D=60.3,
    D_FL=165.0,
    C_FL=18.0,
    D_RING=90.0,
    T_RING=8.0,
    OF=-1.0,
    ID=u"FLANGE_LOOSE_PL_GBT9121",
    **kw
):
    u"""GB/T 9121 平焊环板式松套法兰 (Port 1 在突面密封端 X=C_FL+rf_t [FL]，Port 2 在定位环接管端 X=-T_RING [SO])。"""
    D = max(10.0, float(D))
    D_FL = max(D + 60.0, float(D_FL))
    C_FL = max(8.0, float(C_FL))
    D_RING = max(D + 12.0, float(D_RING))
    if D_RING > D_FL - 20.0:
        D_RING = D_FL - 20.0
    T_RING = max(4.0, float(T_RING))

    OF = float(OF)
    if OF < 0.0:
        r_bore = max(1.0, (D / 2.0) - max(1.5, D * 0.05))
    else:
        r_bore = max(0.5, (D / 2.0) - OF)

    r_fl = D_FL / 2.0
    r_ring = D_RING / 2.0
    # 法兰环内孔必须**压入**定位环外径，二者相交才会焊合成一个实体；
    # 真实松套连接中法兰环可转动，但建模上要让内孔切过定位环以形成连通体。
    r_loose = max(r_ring - 6.0, 6.0)

    # 1. 松套法兰环（不带颈，内孔大于管子）
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=r_loose).rotateY(90.0)

    # 2. 突面台（密封面在外侧）
    rf_t = max(2.0, C_FL * 0.12)
    rf_d = min(r_fl * 0.74, r_ring * 1.0)
    if rf_d < r_loose + 2.0:
        rf_d = r_loose + 2.0
    o_rf = CYLINDER(s, R=rf_d, H=rf_t, O=r_loose).rotateY(90.0).translate((C_FL, 0.0, 0.0))
    o_main.uniteWith(o_rf)
    o_rf.erase()

    # 3. 平焊定位环（焊在管端，防止法兰脱出）
    o_ring = CYLINDER(s, R=r_ring, H=T_RING, O=r_bore).rotateY(90.0).translate((-T_RING, 0.0, 0.0))
    o_main.uniteWith(o_ring)
    o_ring.erase()

    t_total = C_FL + T_RING
    # Port 1 为法兰突面密封端 (FL)，Port 2 为平焊定位环接管端 (SO)，与 FirstPortEndtypes="FL" 一致
    o_main.setColor(155)
    s.setPoint((C_FL + rf_t, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((-T_RING, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('C_FL', (0.0, 0.0, 0.0), (C_FL, 0.0, 0.0))
