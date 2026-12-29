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
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Valve",
          TooltipShort=u"法兰 Y 型过滤器 (HG/T 21637)",
          TooltipLong=u"HG/T 21637 PN16 法兰连接 Y 型管道过滤器，含双端法兰、直管体、45度向下斜滤筒与盲法兰排污盖",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"Y 型过滤器结构长度及斜滤筒外形尺寸参数")
@param(D=LENGTH, TooltipShort=u"连接管外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"法兰端面至端面结构长度 L (mm)", Ask4Dist=True)
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 (mm)")
@param(L_LEG=LENGTH, TooltipShort=u"斜滤筒长度", TooltipLong=u"管道中心至排污盲法兰端面斜向长度 (mm)", Ask4Dist=True)
@param(D_LEG=LENGTH, TooltipShort=u"斜滤筒外径", TooltipLong=u"45度斜向滤筒外径 (mm)")
def SPEC_STRAINER_Y(
    s,
    D=114.3,
    L_FACE=350.0,
    D_FL=220.0,
    C_FL=20.0,
    L_LEG=260.0,
    D_LEG=133.0,
    ID=u"SPEC_STRAINER_Y",
    **kw
):
    u"""法兰 Y 型过滤器 (中心在原点, Port 1 在 X=-L/2, Port 2 在 X=+L/2, 斜滤筒沿 +X/-Z 45度向下)。"""
    D = max(25.0, float(D))
    L_FACE = float(L_FACE)
    if L_FACE < 1.0:
        L_FACE = 1.0
    D_FL = max(D + 40.0, float(D_FL))
    C_FL = max(12.0, float(C_FL))
    L_LEG = float(L_LEG)
    if L_LEG < 1.0:
        L_LEG = 1.0
    D_LEG = max(D * 1.05, float(D_LEG))

    half_l = L_FACE / 2.0
    r_pipe = D / 2.0
    r_fl = D_FL / 2.0
    r_body = r_pipe * 1.12
    r_leg = D_LEG / 2.0
    r_cap_fl = r_leg * 1.42
    c_cap = max(14.0, C_FL * 0.9)

    # 1. 双端法兰与直管主体
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_fl2 = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((half_l - C_FL, 0.0, 0.0))
    o_main.uniteWith(o_fl2)
    o_fl2.erase()

    o_body = CYLINDER(s, R=r_body, H=L_FACE - 2.0 * C_FL + 6.0, O=0.0).rotateY(90.0).translate((-(half_l - C_FL + 3.0), 0.0, 0.0))
    o_main.uniteWith(o_body)
    o_body.erase()

    # 2. 45度向下斜滤筒 + 滤筒端法兰 + 盲法兰排污盖 + 排污丝堵
    leg_net = max(40.0, L_LEG - 2.0 * c_cap)
    o_leg = CYLINDER(s, R=r_leg, H=leg_net + 10.0, O=0.0).translate((0.0, 0.0, -10.0))
    o_cap_fl = CYLINDER(s, R=r_cap_fl, H=c_cap, O=0.0).translate((0.0, 0.0, leg_net - 2.0))
    o_leg.uniteWith(o_cap_fl)
    o_cap_fl.erase()

    o_blind = CYLINDER(s, R=r_cap_fl, H=c_cap, O=0.0).translate((0.0, 0.0, leg_net + c_cap - 4.0))
    o_leg.uniteWith(o_blind)
    o_blind.erase()

    # 旋转 135 度使 +Z 指向 (+X, 0, -Z) 45 度向下
    o_leg.rotateY(135.0).translate((-half_l * 0.12, 0.0, 0.0))
    o_main.uniteWith(o_leg)
    o_leg.erase()
    o_main.setColor(155)

    # 排污盲法兰螺栓圈 (ACI 40 暖铜色) + 真六角排污丝堵 (ACI 40)
    z_bolt0 = leg_net - 5.0
    r_bcd = r_leg * 1.22
    r_bolt = max(4.0, r_cap_fl * 0.08)
    n_bolts = 6 if r_cap_fl < 100.0 else 8
    o_trim = None
    for i in range(n_bolts):
        ang = 2.0 * 3.141592653589793 * i / float(n_bolts)
        bx = r_bcd * math.cos(ang)
        by = r_bcd * math.sin(ang)
        ob = CYLINDER(s, R=r_bolt, H=2.0 * c_cap + 6.0, O=0.0).translate((bx, by, z_bolt0))
        if o_trim is None:
            o_trim = ob
        else:
            o_trim.uniteWith(ob)
            ob.erase()

    plug_af = max(18.0, r_leg * 0.38)
    plug_h = max(16.0, c_cap * 0.9)
    plug_w = plug_af * 1.16
    o_plug = CORNERBOX(s, L=plug_w, W=plug_af, H=plug_h).translate((-plug_w / 2.0, -plug_af / 2.0, 0.0))
    for ang in (60.0, 120.0):
        o_pt = CORNERBOX(s, L=plug_w, W=plug_af, H=plug_h).translate((-plug_w / 2.0, -plug_af / 2.0, 0.0)).rotateZ(ang)
        o_plug.intersectWith(o_pt)
        o_pt.erase()
    o_plug.translate((0.0, 0.0, leg_net + 2.0 * c_cap - 6.0))
    o_trim.uniteWith(o_plug)
    o_plug.erase()
    o_trim.rotateY(135.0).translate((-half_l * 0.12, 0.0, 0.0))
    o_trim.setColor(47)

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
    s.setLinearDimension('L_LEG', (0.0, 0.0, 0.0), (L_LEG * 0.7071, 0.0, -L_LEG * 0.7071))
