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
          TooltipShort=u"容器耳式/支承式标准支座 (NB/T 47065.2~3)",
          TooltipLong=u"NB/T 47065.2~3 压力容器标准耳式支座(A/B型)与支承式支座，含设备筒体弧形垫板、双立筋板与带锚栓孔水平底板",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"耳式/支承式支座主要几何参数")
@param(L_OUT=LENGTH, TooltipShort=u"底板悬伸长", TooltipLong=u"安装背板至底板外端总长度 L_OUT (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底板宽度", TooltipLong=u"水平支承底板宽度 W_BASE (mm)", Ask4Dist=True)
@param(H_LUG=LENGTH, TooltipShort=u"筋板高度", TooltipLong=u"底板底面至筋板顶端总高 H_LUG (mm)", Ask4Dist=True)
@param(T_BASE=LENGTH, TooltipShort=u"底板厚度", TooltipLong=u"水平底板厚度 T_BASE (mm)")
@param(T_PAD=LENGTH, TooltipShort=u"垫板厚度", TooltipLong=u"设备壁焊缝垫板厚度 T_PAD (mm)")
def EQ_SUPPORT_LUG_BRACKET(
    s,
    L_OUT=220.0,
    W_BASE=200.0,
    H_LUG=300.0,
    T_BASE=22.0,
    T_PAD=12.0,
    ID=u"EQ_SUPPORT_LUG_BRACKET",
    **kw
):
    u"""容器耳式/支承式支座 (背板贴合面在 X=0, 底板底面在 Z=0, 向 +X 悬伸)。"""
    L_OUT = max(100.0, float(L_OUT))
    W_BASE = max(100.0, float(W_BASE))
    H_LUG = max(120.0, float(H_LUG))
    T_BASE = max(10.0, float(T_BASE))
    T_PAD = max(6.0, float(T_PAD))

    t_web = max(10.0, T_BASE * 0.72)
    h_pad = H_LUG + 40.0

    # 1. 靠设备壁焊缝垫板
    o_main = CORNERBOX(s, L=T_PAD, W=W_BASE + 40.0, H=h_pad).translate((0.0, -(W_BASE + 40.0) / 2.0, -20.0))

    # 2. 水平底板
    o_base = CORNERBOX(s, L=L_OUT - T_PAD + 4.0, W=W_BASE, H=T_BASE).translate((T_PAD - 4.0, -W_BASE / 2.0, 0.0))
    o_main.uniteWith(o_base)
    o_base.erase()

    # 3. 两侧垂直筋板
    y_web = W_BASE * 0.34
    for sy in (-1.0, 1.0):
        o_web = CORNERBOX(s, L=L_OUT - T_PAD - 8.0, W=t_web, H=H_LUG - T_BASE + 4.0).translate((T_PAD - 2.0, sy * y_web - t_web / 2.0, T_BASE - 2.0))
        o_main.uniteWith(o_web)
        o_web.erase()

    o_main.setColor(252)
    s.setPoint((0.0, 0.0, H_LUG * 0.5), (-1.0, 0.0, 0.0))
    s.setLinearDimension('L_OUT', (0.0, 0.0, 0.0), (L_OUT, 0.0, 0.0))
    s.setLinearDimension('W_BASE', (L_OUT * 0.5, -W_BASE / 2.0, 0.0), (L_OUT * 0.5, W_BASE / 2.0, 0.0))
    s.setLinearDimension('H_LUG', (0.0, 0.0, 0.0), (0.0, 0.0, H_LUG))
