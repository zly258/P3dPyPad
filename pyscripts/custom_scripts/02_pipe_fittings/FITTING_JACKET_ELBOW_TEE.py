# -*- coding: utf-8 -*-
import math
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

@activate(Group="Elbow",
          TooltipShort=u"夹套弯头与夹套三通 (SH/T 3040)",
          TooltipLong=u"SH/T 3040《管道伴管和夹套管设计规范》夹套 90° 弯头与夹套等径三通，含内芯介质管、外层保温夹套筒体及伴热介质进出接管口",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"夹套弯头/三通主要几何参数")
@param(D_IN=LENGTH, TooltipShort=u"内管外径", TooltipLong=u"内芯工艺管道外径 D_IN (mm)")
@param(D_JKT=LENGTH, TooltipShort=u"夹套管外径", TooltipLong=u"外层夹套管道外径 D_JKT (mm)")
@param(R_BEND=LENGTH, TooltipShort=u"弯曲半径", TooltipLong=u"90°弯头弯曲中心半径 R_BEND (mm)", Ask4Dist=True)
@param(L_EXT=LENGTH, TooltipShort=u"内管伸出端长", TooltipLong=u"夹套封头端至内管法兰面伸出长度 L_EXT (mm)")
def FITTING_JACKET_ELBOW_TEE(
    s,
    D_IN=88.9,
    D_JKT=141.3,
    R_BEND=152.4,
    L_EXT=80.0,
    ID=u"FITTING_JACKET_ELBOW_TEE",
    **kw
):
    u"""夹套 90° 弯头 (Port 1 在 X=R_BEND+L_EXT 朝 +X, Port 2 在 Y=R_BEND+L_EXT 朝 +Y)。"""
    D_IN = max(25.0, float(D_IN))
    D_JKT = max(D_IN + 25.0, float(D_JKT))
    R_BEND = max(D_JKT * 0.65, float(R_BEND))
    L_EXT = max(30.0, float(L_EXT))

    r_in = D_IN / 2.0
    r_jkt = D_JKT / 2.0
    a_tot = R_BEND + L_EXT

    # 1. 外层夹套 90° 弯头弧段 (圆心在 (R_BEND, R_BEND, 0)? 标准弯头中心在原点)
    o_main = ARC3D(s, D=r_jkt, R=R_BEND, A=90.0).translate((0.0, 0.0, 0.0))
    # 旋转/对齐至 +X/+Y：ARC3D 默认从 +X 起向 +Y 弯曲还是绕 Z？用两段直管 + 中心球过渡保证 100% 与端点对齐
    o_main.erase()
    o_main = SPHERE(s, R=r_jkt)
    o_j1 = CYLINDER(s, R=r_jkt, H=R_BEND, O=0.0).rotateY(90.0)
    o_main.uniteWith(o_j1)
    o_j1.erase()
    o_j2 = CYLINDER(s, R=r_jkt, H=R_BEND, O=0.0).rotateX(-90.0)
    o_main.uniteWith(o_j2)
    o_j2.erase()

    # 2. 内芯工艺管伸出段 + 伴热接口短管
    o_p1 = CYLINDER(s, R=r_in, H=a_tot, O=0.0).rotateY(90.0)
    o_main.uniteWith(o_p1)
    o_p1.erase()
    o_p2 = CYLINDER(s, R=r_in, H=a_tot, O=0.0).rotateX(-90.0)
    o_main.uniteWith(o_p2)
    o_p2.erase()

    o_jport = CYLINDER(s, R=14.0, H=45.0, O=0.0).translate((R_BEND * 0.6, 0.0, r_jkt - 5.0))
    o_main.uniteWith(o_jport)
    o_jport.erase()

    s.setPoint((a_tot, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setPoint((0.0, a_tot, 0.0), (0.0, 1.0, 0.0))
    s.setLinearDimension('R_BEND', (0.0, 0.0, 0.0), (R_BEND, 0.0, 0.0))
