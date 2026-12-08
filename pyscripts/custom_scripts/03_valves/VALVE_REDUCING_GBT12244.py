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
          TooltipShort=u"先导式减压阀 (GB/T 12244)",
          TooltipLong=u"GB/T 12244-2025 先导活塞式减压阀，含主阀体、先导阀、膜片室与顶部调节螺杆，用于蒸汽/气体的高压降减稳压",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"先导式减压阀主要几何尺寸参数")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"两端法兰面间结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 Df (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰总厚度含突面 C (mm)")
@param(D_BODY=LENGTH, TooltipShort=u"阀体直径", TooltipLong=u"中部阀体外径 Db (mm)")
@param(H_DOME=LENGTH, TooltipShort=u"膜片室高度", TooltipLong=u"阀体顶面至膜片室顶盖高度 (mm)", Ask4Dist=True)
@param(D_DOME=LENGTH, TooltipShort=u"膜片室直径", TooltipLong=u"顶部膜片室外径 (mm)")
@param(H_ADJ=LENGTH, TooltipShort=u"调节螺杆高", TooltipLong=u"膜片室顶面至调节螺杆顶端高度 (mm)")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"阀体壁厚 t (mm)，0 表示实心建模")

@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=法兰(FL) 1=承插焊(SW) 2=对焊(BW) 3=螺纹(TH)")
@enum(0, u"法兰连接 (FL)")
@enum(1, u"承插焊 (SW)")
@enum(2, u"对焊 (BW)")
@enum(3, u"螺纹连接 (TH)")
def VALVE_REDUCING_GBT12244(
    s,
    L_FACE=330.0,
    D_FL=220.0,
    C_FL=24.0,
    D_BODY=160.0,
    H_DOME=220.0,
    D_DOME=260.0,
    H_ADJ=120.0,
    OF=-1.0,
    END_TYPE=0,
    ID=u"VALVE_REDUCING_GBT12244",
    **kw
):
    u"""先导式减压阀 (Port 1 进口在 X=-L/2，Port 2 出口在 X=+L/2)。"""

    # ---- 连接端型几何参数 (FL/SW/BW/TH) ----
    END_TYPE = int(END_TYPE)
    if END_TYPE < 0 or END_TYPE > 3:
        END_TYPE = 0
    # 端部外径系数：法兰 1.0(用 D_FL)，承插焊 1.28，对焊 1.06，螺纹 1.35
    _END_DIA = (1.0, 1.28, 1.06, 1.35)
    _END_LEN = (1.0, 1.0, 1.0, 1.0)

    L_FACE = max(100.0, float(L_FACE))
    D_FL = max(80.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    if C_FL * 2.0 > L_FACE * 0.7:
        C_FL = L_FACE * 0.35
    D_BODY = max(D_FL * 0.55, float(D_BODY))
    H_DOME = max(80.0, float(H_DOME))
    D_DOME = max(D_BODY * 1.2, float(D_DOME))
    H_ADJ = max(40.0, float(H_ADJ))

    OF = float(OF)
    r_bore = (D_BODY / 2.0) * 0.42
    if OF > 0.0:
        r_bore = max(4.0, (D_BODY / 2.0) - OF)

    half_l = L_FACE / 2.0
    r_fl = D_FL / 2.0
    r_body = D_BODY / 2.0

    # 1. 阀体筒段（沿 X），长度覆盖两端法兰之间的范围
    l_body = max(20.0, L_FACE - 2.0 * C_FL + 8.0)
    o_main = CYLINDER(s, R=r_body, H=l_body, O=0.0).rotateY(90.0).translate((-l_body / 2.0, 0.0, 0.0))

    # 2. 两端法兰：法兰盘贴紧端面，保证外侧面正好落在 ±L/2
    for sx in (-1.0, 1.0):
        if sx < 0:
            x_base = -half_l
        else:
            x_base = half_l - C_FL
        o_f = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((x_base, 0.0, 0.0))
        o_main.uniteWith(o_f)
        o_f.erase()

    # 3. 中部阀盖凸台（主阀芯腔）
    o_mid = CYLINDER(s, R=r_body * 1.15, H=r_body * 1.6, O=0.0).translate((0.0, 0.0, r_body * 0.55))
    o_main.uniteWith(o_mid)
    o_mid.erase()

    # 4. 膜片室（顶部大直径圆盘，减压阀典型特征）
    r_dome = D_DOME / 2.0
    z_dome = r_body * 0.55 + r_body * 1.6
    o_dome = CYLINDER(s, R=r_dome, H=H_DOME, O=0.0).translate((0.0, 0.0, z_dome - H_DOME * 0.55))
    o_main.uniteWith(o_dome)
    o_dome.erase()

    # 膜片室上下盖板边缘凸环
    o_rim1 = CYLINDER(s, R=r_dome + 14.0, H=16.0, O=0.0).translate((0.0, 0.0, z_dome - H_DOME * 0.55))
    o_main.uniteWith(o_rim1)
    o_rim1.erase()
    o_rim2 = CYLINDER(s, R=r_dome + 14.0, H=16.0, O=0.0).translate((0.0, 0.0, z_dome + H_DOME * 0.45 - 16.0))
    o_main.uniteWith(o_rim2)
    o_rim2.erase()

    # 5. 调节螺杆与调节螺母
    z_top = z_dome + H_DOME * 0.45
    o_adj = CYLINDER(s, R=max(12.0, r_dome * 0.09), H=H_ADJ, O=0.0).translate((0.0, 0.0, z_top))
    o_main.uniteWith(o_adj)
    o_adj.erase()
    o_nut = CYLINDER(s, R=max(24.0, r_dome * 0.17), H=26.0, O=0.0).translate((0.0, 0.0, z_top + H_ADJ * 0.62))
    o_main.uniteWith(o_nut)
    o_nut.erase()

    # 6. 先导阀（侧挂小阀体）
    r_pilot = max(28.0, r_dome * 0.22)
    o_pilot = CYLINDER(s, R=r_pilot, H=r_dome * 0.9, O=0.0).translate((r_body + r_pilot * 0.6, 0.0, z_dome))
    o_main.uniteWith(o_pilot)
    o_pilot.erase()
    o_pipe = CYLINDER(s, R=r_pilot * 0.28, H=r_dome * 1.0, O=0.0).rotateY(90.0).translate((r_body * 0.4, 0.0, z_dome))
    o_main.uniteWith(o_pipe)
    o_pipe.erase()

    # 7. 贯通流道
    o_cut = CYLINDER(s, R=r_bore, H=L_FACE + 6.0, O=0.0).rotateY(90.0).translate((-half_l - 3.0, 0.0, 0.0))
    o_main.subtractFrom(o_cut)
    o_cut.erase()

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
