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

@activate(Group="Elbow",
          TooltipShort=u"衬氟/衬胶防腐 90°法兰弯头",
          TooltipLong=u"HG/T 2437-2006 钢衬氟(PTFE) 90度法兰弯头（表4 结构参数 A/f/最小壁厚 + PN16 防干涉法兰，含双端法兰、加厚衬里法兰翻边与贯通防腐内流道）",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"衬氟/衬胶90度法兰弯头主要几何参数")
@param(D=LENGTH, TooltipShort=u"钢管外径", TooltipLong=u"基体弯管公称外径 D (mm)")
@param(R_BEND=LENGTH, TooltipShort=u"中心至端面 A", TooltipLong=u"弯头中心至法兰密封面距离 A，按 HG/T 2437-2006 表4 (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"配套法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"配套法兰盘厚度 C_FL (mm)")
@param(D_RF=LENGTH, TooltipShort=u"翻边外径", TooltipLong=u"衬里法兰翻边密封面外径 D_RF (mm)")
@param(T_LIN=LENGTH, TooltipShort=u"衬里厚度", TooltipLong=u"PTFE/橡胶防腐内衬壁厚 T_LIN (mm)")
@param(WT=LENGTH, TooltipShort=u"钢管壁厚", TooltipLong=u"碳钢基体壁厚 WT，不小于 HG/T 2437 表4 管件最小壁厚 (mm)")
def FITTING_LINED_PTFE_ELBOW(
    s,
    D=60.3,
    R_BEND=114.0,
    D_FL=165.0,
    C_FL=18.0,
    D_RF=102.0,
    T_LIN=3.0,
    WT=5.6,
    ID=u"FITTING_LINED_PTFE_ELBOW",
    **kw
):
    u"""衬氟/衬胶防腐 90度法兰弯头 (双法兰 + 加厚衬里法兰翻边 + 弯管)。"""
    D = max(25.0, float(D))
    r_out = D / 2.0
    WT = max(2.0, min(r_out * 0.35, float(WT)))
    T_LIN = max(2.0, min(r_out * 0.25, float(T_LIN)))
    r_in = max(5.0, r_out - WT - T_LIN)
    R_BEND = float(R_BEND)
    if R_BEND < 1.0:
        R_BEND = 1.0
    D_FL = max(D + 20.0, float(D_FL))
    C_FL = max(10.0, float(C_FL))
    D_RF = max(D + 4.0, min(D_FL - 4.0, float(D_RF)))
    f_flare = max(3.0, T_LIN + 1.0)

    # R_BEND 为 HG/T 2437 表4 的中心至法兰密封面尺寸 A（含衬里翻边厚度）。
    # 防干涉：两端法兰盘内端面不得越过对面法兰外缘，否则常规法兰会互相穿模。
    A_min = D_FL / 2.0 + C_FL + f_flare + 2.0
    if R_BEND < A_min:
        R_BEND = A_min
    R_ARC = max(r_out + 1.0, R_BEND - f_flare)

    o_body = ARC3D(s, D=r_out, R=R_ARC, A=90.0)
    p0 = o_body.pointAt(0)
    v0 = o_body.directionAt(0)
    p1 = o_body.pointAt(1)
    v1 = o_body.directionAt(1)

    # 双端法兰盘 (沿各自端面朝弯头内侧：p0 内侧为 -X，p1 内侧为 -Y)
    o_fl0 = CYLINDER(s, R=D_FL / 2.0, H=C_FL, O=0.0).rotateY(-90.0).translate((p0.x(), p0.y(), p0.z()))
    o_fl1 = CYLINDER(s, R=D_FL / 2.0, H=C_FL, O=0.0).rotateX(90.0).translate((p1.x(), p1.y(), p1.z()))
    o_body.uniteWith(o_fl0)
    o_fl0.erase()
    o_body.uniteWith(o_fl1)
    o_fl1.erase()

    # 加厚衬里法兰翻边 (各自沿外法向向外突面：p0 为 +X，p1 为 +Y)
    o_lr0 = CYLINDER(s, R=D_RF / 2.0, H=f_flare, O=0.0).rotateY(90.0).translate((p0.x(), p0.y(), p0.z()))
    o_lr1 = CYLINDER(s, R=D_RF / 2.0, H=f_flare, O=0.0).rotateX(-90.0).translate((p1.x(), p1.y(), p1.z()))
    o_body.uniteWith(o_lr0)
    o_lr0.erase()
    o_body.uniteWith(o_lr1)
    o_lr1.erase()

    # 贯通防腐内流道一次差集（两端延长段各自向弯头内侧伸入 4 mm，确保与 ARC3D 连通并穿出翻边突面）
    o_in = ARC3D(s, D=r_in, R=R_ARC, A=90.0)
    o_ext0 = CYLINDER(s, R=r_in, H=f_flare + 8.0, O=0.0).rotateY(90.0).translate((p0.x() - 4.0, p0.y(), p0.z()))
    o_ext1 = CYLINDER(s, R=r_in, H=f_flare + 8.0, O=0.0).rotateX(-90.0).translate((p1.x(), p1.y() - 4.0, p1.z()))
    o_in.uniteWith(o_ext0)
    o_ext0.erase()
    o_in.uniteWith(o_ext1)
    o_ext1.erase()

    o_body.subtractFrom(o_in)
    o_in.erase()

    pt0 = (p0.x() + f_flare, p0.y(), p0.z())
    pt1 = (p1.x(), p1.y() + f_flare, p1.z())
    s.setPoint(pt0, v0)
    s.setPoint(pt1, v1)
    s.setLinearDimension('R_BEND', (0.0, 0.0, 0.0), pt0)
