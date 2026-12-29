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
          TooltipShort=u"夹套法兰 (HG/T 20615)",
          TooltipLong=u"带蒸汽/热媒夹套的管法兰，内管法兰外再加一层同心夹套腔与夹套接管，用于易凝、高粘或需伴热的介质管线",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"夹套法兰主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"内管外径", TooltipLong=u"内管外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"内管法兰外径", TooltipLong=u"内管法兰外径 Df (mm)")
@param(D_JK=LENGTH, TooltipShort=u"夹套外径", TooltipLong=u"夹套法兰/套管外径 Dj (mm)")
@param(C_FL=LENGTH, TooltipShort=u"内法兰厚度", TooltipLong=u"内管法兰厚度 C (mm)", Ask4Dist=True)
@param(C_JK=LENGTH, TooltipShort=u"夹套法兰厚度", TooltipLong=u"夹套层法兰厚度 Cj (mm)")
@param(D_JN=LENGTH, TooltipShort=u"夹套接口径", TooltipLong=u"夹套进出口接管公称通径 DN (mm)")
@param(OF=LENGTH0, TooltipShort=u"内管壁厚", TooltipLong=u"内管壁厚 t (mm)，0 表示实心建模")
def FLANGE_JACKET(
    s,
    D=60.3,
    D_FL=165.0,
    D_JK=219.1,
    C_FL=18.0,
    C_JK=14.0,
    D_JN=25.0,
    OF=-1.0,
    ID=u"FLANGE_JACKET",
    **kw
):
    u"""夹套法兰 (Port 1 在内管密封端 X=C_FL+rf_t [FL]，Port 2 在夹套管端 X=-C_JK*1.6 [BV])。"""
    D = max(15.0, float(D))
    D_FL = max(D + 60.0, float(D_FL))
    D_JK = max(D_FL + 30.0, float(D_JK))
    C_FL = max(10.0, float(C_FL))
    C_JK = max(8.0, float(C_JK))
    D_JN = max(15.0, float(D_JN))

    OF = float(OF)
    if OF <= 0.0:
        r_bore = max(1.0, (D / 2.0) - max(1.5, D * 0.05))
    else:
        r_bore = max(0.5, (D / 2.0) - OF)

    r_fl = D_FL / 2.0
    r_jk = D_JK / 2.0
    r_inner_gap = r_fl + 3.0   # 内法兰与夹套之间的环形腔

    # 1. 内管法兰盘（带内孔）
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=r_bore).rotateY(90.0)

    # 2. 夹套法兰环（大一圈，中间环形腔在内法兰外侧）
    o_jk = CYLINDER(s, R=r_jk, H=C_JK, O=r_inner_gap).rotateY(90.0).translate((-C_JK, 0.0, 0.0))
    o_main.uniteWith(o_jk)
    o_jk.erase()

    # 3. 夹套外筒（连接两片法兰的套管）
    #    内孔压入内法兰外缘，确保与内法兰焊合成一体，不留环形缝隙。
    o_jk_tube = CYLINDER(s, R=r_jk, H=C_JK * 1.6, O=r_fl - 4.0).rotateY(90.0).translate((-C_JK * 1.6, 0.0, 0.0))
    o_main.uniteWith(o_jk_tube)
    o_jk_tube.erase()

    # 4. 内管法兰的突面台
    rf_t = max(2.0, C_FL * 0.12)
    rf_d = min(r_fl * 0.74, r_jk * 0.62)
    if rf_d < r_bore + 3.0:
        rf_d = r_bore + 3.0
    o_rf = CYLINDER(s, R=rf_d, H=rf_t, O=r_bore).rotateY(90.0).translate((C_FL, 0.0, 0.0))
    o_main.uniteWith(o_rf)
    o_rf.erase()

    # 5. 夹套进出口接管（径向）
    r_jn = D_JN / 2.0
    z_jn = r_jk * 0.72
    o_jn = CYLINDER(s, R=r_jn, H=z_jn + 80.0, O=0.0).translate((-C_JK * 0.9, 0.0, z_jn * 0.3))
    o_main.uniteWith(o_jn)
    o_jn.erase()

    x0 = -C_JK * 1.6
    # Port 1 为法兰突面密封端 (FL)，Port 2 为夹套管接管端 (BV)，与 FirstPortEndtypes="FL" 一致
    o_main.setColor(155)
    s.setPoint((C_FL + rf_t, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((x0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('C_FL', (0.0, 0.0, 0.0), (C_FL, 0.0, 0.0))
