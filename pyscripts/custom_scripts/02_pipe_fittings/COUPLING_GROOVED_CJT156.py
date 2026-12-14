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

@activate(Group="Coupling",
          TooltipShort=u"沟槽式刚性/挠性卡箍与机械三通 (CJ/T 156)",
          TooltipLong=u"CJ/T 156 / GB 5135.11 / AWWA C606 消防与循环水沟槽式管道卡箍接头，含双半片螺栓卡箍环、紧固耳座及密封垫包络",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="GRV")
@group("MainDimensions", TooltipLong=u"沟槽式卡箍接头主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接沟槽管公称外径 D (mm)")
@param(D_CLAMP=LENGTH, TooltipShort=u"卡箍外径", TooltipLong=u"卡箍外壳包络外径 D_CLAMP (mm)")
@param(W_CLAMP=LENGTH, TooltipShort=u"卡箍宽度", TooltipLong=u"卡箍轴向宽度 W_CLAMP (mm)", Ask4Dist=True)
@param(W_EAR=LENGTH, TooltipShort=u"螺栓耳座跨宽", TooltipLong=u"卡箍上下紧固螺栓耳座总跨距 W_EAR (mm)")
def COUPLING_GROOVED_CJT156(
    s,
    D=114.3,
    D_CLAMP=148.0,
    W_CLAMP=52.0,
    W_EAR=205.0,
    ID=u"COUPLING_GROOVED_CJT156",
    **kw
):
    u"""沟槽式卡箍接头 (中心在原点, Port 1 在 X=-W_CLAMP/2 朝 -X, Port 2 在 X=+W_CLAMP/2 朝 +X)。"""
    D = max(25.0, float(D))
    D_CLAMP = max(D + 18.0, float(D_CLAMP))
    W_CLAMP = max(28.0, float(W_CLAMP))
    W_EAR = max(D_CLAMP + 20.0, float(W_EAR))

    half_w = W_CLAMP / 2.0
    r_in = D / 2.0
    r_cl = D_CLAMP / 2.0

    o_main = CYLINDER(s, R=r_cl, H=W_CLAMP, O=r_in * 0.94).rotateY(90.0).translate((-half_w, 0.0, 0.0))
    # 上下紧固螺栓耳座与螺栓杆
    o_ear = CORNERBOX(s, L=W_CLAMP * 0.72, W=W_EAR, H=34.0).translate((-W_CLAMP * 0.36, -W_EAR / 2.0, -17.0))
    o_main.uniteWith(o_ear)
    o_ear.erase()

    o_bore = CYLINDER(s, R=r_in, H=W_CLAMP + 4.0, O=0.0).rotateY(90.0).translate((-half_w - 2.0, 0.0, 0.0))
    o_main.subtractFrom(o_bore)
    o_bore.erase()

    s.setPoint((-half_w, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_w, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('W_CLAMP', (-half_w, 0.0, 0.0), (half_w, 0.0, 0.0))
