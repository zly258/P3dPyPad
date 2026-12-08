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
          TooltipShort=u"旋塞阀 (MSS SP-78)",
          TooltipLong=u"直通式旋塞阀，锥形塞体 90° 旋转启闭，流道短、阻力小、启闭迅速，适用于含颗粒或高粘度介质的快速切断",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"旋塞阀主要几何尺寸参数")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"两端法兰面间结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 Df (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰总厚度含突面 C (mm)")
@param(D_BODY=LENGTH, TooltipShort=u"阀体外径", TooltipLong=u"中部塞体腔外径 Db (mm)")
@param(H_STEM=LENGTH, TooltipShort=u"阀杆高度", TooltipLong=u"阀体顶面至手柄中心高度 (mm)", Ask4Dist=True)
@param(L_HANDLE=LENGTH, TooltipShort=u"手柄长度", TooltipLong=u"手柄全长 (mm)")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"阀体壁厚 t (mm)，0 表示实心建模")

@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=法兰(FL) 1=承插焊(SW) 2=对焊(BW) 3=螺纹(TH)")
@enum(0, u"法兰连接 (FL)")
@enum(1, u"承插焊 (SW)")
@enum(2, u"对焊 (BW)")
@enum(3, u"螺纹连接 (TH)")
def VALVE_PLUG(
    s,
    L_FACE=200.0,
    D_FL=220.0,
    C_FL=24.0,
    D_BODY=160.0,
    H_STEM=180.0,
    L_HANDLE=300.0,
    OF=-1.0,
    END_TYPE=0,
    ID=u"VALVE_PLUG",
    **kw
):
    u"""直通式旋塞阀 (Port 1 在 X=-L/2，Port 2 在 X=+L/2)。"""

    # ---- 连接端型几何参数 (FL/SW/BW/TH) ----
    END_TYPE = int(END_TYPE)
    if END_TYPE < 0 or END_TYPE > 3:
        END_TYPE = 0
    # 端部外径系数：法兰 1.0(用 D_FL)，承插焊 1.28，对焊 1.06，螺纹 1.35
    _END_DIA = (1.0, 1.28, 1.06, 1.35)
    _END_LEN = (1.0, 1.0, 1.0, 1.0)

    L_FACE = max(80.0, float(L_FACE))
    D_FL = max(80.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    if C_FL * 2.0 > L_FACE * 0.7:
        C_FL = L_FACE * 0.35
    D_BODY = max(D_FL * 0.55, float(D_BODY))
    H_STEM = max(60.0, float(H_STEM))
    L_HANDLE = max(120.0, float(L_HANDLE))

    OF = float(OF)
    r_bore = (D_BODY / 2.0) * 0.42
    if OF > 0.0:
        r_bore = max(4.0, (D_BODY / 2.0) - OF)

    half_l = L_FACE / 2.0
    r_fl = D_FL / 2.0
    rf_t = max(3.0, C_FL * 0.12)
    fl_t = max(8.0, C_FL - rf_t)

    # 1. 阀体筒段（沿 X）
    l_body = max(10.0, L_FACE - 2.0 * C_FL + 8.0)
    o_main = CYLINDER(s, R=D_BODY / 2.0, H=l_body, O=0.0).rotateY(90.0).translate((-l_body / 2.0, 0.0, 0.0))

    # 2. 两端突面法兰（法兰盘 + 突面台阶）
    for sx in (-1.0, 1.0):
        if sx < 0:
            x_base = -half_l + rf_t
        else:
            x_base = half_l - C_FL
        o_f = CYLINDER(s, R=r_fl, H=fl_t, O=0.0).rotateY(90.0).translate((x_base, 0.0, 0.0))
        o_main.uniteWith(o_f)
        o_f.erase()
        if sx < 0:
            o_rf = CYLINDER(s, R=r_fl * 0.74, H=rf_t, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
        else:
            o_rf = CYLINDER(s, R=r_fl * 0.74, H=rf_t, O=0.0).rotateY(90.0).translate((half_l - rf_t, 0.0, 0.0))
        o_main.uniteWith(o_rf)
        o_rf.erase()

    # 3. 锥形塞体腔（中部鼓出，切向可见的锥体外壳）
    cone_h = D_BODY * 0.9
    o_cone = CONE(s, R1=D_BODY * 0.54, R2=D_BODY * 0.40, H=cone_h, E=0.0).translate(
        (0.0, 0.0, -cone_h / 2.0))
    o_main.uniteWith(o_cone)
    o_cone.erase()

    # 4. 阀盖法兰（中部顶部）
    o_bfl = CYLINDER(s, R=D_BODY * 0.42, H=22.0, O=0.0).translate((0.0, 0.0, D_BODY * 0.46))
    o_main.uniteWith(o_bfl)
    o_bfl.erase()

    # 5. 阀杆
    z_stem = D_BODY * 0.46 + 22.0
    o_stem = CYLINDER(s, R=max(10.0, D_BODY * 0.08), H=H_STEM - (z_stem - D_BODY * 0.46), O=0.0).translate((0.0, 0.0, z_stem))
    o_main.uniteWith(o_stem)
    o_stem.erase()

    # 6. 扁长手柄（横向，指示塞体流道方向）
    z_handle = D_BODY * 0.46 + H_STEM
    o_hd = CORNERBOX(s, L=L_HANDLE, W=max(30.0, D_BODY * 0.2), H=max(14.0, D_BODY * 0.09)).translate(
        (-L_HANDLE / 2.0, -max(30.0, D_BODY * 0.2) / 2.0, z_handle - 4.0))
    o_main.uniteWith(o_hd)
    o_hd.erase()

    # 7. 贯通流道（沿 X）
    if OF < 0.0 or r_bore > 0.0:
        o_cut = CYLINDER(s, R=r_bore, H=L_FACE + 6.0, O=0.0).rotateY(90.0).translate((-half_l - 3.0, 0.0, 0.0))
        o_main.subtractFrom(o_cut)
        o_cut.erase()

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
