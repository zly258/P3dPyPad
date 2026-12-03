# -*- coding: utf-8 -*-
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
from aqa.math import *
from varmain.weldentsub.cpmwsub import CPMW as _CPMW


@activate(Group="ReinforcementRing", TooltipShort=u"内置焊缝环（CPMW）", TooltipLong=u"内置焊缝环（AutoCAD Plant 3D 系统内置脚本 CPMW）", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(D=LENGTH, TooltipShort="D")
@param(L=LENGTH, TooltipShort="L")
@param(ID=STRING, TooltipShort="组件标识")
def CPMW(s, D=114.3, L=2.0, ID='CPMW', **kw):
    return _CPMW(s, D=D, L=L, ID=ID, **kw)
