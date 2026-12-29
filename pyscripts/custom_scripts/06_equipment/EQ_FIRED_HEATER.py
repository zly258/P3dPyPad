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

@activate(Group="Equipment",
          TooltipShort=u"管式加热炉 (HG/T 20525)",
          TooltipLong=u"HG/T 20525 立式圆筒管式炉，含炉体、内衬、底部燃烧器、水平管程进出口与顶部烟囱，用于工艺介质加热",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"管式加热炉主要几何尺寸参数")
@param(D_SHELL=LENGTH, TooltipShort=u"炉体外径", TooltipLong=u"炉体圆筒外径 D (mm)")
@param(H_SHELL=LENGTH, TooltipShort=u"炉体高度", TooltipLong=u"炉底至炉顶平台高度 H (mm)", Ask4Dist=True)
@param(D_CHIMNEY=LENGTH, TooltipShort=u"烟囱直径", TooltipLong=u"顶部烟囱外径 Dc (mm)")
@param(H_CHIMNEY=LENGTH, TooltipShort=u"烟囱高度", TooltipLong=u"炉顶至烟囱出口高度 Hc (mm)")
@param(N_BURNER=INT, TooltipShort=u"燃烧器数", TooltipLong=u"底部燃烧器数量，常用 1~4")
@param(NOZ_IN=LENGTH, TooltipShort=u"进口口径", TooltipLong=u"管程进口接管公称通径 DN (mm)")
@param(NOZ_OUT=LENGTH, TooltipShort=u"出口口径", TooltipLong=u"管程出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出长", TooltipLong=u"接管法兰面距炉体外壁伸出长度 (mm)")
def EQ_FIRED_HEATER(
    s,
    D_SHELL=2600.0,
    H_SHELL=9000.0,
    D_CHIMNEY=900.0,
    H_CHIMNEY=3000.0,
    N_BURNER=1,
    NOZ_IN=100.0,
    NOZ_OUT=100.0,
    NOZ_EXT=250.0,
    ID=u"EQ_FIRED_HEATER",
    **kw
):
    u"""立式圆筒管式炉 (EL 0 = 炉底板底面，+Z 向上)。"""
    D_SHELL = max(600.0, float(D_SHELL))
    R = D_SHELL / 2.0
    H_SHELL = max(1200.0, float(H_SHELL))
    D_CHIMNEY = max(200.0, min(D_SHELL * 0.8, float(D_CHIMNEY)))
    R_C = D_CHIMNEY / 2.0
    H_CHIMNEY = max(400.0, float(H_CHIMNEY))
    N_BURNER = int(N_BURNER)
    if N_BURNER < 1:
        N_BURNER = 1
    if N_BURNER > 6:
        N_BURNER = 6
    NOZ_IN = max(25.0, float(NOZ_IN))
    NOZ_OUT = max(25.0, float(NOZ_OUT))
    NOZ_EXT = max(100.0, float(NOZ_EXT))

    t_base = max(20.0, D_SHELL * 0.012)

    # 1. 炉底板
    o_main = CYLINDER(s, R=R + 40.0, H=t_base, O=0.0)

    # 2. 炉体圆筒
    z_top = t_base + H_SHELL
    o_shell = CYLINDER(s, R=R, H=H_SHELL, O=0.0).translate((0.0, 0.0, t_base))
    o_main.uniteWith(o_shell)
    o_shell.erase()

    # 3. 炉顶锥形过渡段（炉体到烟囱）
    h_cone = max(200.0, R * 0.45)
    o_cone = CONE(s, R1=R, R2=R_C, H=h_cone, E=0.0).translate((0.0, 0.0, z_top))
    o_main.uniteWith(o_cone)
    o_cone.erase()

    # 4. 烟囱
    z_chim = z_top + h_cone
    o_chim = CYLINDER(s, R=R_C, H=H_CHIMNEY, O=0.0).translate((0.0, 0.0, z_chim))
    o_main.uniteWith(o_chim)
    o_chim.erase()

    # 烟囱顶部加强圈
    o_ch_rim = CYLINDER(s, R=R_C + 30.0, H=30.0, O=R_C - 8.0).translate((0.0, 0.0, z_chim + H_CHIMNEY - 34.0))
    o_main.uniteWith(o_ch_rim)
    o_ch_rim.erase()

    # 5. 炉体外部加强环（每 2 米一道）
    n_ring = max(1, int(H_SHELL / 2000.0))
    for i in range(1, n_ring + 1):
        z_r = t_base + H_SHELL * i / float(n_ring + 1)
        o_ring = CYLINDER(s, R=R + 22.0, H=50.0, O=R - 6.0).translate((0.0, 0.0, z_r))
        o_main.uniteWith(o_ring)
        o_ring.erase()

    # 6. 底部燃烧器（炉底伸出向下）
    r_bur = max(80.0, R * 0.11)
    h_bur = max(300.0, R * 0.35)
    for i in range(N_BURNER):
        if N_BURNER == 1:
            bx = 0.0
            by = 0.0
        else:
            ang = math.radians(360.0 / N_BURNER * i)
            bx = (R * 0.55) * math.cos(ang)
            by = (R * 0.55) * math.sin(ang)
        o_bur = CYLINDER(s, R=r_bur, H=h_bur, O=0.0).translate((bx, by, -h_bur))
        o_main.uniteWith(o_bur)
        o_bur.erase()
        # 燃烧器法兰
        o_bf = CYLINDER(s, R=r_bur * 1.6, H=24.0, O=0.0).translate((bx, by, -h_bur))
        o_main.uniteWith(o_bf)
        o_bf.erase()

    ports = []

    # 7. 管程进出口（炉体下部与上部侧面，+X 与 -X）
    for noz_d, z_h, is_in in ((NOZ_IN, t_base + H_SHELL * 0.25, True),
                              (NOZ_OUT, t_base + H_SHELL * 0.80, False)):
        r_n = noz_d / 2.0
        r_nf = r_n + 55.0
        if is_in:
            o_p = CYLINDER(s, R=r_n, H=NOZ_EXT + 60.0, O=0.0).rotateY(-90.0).translate((-R + 60.0, 0.0, z_h))
            o_f = CYLINDER(s, R=r_nf, H=18.0, O=0.0).rotateY(-90.0).translate((-R - NOZ_EXT + 18.0, 0.0, z_h))
            ports.append(((-R - NOZ_EXT, 0.0, z_h), (-1.0, 0.0, 0.0)))
        else:
            o_p = CYLINDER(s, R=r_n, H=NOZ_EXT + 60.0, O=0.0).rotateY(90.0).translate((R - 60.0, 0.0, z_h))
            o_f = CYLINDER(s, R=r_nf, H=18.0, O=0.0).rotateY(90.0).translate((R + NOZ_EXT - 18.0, 0.0, z_h))
            ports.append(((R + NOZ_EXT, 0.0, z_h), (1.0, 0.0, 0.0)))
        o_main.uniteWith(o_p)
        o_p.erase()
        o_main.uniteWith(o_f)
        o_f.erase()

    # 8. 烟囱顶部烟气出口（向上）
    ports.append(((0.0, 0.0, z_chim + H_CHIMNEY), (0.0, 0.0, 1.0)))

    for p, v in ports:
        o_main.setColor(155)
        s.setPoint(p, v)

    s.setLinearDimension('D_SHELL', (-R, 0.0, t_base), (R, 0.0, t_base))
    s.setLinearDimension('H_SHELL', (R + 40.0, 0.0, t_base), (R + 40.0, 0.0, z_top))
