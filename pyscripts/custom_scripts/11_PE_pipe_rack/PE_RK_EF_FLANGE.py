# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Flange", FirstPortEndtypes="FL", TooltipShort=u"管骨架PE成品电熔法兰管件", TooltipLong=u"钢骨架塑料复合管成品电熔法兰管件，含螺栓孔法兰盘与电熔承口套筒。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort=u"套筒外径D1", TooltipLong=u"电熔端外径，必须大于D2")
@param(D2=LENGTH, TooltipShort=u"熔区内孔D2", TooltipLong=u"电熔承口内径，必须大于0")
@param(H_STEP=LENGTH, TooltipShort=u"止口厚度h", TooltipLong=u"内部限位止口轴向长度，必须大于0")
@param(N_BOLT=INT, TooltipShort=u"螺栓孔数n", TooltipLong=u"法兰盘均布螺栓孔个数")
@param(D_BOLT=LENGTH, TooltipShort=u"螺栓孔径d", TooltipLong=u"单个螺栓孔直径，必须大于0")
@param(DB=LENGTH, TooltipShort=u"螺栓孔中心圆Db", TooltipLong=u"螺栓孔分布圆直径，必须大于0")
@param(D3=LENGTH, TooltipShort=u"通流内径D3", TooltipLong=u"法兰端通孔内径，必须大于0")
@param(THK=LENGTH, TooltipShort=u"法兰盘厚delta", TooltipLong=u"法兰盘厚度，必须大于0")
@param(L=LENGTH, TooltipShort=u"管件总长L", TooltipLong=u"电熔法兰总长度，必须大于THK", Ask4Dist=True)
@param(D4=LENGTH, TooltipShort=u"法兰外径D4", TooltipLong=u"法兰盘外径，必须大于DB")
def PE_RK_EF_FLANGE(s, D1=96.0, D2=70.0, H_STEP=10.0, N_BOLT=4, D_BOLT=18.0, DB=125.0, D3=50.0, THK=18.0, L=78.0, D4=154.0, ID="PE_RK_EF_FLANGE", **kw):
    d1 = float(D1)
    d2 = float(D2)
    h_step = float(H_STEP)
    n_bolt = int(round(float(N_BOLT)))
    d_bolt = float(D_BOLT)
    db = float(DB)
    d3 = float(D3)
    thk = float(THK)
    length = float(L)
    d4 = float(D4)
    if d4 <= d1 + 4.0:
        d4 = d1 + 20.0
    if length <= thk + 4.0:
        length = thk + 20.0
    r1 = d1 / 2.0
    r2 = d2 / 2.0
    r3 = d3 / 2.0
    r4 = d4 / 2.0
    rb = db / 2.0
    rh = max(2.0, d_bolt / 2.0)
    # Flange disc at z=0..thk, sleeve at z=thk..length
    disc = CYLINDER(s, R=r4, H=thk, O=0.0)
    sleeve = CYLINDER(s, R=r1, H=length - thk + 0.1, O=0.0).translate((0.0, 0.0, thk - 0.1))
    disc.uniteWith(sleeve)
    sleeve.erase()
    # Subtract through bore D3 and socket bore D2
    bore = CYLINDER(s, R=r3, H=length + 0.4, O=0.0).translate((0.0, 0.0, -0.2))
    sock_z = max(thk + 2.0, thk + h_step)
    if sock_z < length - 2.0 and r2 > r3 + 0.5:
        sock = CYLINDER(s, R=r2, H=length - sock_z + 0.2, O=0.0).translate((0.0, 0.0, sock_z))
        bore.uniteWith(sock)
        sock.erase()
    if n_bolt >= 3 and rb > r1 + rh + 0.5 and rb + rh < r4 - 0.5:
        for i in range(n_bolt):
            ang = 2.0 * pi * float(i) / float(n_bolt)
            hx = rb * cos(ang)
            hy = rb * sin(ang)
            hole = CYLINDER(s, R=rh, H=thk + 0.4, O=0.0).translate((hx, hy, -0.2))
            bore.uniteWith(hole)
            hole.erase()
    disc.subtractFrom(bore)
    bore.erase()
    disc.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((0.0, 0.0, length), (0.0, 0.0, 1.0))
    s.setLinearDimension("L", (r4, 0.0, 0.0), (r4, 0.0, length))
    s.setLinearDimension("D4", (-r4, 0.0, 0.0), (r4, 0.0, 0.0))
    s.setLinearDimension("D1", (-r1, 0.0, length), (r1, 0.0, length))
