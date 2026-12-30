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


@activate(Group="Olet", TooltipShort=u"上海佑利工业马鞍接头", TooltipLong=u"上海佑利CPVC/UPVC工业用马鞍接头(Saddle joint, GB工业系列)", LengthUnit="mm", Ports="2", FirstPortEndtypes="Universal_ET")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(R_PIPE=LENGTH, TooltipShort=u"主管外半径R", TooltipLong=u"匹配主管外半径R(mm)")
@param(D_PAD=LENGTH, TooltipShort=u"马鞍外径Phi", TooltipLong=u"马鞍底盘外径Phi(mm)")
@param(D1=LENGTH, TooltipShort=u"支管承口外径Phi1", TooltipLong=u"支管承口外径Phi1(mm)")
@param(DN_OD=LENGTH, TooltipShort=u"支管插径dn", TooltipLong=u"支管匹配管外径dn(mm)")
@param(L=LENGTH, TooltipShort=u"总高度L", TooltipLong=u"马鞍接头总高度L(mm)")
@param(LS=LENGTH, TooltipShort=u"承插深度l", TooltipLong=u"支管承插深度l(mm)")
@param(M=LENGTH, TooltipShort=u"外伸高度M", TooltipLong=u"主管外壁至支管端面高度M(mm)")
def YOULI_SADDLE_SW_GB(s, R_PIPE=37.5, D_PAD=72.0, D1=32.0, DN_OD=25.0, L=40.0, LS=19.0, M=28.0, **kw):
    R_PIPE = max(float(R_PIPE), 20.0)
    D_PAD = max(float(D_PAD), 30.0)
    DN_OD = max(float(DN_OD), 10.0)
    r_d1 = max(float(D1) / 2.0, DN_OD / 2.0 + 1.5)
    L = max(float(L), 20.0)
    M = max(float(M), 12.0)
    LS = min(max(float(LS), 6.0), M - 2.0)

    r_sock = DN_OD / 2.0
    r_bore = max(r_sock - 2.0, 2.0)
    t_saddle = max(min(M - LS, 10.0), 4.0)
    y_top = R_PIPE + M
    y_bot = y_top - L
    if y_bot >= R_PIPE - 0.5:
        y_bot = R_PIPE - 2.0

    # 马鞍弧形底板：沿 X 主管外包圆柱 与 沿 +Y 底盘外径限位圆柱 求交
    o0 = CYLINDER(s, R=R_PIPE + t_saddle, H=D_PAD + 4.0, O=0.0).rotateY(90.0).translate((-(D_PAD / 2.0 + 2.0), 0.0, 0.0))
    pad_h = (R_PIPE + t_saddle + 2.0) - y_bot
    pad_cyl = CYLINDER(s, R=D_PAD / 2.0, H=max(pad_h, 4.0), O=0.0).rotateX(-90.0).translate((0.0, y_bot, 0.0))
    o0.intersectWith(pad_cyl)
    pad_cyl.erase()

    # 支管承口立柱（沿 +Y 方向从主管外壁内部无缝伸至 y_top）
    y_stem_bot = max(R_PIPE - 2.5, y_bot)
    stem = CYLINDER(s, R=r_d1, H=max(y_top - y_stem_bot, 4.0), O=0.0).rotateX(-90.0).translate((0.0, y_stem_bot, 0.0))
    o0.uniteWith(stem)
    stem.erase()

    # 一次性差集刀具：主管外圆裁切 + 支管通孔 + 支管承口孔
    cut = CYLINDER(s, R=R_PIPE, H=D_PAD + 8.0, O=0.0).rotateY(90.0).translate((-(D_PAD / 2.0 + 4.0), 0.0, 0.0))
    # 支管通孔：采用略小于承口内径的圆孔，确保穿过底板后切面完整
    bore_y0 = max(y_bot - 2.0, 0.0)
    bore = CYLINDER(s, R=r_bore, H=max(y_top - bore_y0 + 1.0, 4.0), O=0.0).rotateX(-90.0).translate((0.0, bore_y0, 0.0))
    cut.uniteWith(bore)
    bore.erase()
    sock = CYLINDER(s, R=r_sock, H=LS + 0.5, O=0.0).rotateX(-90.0).translate((0.0, y_top - LS, 0.0))
    cut.uniteWith(sock)
    sock.erase()

    o0.subtractFrom(cut)
    cut.erase()

    # 全部布尔完成后统一上色
    o0.setColor(8)

    # 端口：对齐 Plant 3D 原厂 CPNS Olet 约定，S1 在主管轴线朝 -Y，S2 在支管承口端面朝 +Y
    s.setPoint((0.0, 0.0, 0.0), (0.0, -1.0, 0.0))
    s.setPoint((0.0, y_top, 0.0), (0.0, 1.0, 0.0))
