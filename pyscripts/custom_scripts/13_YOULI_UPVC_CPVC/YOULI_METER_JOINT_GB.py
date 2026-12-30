# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
import math
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *


@activate(Group="Coupling", TooltipShort=u"上海佑利仪表接头", TooltipLong=u"上海佑利CPVC/UPVC仪表接头(Meter joint, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="PL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"公称外径dn", TooltipLong=u"插口端公称外径dn(mm)")
@param(BORE=LENGTH, TooltipShort=u"通孔直径phi", TooltipLong=u"贯穿小孔直径phi(mm)")
@param(D_THD=LENGTH, TooltipShort=u"内螺纹径d", TooltipLong=u"右端内螺纹公称外径d(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"仪表接头总长度L(mm)")
@param(L_THD=LENGTH, TooltipShort=u"螺纹深l", TooltipLong=u"右端内螺纹深度l(mm)")
def YOULI_METER_JOINT_GB(s, DN_OD=20.0, BORE=6.0, D_THD=14.0, L=16.0, L_THD=13.0, **kw):
    DN_OD = max(float(DN_OD), 10.0)
    L = max(float(L), 8.0)
    L_THD = min(max(float(L_THD), 3.0), L - 1.5)
    r_out = DN_OD / 2.0
    r_thd = min(max(float(D_THD) / 2.0, 2.0), r_out - 1.2)
    r_bore = min(max(float(BORE) / 2.0, 1.0), r_thd - 0.5)

    # 主体圆柱（左端 0 为插口端 PL，右端 L 为内螺纹端 THD）
    ch_l = min(1.0, L * 0.08)
    o0 = CONE(s, R1=r_out - 0.6, R2=r_out, H=ch_l + 0.2, E=0.0).rotateY(90.0)
    body = CYLINDER(s, R=r_out, H=L - ch_l, O=0.0).rotateY(90.0).translate((ch_l, 0.0, 0.0))
    o0.uniteWith(body)
    body.erase()

    # 内孔刀具：贯穿小通孔 + 右端内螺纹孔
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    it = CYLINDER(s, R=r_thd, H=L_THD + 0.6, O=0.0).rotateY(90.0).translate((L - L_THD, 0.0, 0.0))
    ib.uniteWith(it)
    it.erase()

    o0.subtractFrom(ib)
    ib.erase()

    # 全部布尔完成后统一上色
    o0.setColor(8)

    # 端口：S1 为左端插口 PL，S2 为右端内螺纹 THD
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
