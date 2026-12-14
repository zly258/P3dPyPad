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
          TooltipShort=u"卫生级零死角T型隔膜阀与防混阀 (ASME BPE / ISO 2037)",
          TooltipLong=u"ASME BPE / ISO 2037 制药与食品卫生级零死角 T 型隔膜阀及双座防混阀(Mixproof)，含 Tri-Clamp 快装端、洁净阀体与气动执行头",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="TC")
@group("MainDimensions", TooltipLong=u"卫生级隔膜阀/防混阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"管外径", TooltipLong=u"卫生级管道外径 D (mm)")
@param(D_TC=LENGTH, TooltipShort=u"卡盘外径", TooltipLong=u"Tri-Clamp 卡盘外径 D_TC (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"端面至端面结构长度 L_FACE (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"执行器总高", TooltipLong=u"流道中心至气动头顶端总高 H_TOT (mm)", Ask4Dist=True)
def VALVE_SANITARY_DIAPHRAGM_MIX(
    s,
    D=50.8,
    D_TC=64.0,
    L_FACE=158.0,
    H_TOT=245.0,
    ID=u"VALVE_SANITARY_DIAPHRAGM_MIX",
    **kw
):
    u"""卫生级零死角隔膜阀/防混阀 (Port 1 在 X=-L_FACE/2 朝 -X, Port 2 在 X=+L_FACE/2 朝 +X)。"""
    D = max(12.7, float(D))
    D_TC = max(D + 8.0, float(D_TC))
    L_FACE = max(70.0, float(L_FACE))
    H_TOT = max(120.0, float(H_TOT))

    half_l = L_FACE / 2.0
    r_p = D / 2.0
    r_tc = D_TC / 2.0

    o_main = CYLINDER(s, R=r_p, H=L_FACE, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    for dx in (-half_l, half_l - 6.0):
        o_tc = CYLINDER(s, R=r_tc, H=6.0, O=0.0).rotateY(90.0).translate((dx, 0.0, 0.0))
        o_main.uniteWith(o_tc)
        o_tc.erase()

    # 洁净拱形阀腔 + 不锈钢气动执行头
    r_act = max(48.0, D * 1.15)
    o_bon = CYLINDER(s, R=r_act * 0.85, H=45.0, O=0.0)
    o_main.uniteWith(o_bon)
    o_bon.erase()
    o_act = CYLINDER(s, R=r_act, H=H_TOT - 35.0, O=0.0).translate((0.0, 0.0, 35.0))
    o_main.uniteWith(o_act)
    o_act.erase()

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
