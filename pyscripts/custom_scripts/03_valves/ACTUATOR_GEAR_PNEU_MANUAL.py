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

@activate(Group="Valve",
          TooltipShort=u"独立执行机构与操作附件 (齿轮箱/气动/气液/链轮/加长柱)",
          TooltipLong=u"ISO 5211 / GB/T 12222 阀门独立执行机构家族，包含蜗轮/伞齿轮箱、拨叉/齿轮齿条气动执行器、气液联动执行器、链轮操作器及地井加长操作柱",
          LengthUnit="mm",
          Ports="1",
          FirstPortEndtypes="NONE")
@group("MainDimensions", TooltipLong=u"独立执行机构主要几何参数")
@param(D_BASE=LENGTH, TooltipShort=u"安装法兰直径", TooltipLong=u"ISO 5211 底部连接法兰外径 D_BASE (mm)")
@param(H_EXT=LENGTH, TooltipShort=u"底座/操作柱高", TooltipLong=u"安装面至执行机构主体中心高度 H_EXT (mm)", Ask4Dist=True)
@param(L_ACT=LENGTH, TooltipShort=u"执行器总长", TooltipLong=u"气缸或蜗杆轴向总长度 L_ACT (mm)", Ask4Dist=True)
@param(D_CYL=LENGTH, TooltipShort=u"壳体/气缸径", TooltipLong=u"气缸筒或齿轮箱外径 D_CYL (mm)")
@param(D_HW=LENGTH, TooltipShort=u"手轮/链轮直径", TooltipLong=u"手轮或链轮外径（无则取 0）D_HW (mm)")
def ACTUATOR_GEAR_PNEU_MANUAL(
    s,
    D_BASE=175.0,
    H_EXT=180.0,
    L_ACT=480.0,
    D_CYL=160.0,
    D_HW=350.0,
    ID=u"ACTUATOR_GEAR_PNEU_MANUAL",
    **kw
):
    u"""独立执行机构 (底部安装法兰中心在 (0,0,0) 朝 -Z 对接阀门阀杆)。"""
    D_BASE = max(65.0, float(D_BASE))
    H_EXT = max(80.0, float(H_EXT))
    L_ACT = max(140.0, float(L_ACT))
    D_CYL = max(70.0, float(D_CYL))
    D_HW = float(D_HW)

    r_base = D_BASE / 2.0
    r_cyl = D_CYL / 2.0

    # 1. ISO 5211 安装法兰 + 支架立柱
    o_main = CYLINDER(s, R=r_base, H=20.0, O=0.0)
    o_col = CYLINDER(s, R=min(r_base * 0.65, 55.0), H=H_EXT, O=0.0)
    o_main.uniteWith(o_col)
    o_col.erase()

    # 2. 执行器主体（横向气缸/齿轮箱）
    o_box = CYLINDER(s, R=r_cyl, H=L_ACT, O=0.0).rotateY(90.0).translate((-L_ACT / 2.0, 0.0, H_EXT))
    o_main.uniteWith(o_box)
    o_box.erase()

    # 3. 侧向手轮/链轮
    if D_HW > 60.0:
        r_hw = D_HW / 2.0
        y_hw = -(r_cyl + 85.0)
        o_st = CYLINDER(s, R=14.0, H=abs(y_hw), O=0.0).rotateX(90.0).translate((0.0, 0.0, H_EXT))
        o_main.uniteWith(o_st)
        o_st.erase()
        o_rim = TORUS(s, R1=r_hw, R2=max(8.0, r_hw * 0.065)).rotateX(90.0).translate((0.0, y_hw, H_EXT))
        o_main.uniteWith(o_rim)
        o_rim.erase()
        # 水平辐条沿 X 轴 (-r_hw -> +r_hw)
        o_sp_x = CYLINDER(s, R=6.0, H=r_hw * 2.0, O=0.0).rotateY(90.0).translate((-r_hw, y_hw, H_EXT))
        o_main.uniteWith(o_sp_x)
        o_sp_x.erase()
        # 竖直辐条沿 Z 轴 (H_EXT - r_hw -> H_EXT + r_hw)
        o_sp_z = CYLINDER(s, R=6.0, H=r_hw * 2.0, O=0.0).translate((0.0, y_hw, H_EXT - r_hw))
        o_main.uniteWith(o_sp_z)
        o_sp_z.erase()

    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setLinearDimension('H_EXT', (0.0, 0.0, 0.0), (0.0, 0.0, H_EXT))
    s.setLinearDimension('L_ACT', (-L_ACT / 2.0, 0.0, H_EXT), (L_ACT / 2.0, 0.0, H_EXT))
