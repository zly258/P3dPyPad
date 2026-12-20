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

@activate(Group="Reducer",
          TooltipShort=u"夹套异径管与夹套跨接管 (SH/T 3040)",
          TooltipLong=u"SH/T 3040《管道伴管和夹套管设计规范》夹套同心异径大小头及夹套伴热跨接管，含内外双层锥段、伸出内管与伴热接口",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"夹套异径管主要几何参数")
@param(D1_IN=LENGTH, TooltipShort=u"大端内管外径", TooltipLong=u"大端内芯管道外径 D1_IN (mm)")
@param(D2_IN=LENGTH, TooltipShort=u"小端内管外径", TooltipLong=u"小端内芯管道外径 D2_IN (mm)")
@param(D1_JKT=LENGTH, TooltipShort=u"大端夹套外径", TooltipLong=u"大端外层夹套外径 D1_JKT (mm)")
@param(D2_JKT=LENGTH, TooltipShort=u"小端夹套外径", TooltipLong=u"小端外层夹套外径 D2_JKT (mm)")
@param(L_TOT=LENGTH, TooltipShort=u"总长度", TooltipLong=u"大端端面至小端端面总长度 L_TOT (mm)", Ask4Dist=True)
def FITTING_JACKET_REDUCER_JUMP(
    s,
    D1_IN=114.3,
    D2_IN=88.9,
    D1_JKT=168.3,
    D2_JKT=141.3,
    L_TOT=280.0,
    ID=u"FITTING_JACKET_REDUCER_JUMP",
    **kw
):
    u"""夹套异径管/跨接管 (沿 +X 轴 [0, L_TOT])。"""
    D1_IN = max(25.0, float(D1_IN))
    D2_IN = max(20.0, min(D1_IN - 2.0, float(D2_IN)))
    D1_JKT = max(D1_IN + 24.0, float(D1_JKT))
    D2_JKT = max(D2_IN + 24.0, min(D1_JKT, float(D2_JKT)))
    L_TOT = max(140.0, float(L_TOT))

    l_ext = 60.0
    l_jkt = L_TOT - 2.0 * l_ext

    # 1. 内芯管 + 锥段
    o_main = CYLINDER(s, R=D1_IN / 2.0, H=l_ext + 4.0, O=0.0).rotateY(90.0)
    o_c_in = CONE(s, R1=D1_IN / 2.0, R2=D2_IN / 2.0, H=l_jkt + 4.0, E=0.0).rotateY(90.0).translate((l_ext - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_c_in)
    o_c_in.erase()
    # 小端管段必须正好收在 x = L_TOT，否则实体比端口长 2 mm，接管时会出现 2 mm 过盈
    o_s2 = CYLINDER(s, R=D2_IN / 2.0, H=l_ext + 2.0, O=0.0).rotateY(90.0).translate((L_TOT - l_ext - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_s2)
    o_s2.erase()

    # 2. 外层夹套包络 + 跨接伴热接口
    o_jkt = CONE(s, R1=D1_JKT / 2.0, R2=D2_JKT / 2.0, H=l_jkt, E=0.0).rotateY(90.0).translate((l_ext, 0.0, 0.0))
    o_main.uniteWith(o_jkt)
    o_jkt.erase()

    o_jport = CYLINDER(s, R=14.0, H=40.0, O=0.0).translate((L_TOT * 0.5, 0.0, D1_JKT / 2.0 - 15.0))
    o_main.uniteWith(o_jport)
    o_jport.erase()

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L_TOT, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_TOT', (0.0, 0.0, 0.0), (L_TOT, 0.0, 0.0))
