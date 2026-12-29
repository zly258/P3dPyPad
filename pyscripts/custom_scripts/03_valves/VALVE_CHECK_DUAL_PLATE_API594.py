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

@activate(
    Group="Valve",
    TooltipShort=u"API 594 双瓣止回阀 (对夹/支耳式)",
    TooltipLong=u"API 594 双瓣止回阀（支持对夹 WF 与全支耳 LUG 型式），含紧凑圆环阀体、双侧突面密封面、上下双销轴止动螺塞、顶部起吊耳及可选圆周支耳",
    LengthUnit="mm",
    Ports="2",
    FirstPortEndtypes="FL",
)
@group("MainDimensions", TooltipLong=u"API 594 双瓣止回阀主要外形尺寸")
@param(D=LENGTH, TooltipShort=u"公称管径外径", TooltipLong=u"连接管道外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"阀体端面至端面结构长度 L (mm)", Ask4Dist=True)
@param(D_BODY=LENGTH, TooltipShort=u"阀体外径", TooltipLong=u"阀体圆环主体外径 (mm)")
@param(N_LUGS=INT, TooltipShort=u"支耳数量", TooltipLong=u"圆周螺纹支耳数(0=对夹式 WF，大于0=支耳式 LUG)")
@param(LUG_D=LENGTH, TooltipShort=u"支耳外径", TooltipLong=u"支耳式阀体外包络直径，参考 ASME B16.5 法兰外径 (mm)")
def VALVE_CHECK_DUAL_PLATE_API594(
    s,
    D=60.3,
    L_FACE=60.0,
    D_BODY=105.0,
    N_LUGS=0,
    LUG_D=152.0,
    ID=u"VALVE_CHECK_DUAL_PLATE_API594",
    **kw
):
    d_pipe = max(30.0, float(D))
    l_face = max(30.0, float(L_FACE))
    d_body = max(d_pipe + 20.0, float(D_BODY))
    n_lugs = max(0, int(round(N_LUGS)))
    lug_d = max(d_body + 16.0, float(LUG_D))

    half_l = l_face * 0.5
    r_body = d_body * 0.5
    rf_t = min(3.2, l_face * 0.08)

    # 1. 主圆环阀体与两侧突面密封台阶（端面精确位于 -L_FACE/2 与 +L_FACE/2）
    o_main = CYLINDER(s, R=r_body, H=l_face - 2.0 * rf_t, O=0.0).rotateY(90.0).translate((-(half_l - rf_t), 0.0, 0.0))
    o_rf = CYLINDER(s, R=r_body * 0.88, H=l_face, O=0.0).rotateY(90.0).translate((-half_l, 0.0, 0.0))
    o_main.uniteWith(o_rf)
    o_rf.erase()

    # 中部加强凸缘环
    rib_w = max(10.0, l_face * 0.24)
    o_rib = CYLINDER(s, R=r_body * 1.03, H=rib_w, O=0.0).rotateY(90.0).translate((-rib_w * 0.5, 0.0, 0.0))
    o_main.uniteWith(o_rib)
    o_rib.erase()

    # 2. 双瓣止回阀标志性上下双销轴（铰链轴+限位轴）外部螺塞凸台 (独立实体，亮黄铜 42)
    pin_r = max(9.0, min(22.0, r_body * 0.11))
    o_pins = None
    for sx in (-1.0, 1.0):
        o_pin = CYLINDER(s, R=pin_r, H=r_body * 2.12, O=0.0).translate((sx * l_face * 0.18, 0.0, -r_body * 1.06))
        if o_pins is None:
            o_pins = o_pin
        else:
            o_pins.uniteWith(o_pin)
            o_pin.erase()
    if o_pins is not None:
        o_pins.setColor(47)

    # 3. 支耳式 (LUG) 圆周均布螺纹支耳（N_LUGS > 0 时生成）
    if n_lugs > 0:
        r_lug_out = lug_d * 0.5
        lug_rad = max(10.0, min(28.0, (r_lug_out - r_body) * 0.72 + 8.0))
        r_bc = max(r_body, r_lug_out - lug_rad)
        lug_len = max(l_face - 2.0 * rf_t, l_face * 0.78)
        for i in range(n_lugs):
            ang = 2.0 * math.pi * (i + 0.5) / float(n_lugs)
            ly = r_bc * math.cos(ang)
            lz = r_bc * math.sin(ang)
            o_lug = CYLINDER(s, R=lug_rad, H=lug_len, O=0.0).rotateY(90.0).translate((-lug_len * 0.5, ly, lz))
            o_main.uniteWith(o_lug)
            o_lug.erase()
            # 支耳与阀体间径向连接桥，确保单实体无缝连接
            bridge_len = max(12.0, r_bc - r_body * 0.75)
            o_br = BOX(s, L=lug_len * 0.86, W=bridge_len, H=lug_rad * 1.5).rotateX(math.degrees(ang)).translate(
                (0.0, (r_body * 0.75 + bridge_len * 0.5) * math.cos(ang), (r_body * 0.75 + bridge_len * 0.5) * math.sin(ang))
            )
            o_main.uniteWith(o_br)
            o_br.erase()
    # 主圆环阀体设为明亮不锈钢银灰 (9)
    o_main.setColor(155)

    # 4. 顶部起吊吊耳 (独立实体，工业天蓝 152)
    z_top_base = (lug_d * 0.5 if n_lugs > 0 else r_body) - 6.0
    ear_h = max(28.0, r_body * 0.26)
    ear_w = max(22.0, r_body * 0.20)
    ear_t = max(12.0, min(32.0, l_face * 0.24))
    o_ear = BOX(s, L=ear_t, W=ear_w, H=ear_h).translate((0.0, 0.0, z_top_base + ear_h * 0.5))
    o_eye = CYLINDER(s, R=ear_w * 0.52, H=ear_t, O=0.0).rotateY(90.0).translate((-ear_t * 0.5, 0.0, z_top_base + ear_h))
    o_ear.uniteWith(o_eye)
    o_eye.erase()
    o_ear.setColor(155)

    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension("L_FACE", (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
