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

@activate(Group="Support", TooltipShort=u"上海佑利塑料管托", TooltipLong=u"上海佑利GFPP工业用塑料管卡管托(GB工业系列)", LengthUnit="mm", Ports="1", FirstPortEndtypes="Undefined_ET")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D=LENGTH, TooltipShort=u"适配管外径D", TooltipLong=u"适配管道外径D(mm)")
@param(H=LENGTH, TooltipShort=u"安装中心高H", TooltipLong=u"管道中心至底面高度H(mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底座宽度W", TooltipLong=u"管托底座宽度W(mm)")
@param(THK=LENGTH, TooltipShort=u"管托厚度THK", TooltipLong=u"管托沿管轴向宽度THK(mm)")
@param(D_HOLE=LENGTH, TooltipShort=u"安装孔径d", TooltipLong=u"底座固定螺栓孔直径d(mm)")
def YOULI_SUPPORT_CLIP_GB(s, D=20.0, H=30.0, W_BASE=26.0, THK=16.0, D_HOLE=5.0, **kw):
    D = max(float(D), 12.0)
    r_pipe = D / 2.0
    H = max(float(H), r_pipe + 8.0)
    W_BASE = max(float(W_BASE), D + 6.0)
    THK = max(float(THK), 10.0)
    D_HOLE = max(float(D_HOLE), 3.0)
    wall = max(min(D * 0.16, 6.0), 3.0)
    r_out = r_pipe + wall
    # C-shaped cradle cylinder
    o0 = CYLINDER(s, R=r_out, H=THK, O=0.0).rotateY(90.0).translate((-THK / 2.0, 0.0, 0.0))
    # Flared snap-in entry lips at top of C-cradle
    lip_w = r_out * 0.42
    for sy in (-1.0, 1.0):
        lip = BOX(s, L=lip_w, W=wall * 1.2, H=THK).rotateX(sy * 28.0).translate((0.0, sy * (r_pipe * 0.72), r_pipe * 0.85))
        o0.uniteWith(lip)
        lip.erase()
    # Mounting base block + lower wide foot flange
    foot_h = max(H * 0.22, 5.0)
    stem_h = max(H - r_pipe * 0.55, 6.0)
    base_stem = BOX(s, L=W_BASE * 0.82, W=stem_h, H=THK).translate((0.0, 0.0, -H + stem_h / 2.0))
    o0.uniteWith(base_stem)
    base_stem.erase()
    foot = BOX(s, L=W_BASE * 1.12, W=foot_h, H=THK * 1.10).translate((0.0, 0.0, -H + foot_h / 2.0))
    o0.uniteWith(foot)
    foot.erase()
    # Subtract pipe cavity + top snap opening + counterbored mounting bolt hole
    pipe_cut = CYLINDER(s, R=r_pipe, H=THK + 4.0, O=0.0).rotateY(90.0).translate((-THK / 2.0 - 2.0, 0.0, 0.0))
    o0.subtractFrom(pipe_cut)
    pipe_cut.erase()
    slot_w = r_pipe * 1.52
    slot = BOX(s, L=slot_w, W=r_out * 1.6, H=THK + 4.0).translate((0.0, 0.0, r_pipe * 0.95))
    o0.subtractFrom(slot)
    slot.erase()
    hole = CYLINDER(s, R=D_HOLE / 2.0, H=H + 2.0, O=0.0).translate((0.0, 0.0, -H - 1.0))
    o0.subtractFrom(hole)
    hole.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, -H))
