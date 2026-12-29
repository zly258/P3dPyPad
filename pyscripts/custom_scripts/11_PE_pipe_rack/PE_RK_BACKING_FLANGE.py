# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"管骨架PE背压法兰盘", TooltipLong=u"钢骨架塑料复合管配用活套背压法兰盘，含标准外径DO、内径DI、螺栓孔圆DB、厚度THK及均布螺栓孔。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(DO=LENGTH, TooltipShort=u"法兰外径Do", TooltipLong=u"法兰盘外径，必须大于DI", Ask4Dist=True)
@param(DI=LENGTH, TooltipShort=u"法兰内径Di", TooltipLong=u"法兰盘内孔直径，必须大于0")
@param(DB=LENGTH, TooltipShort=u"螺栓孔中心距Db", TooltipLong=u"螺栓孔分布圆直径，介于DI与DO之间")
@param(THK=LENGTH, TooltipShort=u"法兰厚度delta_f", TooltipLong=u"法兰盘厚度，必须大于0")
@param(N_BOLT=INT, TooltipShort=u"螺栓孔数n", TooltipLong=u"法兰盘均布螺栓孔个数")
@param(D_BOLT=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"单个螺栓孔直径，必须大于0")
def PE_RK_BACKING_FLANGE(s, DO=160.0, DI=98.0, DB=125.0, THK=18.0, N_BOLT=4, D_BOLT=18.0, ID="PE_RK_BACKING_FLANGE", **kw):
    do = float(DO)
    di = float(DI)
    db = float(DB)
    thk = float(THK)
    n_bolt = int(round(float(N_BOLT)))
    d_bolt = float(D_BOLT)
    if do <= di + 10.0:
        do = di + 40.0
    if thk <= 2.0:
        thk = 18.0
    ro = do / 2.0
    ri = di / 2.0
    rb = db / 2.0
    rh = max(2.0, d_bolt / 2.0)
    disc = CYLINDER(s, R=ro, H=thk, O=0.0)
    holes = CYLINDER(s, R=ri, H=thk + 0.4, O=0.0).translate((0.0, 0.0, -0.2))
    if n_bolt >= 3 and rb > ri + rh + 0.5 and rb + rh < ro - 0.5:
        for i in range(n_bolt):
            ang = 2.0 * pi * float(i) / float(n_bolt)
            hx = rb * cos(ang)
            hy = rb * sin(ang)
            h = CYLINDER(s, R=rh, H=thk + 0.4, O=0.0).translate((hx, hy, -0.2))
            holes.uniteWith(h)
            h.erase()
    disc.subtractFrom(holes)
    holes.erase()
    disc.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, thk), (0.0, 0.0, 1.0))
    s.setLinearDimension("DO", (-ro, 0.0, thk), (ro, 0.0, thk))
    s.setLinearDimension("THK", (ro, 0.0, 0.0), (ro, 0.0, thk))
    s.setLinearDimension("DI", (-ri, 0.0, thk), (ri, 0.0, thk))
