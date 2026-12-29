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
    TooltipShort=u"API 2000 / 2210 储罐顶阻火呼吸阀总成",
    TooltipLong=u"API 2000 / API 2210 储罐顶部组合式阻火呼吸阀总成，含底部法兰(Z=0 朝+Z)、带拉杆螺栓的阻火芯组件、分流三通及双侧正负压呼吸阀罩壳（外形按厂商样本工程包络建模）",
    LengthUnit="mm",
    Ports="1",
    FirstPortEndtypes="FL",
)
@group("MainDimensions", TooltipLong=u"API 2000 组合式阻火呼吸阀主要外形尺寸")
@param(D=LENGTH, TooltipShort=u"连接管外径", TooltipLong=u"储罐顶接管外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"底法兰外径", TooltipLong=u"底部安装法兰外径 (mm)")
@param(C_FL=LENGTH, TooltipShort=u"底法兰厚度", TooltipLong=u"底部安装法兰厚度 (mm)")
@param(D_ARR=LENGTH, TooltipShort=u"阻火芯壳外径", TooltipLong=u"组合阻火器外壳外径 (mm)")
@param(H_TOTAL=LENGTH, TooltipShort=u"总高度", TooltipLong=u"底法兰面至呼吸阀罩顶总高 H (mm)", Ask4Dist=True)
@param(W_TOTAL=LENGTH, TooltipShort=u"总宽度", TooltipLong=u"双侧正负压阀罩外缘总宽 W (mm)", Ask4Dist=True)
def SPEC_BREATHER_ARRESTER_API2000(
    s,
    D=60.3,
    D_FL=152.0,
    C_FL=19.1,
    D_ARR=210.0,
    H_TOTAL=520.0,
    W_TOTAL=410.0,
    ID=u"SPEC_BREATHER_ARRESTER_API2000",
    **kw
):
    d_pipe = max(35.0, float(D))
    d_fl = max(d_pipe + 40.0, float(D_FL))
    c_fl = max(14.0, float(C_FL))
    d_arr = max(d_fl * 1.08, float(D_ARR))
    h_tot = max(320.0, float(H_TOTAL))
    w_tot = max(d_arr * 1.45, float(W_TOTAL))

    r_pipe = d_pipe * 0.5
    r_fl = d_fl * 0.5
    r_arr = d_arr * 0.5
    r_house = max(r_pipe * 1.35, min(w_tot * 0.24, r_arr * 0.72))
    x_off = max(r_house * 1.12, (w_tot - 2.0 * r_house) * 0.5)

    # 1. 底部安装法兰（Z=0~C_FL）与过渡渐扩短节
    o_main = CYLINDER(s, R=r_fl, H=c_fl, O=0.0)
    z_arr_bot = c_fl + max(42.0, h_tot * 0.12)
    o_cone1 = CONE(s, R1=r_pipe * 1.15, R2=r_arr * 0.88, H=z_arr_bot - c_fl + 8.0, E=0.0).translate((0.0, 0.0, c_fl - 4.0))
    o_main.uniteWith(o_cone1)
    o_cone1.erase()

    # 2. API 2210 阻火器芯盘组（下法兰 + 波纹阻火芯外筒 + 上法兰 + 4 根检修拉杆）
    h_arr = max(68.0, h_tot * 0.18)
    c_arr = max(16.0, c_fl * 0.90)
    o_af1 = CYLINDER(s, R=r_arr, H=c_arr, O=0.0).translate((0.0, 0.0, z_arr_bot))
    o_main.uniteWith(o_af1)
    o_af1.erase()

    o_acore = CYLINDER(s, R=r_arr * 0.84, H=h_arr, O=0.0).translate((0.0, 0.0, z_arr_bot))
    o_main.uniteWith(o_acore)
    o_acore.erase()

    o_af2 = CYLINDER(s, R=r_arr, H=c_arr, O=0.0).translate((0.0, 0.0, z_arr_bot + h_arr - c_arr))
    o_main.uniteWith(o_af2)
    o_af2.erase()

    tie_r = max(7.0, r_arr * 0.055)
    r_tie = r_arr * 0.91
    for i in range(4):
        ang = math.pi * (0.25 + 0.5 * i)
        o_tie = CYLINDER(s, R=tie_r, H=h_arr + 12.0, O=0.0).translate(
            (r_tie * math.cos(ang), r_tie * math.sin(ang), z_arr_bot - 6.0)
        )
        o_main.uniteWith(o_tie)
        o_tie.erase()

    # 3. 上部过渡锥、中央分流三通与双侧水平支管
    z_arr_top = z_arr_bot + h_arr
    z_tee = z_arr_top + max(58.0, h_tot * 0.15)
    o_cone2 = CONE(s, R1=r_arr * 0.85, R2=r_pipe * 1.18, H=z_tee - z_arr_top + 6.0, E=0.0).translate((0.0, 0.0, z_arr_top - 4.0))
    o_main.uniteWith(o_cone2)
    o_cone2.erase()

    o_arm = CYLINDER(s, R=r_pipe * 0.95, H=2.0 * x_off, O=0.0).rotateY(90.0).translate((-x_off, 0.0, z_tee))
    o_main.uniteWith(o_arm)
    o_arm.erase()

    # 4. 双侧正压/负压呼吸阀腔体、检查盖法兰与防雨帽（顶面精确位于 Z = H_TOTAL）
    z_house_bot = z_tee - r_pipe * 0.72
    cap_h = max(32.0, min(65.0, r_house * 0.45))
    z_cap_bot = h_tot - cap_h
    h_house = max(60.0, z_cap_bot - z_house_bot)
    for sx in (-1.0, 1.0):
        cx = sx * x_off
        o_hb = CYLINDER(s, R=r_house * 0.88, H=h_house + 4.0, O=0.0).translate((cx, 0.0, z_house_bot))
        o_main.uniteWith(o_hb)
        o_hb.erase()

        o_rim = CYLINDER(s, R=r_house, H=max(16.0, h_house * 0.14), O=0.0).translate((cx, 0.0, z_cap_bot - 12.0))
        o_main.uniteWith(o_rim)
        o_rim.erase()

        o_cap = CONE(s, R1=r_house * 1.04, R2=r_house * 0.24, H=cap_h, E=0.0).translate((cx, 0.0, z_cap_bot))
        o_main.uniteWith(o_cap)
        o_cap.erase()

    # Port 1：储罐顶部安装法兰口（Z=0，朝 +Z）
    o_main.setColor(34)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension("H_TOTAL", (0.0, 0.0, 0.0), (0.0, 0.0, h_tot))
    s.setLinearDimension("W_TOTAL", (-w_tot * 0.5, 0.0, z_tee), (w_tot * 0.5, 0.0, z_tee))
