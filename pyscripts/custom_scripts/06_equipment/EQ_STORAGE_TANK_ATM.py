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
          TooltipShort=u"常压储罐 (NB/T 47003.1)",
          TooltipLong=u"NB/T 47003.1 立式圆筒形钢制焊接常压容器，含平底、筒体、碟形顶与顶部人孔，适用于常压储液罐、中间槽与缓冲罐",
          LengthUnit="mm",
          Ports="4")
@group("MainDimensions", TooltipLong=u"常压储罐主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"筒体内径", TooltipLong=u"储罐筒体内径 D (mm)")
@param(H_SHELL=LENGTH, TooltipShort=u"筒体高", TooltipLong=u"罐底至筒体上切线高度 H (mm)", Ask4Dist=True)
@param(H_ROOF=LENGTH, TooltipShort=u"罐顶高", TooltipLong=u"碟形罐顶高度 (mm)")
@param(T_BOT=LENGTH, TooltipShort=u"底板厚", TooltipLong=u"平底板厚度 (mm)")
@param(D_MH=LENGTH, TooltipShort=u"人孔口径", TooltipLong=u"罐顶人孔公称通径 DN (mm)")
@param(N_IN=LENGTH, TooltipShort=u"进口口径", TooltipLong=u"顶部进口接管公称通径 DN (mm)")
@param(N_OUT=LENGTH, TooltipShort=u"出口口径", TooltipLong=u"侧下部出口接管公称通径 DN (mm)")
@param(NOZ_EXT=LENGTH, TooltipShort=u"接管伸出长", TooltipLong=u"接管法兰面距罐壁伸出长度 (mm)")
def EQ_STORAGE_TANK_ATM(
    s,
    D=2000.0,
    H_SHELL=3000.0,
    H_ROOF=400.0,
    T_BOT=20.0,
    D_MH=500.0,
    N_IN=80.0,
    N_OUT=100.0,
    NOZ_EXT=200.0,
    ID=u"EQ_STORAGE_TANK_ATM",
    **kw
):
    u"""NB/T 47003.1 立式常压储罐 (EL 0 = 罐底板底面，+Z 向上)。"""
    D = max(400.0, float(D))
    R = D / 2.0
    H_SHELL = float(H_SHELL)
    if H_SHELL < 300.0:
        H_SHELL = 300.0
    H_ROOF = float(H_ROOF)
    if H_ROOF < 60.0:
        H_ROOF = 60.0
    if H_ROOF > R * 0.95:
        H_ROOF = R * 0.95
    T_BOT = max(6.0, float(T_BOT))
    D_MH = max(300.0, min(D * 0.6, float(D_MH)))
    N_IN = max(25.0, float(N_IN))
    N_OUT = max(25.0, float(N_OUT))
    NOZ_EXT = max(80.0, float(NOZ_EXT))

    # 1. 平底板（略大于筒体，伸出法兰边）
    r_base = R + 60.0
    o_main = CYLINDER(s, R=r_base, H=T_BOT, O=0.0)

    # 2. 筒体
    o_shell = CYLINDER(s, R=R, H=H_SHELL, O=0.0).translate((0.0, 0.0, T_BOT))
    o_main.uniteWith(o_shell)
    o_shell.erase()

    # 3. 碟形罐顶（用椭球封头近似常压拱顶，落在筒体上切线）
    z_top = T_BOT + H_SHELL
    o_roof = ELLIPSOIDHEAD(s, R=R, H=H_ROOF).translate((0.0, 0.0, z_top - 4.0))
    o_main.uniteWith(o_roof)
    o_roof.erase()

    # 4. 顶部加强角钢圈（罐顶与筒体连接处）
    o_ring = CYLINDER(s, R=R + 18.0, H=40.0, O=R - 6.0).translate((0.0, 0.0, z_top - 40.0))
    o_main.uniteWith(o_ring)
    o_ring.erase()

    # 5. 罐底边缘板外圈（伸出部分做成坡形，便于辨认平底）
    o_rim = CYLINDER(s, R=r_base, H=T_BOT * 0.5, O=R).translate((0.0, 0.0, T_BOT - T_BOT * 0.5))
    o_main.uniteWith(o_rim)
    o_rim.erase()

    ports = []

    # 6. 罐顶人孔（带法兰盖）
    r_mh = D_MH / 2.0
    r_mh_fl = r_mh + 70.0
    x_mh = R * 0.45
    # 罐顶是椭球面：距中心 r 处的曲面高度按 z = z_top + H_ROOF*sqrt(1-(r/R)^2) 计算。
    # 直接用一个固定高度会让偏离中心的接管悬空或穿透顶盖。
    def roof_z(r):
        rr = min(abs(r) / R, 0.999)
        return z_top + H_ROOF * math.sqrt(max(0.0, 1.0 - rr * rr))

    z_mh = roof_z(x_mh)
    o_mh_n = CYLINDER(s, R=r_mh, H=180.0, O=0.0).translate((x_mh, 0.0, z_mh - 60.0))
    o_main.uniteWith(o_mh_n)
    o_mh_n.erase()
    o_mh_f = CYLINDER(s, R=r_mh_fl, H=22.0, O=0.0).translate((x_mh, 0.0, z_mh + 120.0))
    o_main.uniteWith(o_mh_f)
    o_mh_f.erase()
    o_mh_c = CYLINDER(s, R=r_mh_fl * 0.98, H=14.0, O=0.0).translate((x_mh, 0.0, z_mh + 142.0))
    o_main.uniteWith(o_mh_c)
    o_mh_c.erase()

    # 7. 顶部进口接管（按所在半径处的罐顶高度定位）
    r_in = N_IN / 2.0
    r_in_f = r_in + 55.0
    x_in = -R * 0.40
    z_in_roof = roof_z(x_in)
    o_in = CYLINDER(s, R=r_in, H=NOZ_EXT + 120.0, O=0.0).translate((x_in, 0.0, z_in_roof - 60.0))
    o_main.uniteWith(o_in)
    o_in.erase()
    z_in_face = z_in_roof - 60.0 + NOZ_EXT + 120.0
    o_in_f = CYLINDER(s, R=r_in_f, H=18.0, O=0.0).translate((x_in, 0.0, z_in_face - 18.0))
    o_main.uniteWith(o_in_f)
    o_in_f.erase()
    ports.append(((x_in, 0.0, z_in_face), (0.0, 0.0, 1.0)))

    # 8. 侧下部出口接管（+X 方向）
    r_out = N_OUT / 2.0
    r_out_f = r_out + 55.0
    z_out = T_BOT + max(150.0, H_SHELL * 0.08)
    o_out = CYLINDER(s, R=r_out, H=NOZ_EXT + 60.0, O=0.0).rotateY(90.0).translate((R - 60.0, 0.0, z_out))
    o_main.uniteWith(o_out)
    o_out.erase()
    o_out_f = CYLINDER(s, R=r_out_f, H=18.0, O=0.0).rotateY(90.0).translate((R + NOZ_EXT - 18.0, 0.0, z_out))
    o_main.uniteWith(o_out_f)
    o_out_f.erase()
    ports.append(((R + NOZ_EXT, 0.0, z_out), (1.0, 0.0, 0.0)))

    # 9. 顶部放空接管（同样按罐顶局部高度定位）
    r_v = max(20.0, r_in * 0.6)
    x_v = R * 0.25
    z_v_roof = roof_z(x_v)
    o_v = CYLINDER(s, R=r_v, H=160.0, O=0.0).translate((x_v, 0.0, z_v_roof - 50.0))
    o_main.uniteWith(o_v)
    o_v.erase()
    ports.append(((x_v, 0.0, z_v_roof + 110.0), (0.0, 0.0, 1.0)))

    # 10. 罐底排污接管（-Z 向下）
    r_dr = max(20.0, r_out * 0.6)
    o_dr = CYLINDER(s, R=r_dr, H=120.0, O=0.0).rotateX(180.0).translate((-R * 0.35, 0.0, 0.0))
    o_main.uniteWith(o_dr)
    o_dr.erase()
    ports.append(((-R * 0.35, 0.0, -120.0), (0.0, 0.0, -1.0)))

    for p, v in ports:
        o_main.setColor(155)
        s.setPoint(p, v)

    s.setLinearDimension('D', (R, 0.0, T_BOT), (-R, 0.0, T_BOT))
    s.setLinearDimension('H_SHELL', (R + 60.0, 0.0, T_BOT), (R + 60.0, 0.0, z_top))
