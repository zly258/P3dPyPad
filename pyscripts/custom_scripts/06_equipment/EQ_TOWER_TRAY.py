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
          TooltipShort=u"塔板 (浮阀/筛板/泡罩)",
          TooltipLong=u"塔内件塔板总成：塔盘板、降液管、溢流堰与支撑圈，按 T_TYPE 选择筛板/浮阀/泡罩型式，用于板式塔气液传质",
          LengthUnit="mm",
          Ports="1")
@group("MainDimensions", TooltipLong=u"塔板主要几何尺寸参数")
@param(D_TOWER=LENGTH, TooltipShort=u"塔内径", TooltipLong=u"塔器筒体内径 Di (mm)")
@param(T_TYPE=ENUM, TooltipShort=u"塔板型式", TooltipLong=u"塔盘型式代号")
@enum(0, u"筛板 (Sieve Tray)")
@enum(1, u"浮阀板 (Valve Tray)")
@enum(2, u"泡罩板 (Bubble Cap Tray)")
@param(N_PASS=INT, TooltipShort=u"流径数", TooltipLong=u"单流/双流/四流，1~4")
@param(D_DOWN=LENGTH, TooltipShort=u"降液管宽", TooltipLong=u"降液管弦长宽度 Wd (mm)")
@param(H_WEIR=LENGTH, TooltipShort=u"溢流堰高", TooltipLong=u"出口溢流堰高度 hw (mm)", Ask4Dist=True)
@param(T_TRAY=LENGTH, TooltipShort=u"塔盘厚度", TooltipLong=u"塔盘板厚度 t (mm)")
@param(PITCH=LENGTH, TooltipShort=u"开孔间距", TooltipLong=u"筛孔/阀孔中心距 s (mm)")
def EQ_TOWER_TRAY(
    s,
    D_TOWER=1200.0,
    T_TYPE=0,
    N_PASS=1,
    D_DOWN=140.0,
    H_WEIR=50.0,
    T_TRAY=6.0,
    PITCH=75.0,
    ID=u"EQ_TOWER_TRAY",
    **kw
):
    u"""塔板总成 (塔盘平面在 Z=0，降液管向下，溢流堰向上)。"""
    D_TOWER = max(400.0, float(D_TOWER))
    R = D_TOWER / 2.0
    T_TYPE = int(T_TYPE)
    if T_TYPE < 0 or T_TYPE > 2:
        T_TYPE = 0
    N_PASS = int(N_PASS)
    if N_PASS < 1:
        N_PASS = 1
    if N_PASS > 4:
        N_PASS = 4
    D_DOWN = max(60.0, float(D_DOWN))
    if D_DOWN > R * 0.8:
        D_DOWN = R * 0.8
    H_WEIR = max(10.0, float(H_WEIR))
    T_TRAY = max(3.0, float(T_TRAY))
    PITCH = max(30.0, float(PITCH))

    Wd = D_DOWN
    half_chord = R - Wd * 0.5

    # 1. 塔盘板（带降液管缺口的圆板用整圆近似，降液管另行叠加）
    o_main = CYLINDER(s, R=R - 4.0, H=T_TRAY, O=0.0).translate((0.0, 0.0, -T_TRAY))

    # 2. 支撑圈（沿塔壁一周的托圈）
    o_ring = CYLINDER(s, R=R - 2.0, H=18.0, O=R - 60.0).translate((0.0, 0.0, -T_TRAY - 18.0))
    o_main.uniteWith(o_ring)
    o_ring.erase()

    # 3. 溢流堰与降液管（按流径数布置）
    if N_PASS == 1:
        # 单流：一侧降液管，弦长方向沿 X，位于 +Y 侧（塔盘边缘内侧）
        y_dn = math.sqrt(max(0.0, R * R - half_chord * half_chord))
        o_weir = CORNERBOX(s, L=2.0 * half_chord, W=8.0, H=H_WEIR).translate(
            (-half_chord, y_dn - 8.0, 0.0))
        o_main.uniteWith(o_weir)
        o_weir.erase()
        # 降液管底板（紧贴塔盘下方，向内收，保证与塔盘接触）
        o_dn = CORNERBOX(s, L=2.0 * half_chord * 0.94, W=Wd * 0.88, H=T_TRAY).translate(
            (-half_chord * 0.94, y_dn - Wd * 0.92, -T_TRAY - 120.0))
        o_main.uniteWith(o_dn)
        o_dn.erase()
        # 降液管两侧挡板
        for dy in (0.0, Wd * 0.88 - 6.0):
            o_side = CORNERBOX(s, L=2.0 * half_chord * 0.94, W=6.0, H=120.0).translate(
                (-half_chord * 0.94, y_dn - Wd * 0.92 + dy, -T_TRAY - 120.0))
            o_main.uniteWith(o_side)
            o_side.erase()
    else:
        n_dn = 2 if N_PASS <= 2 else 4
        for i in range(n_dn):
            ang = 90.0 + 360.0 / n_dn * i
            rad = math.radians(ang)
            # 降液管中心位于塔盘边缘内侧，宽 Wd
            r_dn = R - Wd * 0.55
            cx = r_dn * math.cos(rad)
            cy = r_dn * math.sin(rad)
            # 弦长：按外侧边缘处圆内弦长裁剪，避免降液管矩形角伸出塔盘外
            r_outer = min(R - 4.0, r_dn + Wd * 0.35)
            chord = 2.0 * math.sqrt(max(0.0, (R - 4.0) ** 2 - r_outer ** 2))
            chord = max(Wd * 0.8, min(chord, 2.0 * half_chord))
            o_dn = CORNERBOX(s, L=chord * 0.94, W=Wd * 0.88, H=T_TRAY).translate(
                (-chord * 0.47, -Wd * 0.44, -T_TRAY - 120.0))
            o_dn.rotateZ(ang - 90.0)
            o_dn.translate((cx, cy, 0.0))
            o_main.uniteWith(o_dn)
            o_dn.erase()
            # 降液管两侧竖直挡板（将底板与塔盘板连成一体，避免悬空）
            for dy in (0.0, Wd * 0.88 - 6.0):
                o_side = CORNERBOX(s, L=chord * 0.94, W=6.0, H=120.0 + T_TRAY).translate(
                    (-chord * 0.47, -Wd * 0.44 + dy, -T_TRAY - 120.0))
                o_side.rotateZ(ang - 90.0)
                o_side.translate((cx, cy, 0.0))
                o_main.uniteWith(o_side)
                o_side.erase()
            o_weir = CORNERBOX(s, L=chord * 0.94, W=8.0, H=H_WEIR).translate(
                (-chord * 0.47, -Wd * 0.44, 0.0))
            o_weir.rotateZ(ang - 90.0)
            o_weir.translate((cx, cy, 0.0))
            o_main.uniteWith(o_weir)
            o_weir.erase()

    # 4. 塔盘上的传质元件（按型式）
    #    只在塔盘有效鼓泡区（半径 R*0.85 内、避开降液管弦长）内布置
    r_active = R * 0.85
    # 降液管所在的 +Y 侧边界：传质元件不得越过这里，否则会与降液管重叠
    y_max_hole = math.sqrt(max(0.0, R * R - half_chord * half_chord)) - Wd * 0.15
    if T_TYPE == 0:
        # 筛板：真正挖出通孔（布尔差集），而不是叠一圈小圆柱——
        # 叠加小圆柱在 HLR 里只是几道圆圈，看不出是孔。
        n_ring = int((r_active - PITCH) / PITCH) + 1
        hole_r = max(3.0, PITCH * 0.13)
        for ir in range(1, n_ring + 1):
            rr = PITCH * ir
            if rr > r_active:
                break
            n_ang = max(6, int(2.0 * math.pi * rr / PITCH))
            for ia in range(n_ang):
                a = 2.0 * math.pi * ia / n_ang
                hx = rr * math.cos(a)
                hy = rr * math.sin(a)
                if hy > y_max_hole:
                    continue
                # 切割体上下各留 5 mm 余量，保证贯通
                o_h = CYLINDER(s, R=hole_r, H=T_TRAY + 10.0, O=0.0).translate(
                    (hx, hy, -T_TRAY - 5.0))
                o_main.subtractFrom(o_h)
                o_h.erase()
    elif T_TYPE == 1:
        # 浮阀：每个阀孔位一只小方阀片（悬于塔盘上方）
        valve_l = PITCH * 0.42
        n_ring = int((r_active - PITCH) / PITCH) + 1
        for ir in range(1, n_ring + 1):
            rr = PITCH * ir
            if rr > r_active:
                break
            n_ang = max(6, int(2.0 * math.pi * rr / PITCH))
            for ia in range(n_ang):
                a = 2.0 * math.pi * ia / n_ang
                hx = rr * math.cos(a)
                hy = rr * math.sin(a)
                if hy > R - Wd * 1.05:
                    continue
                o_v = CORNERBOX(s, L=valve_l, W=valve_l, H=3.0).translate(
                    (hx - valve_l / 2.0, hy - valve_l / 2.0, 8.0))
                o_main.uniteWith(o_v)
                o_v.erase()
                # 阀腿
                for sx in (-1.0, 1.0):
                    o_leg = CORNERBOX(s, L=3.0, W=3.0, H=8.0).translate(
                        (hx + sx * valve_l * 0.42 - 1.5, hy - 1.5, 0.0))
                    o_main.uniteWith(o_leg)
                    o_leg.erase()
    else:
        # 泡罩板：每个升气管上套一只圆筒形泡罩，顶部带齿缝
        cap_r = PITCH * 0.38
        cap_h = max(60.0, PITCH * 0.55)
        n_ring = int((r_active - PITCH) / (PITCH * 1.15)) + 1
        for ir in range(1, n_ring + 1):
            rr = PITCH * 1.15 * ir
            if rr > r_active:
                break
            n_ang = max(5, int(2.0 * math.pi * rr / (PITCH * 1.15)))
            for ia in range(n_ang):
                a = 2.0 * math.pi * ia / n_ang
                hx = rr * math.cos(a)
                hy = rr * math.sin(a)
                if hy > R - Wd * 1.05:
                    continue
                # 升气管
                o_riser = CYLINDER(s, R=cap_r * 0.72, H=cap_h, O=cap_r * 0.60).translate((hx, hy, -T_TRAY))
                o_main.uniteWith(o_riser)
                o_riser.erase()
                # 泡罩圆筒
                o_cap = CYLINDER(s, R=cap_r, H=cap_h * 0.82, O=0.0).translate((hx, hy, -T_TRAY + cap_h * 0.12))
                o_main.uniteWith(o_cap)
                o_cap.erase()
                # 泡罩顶盖
                o_ct = CYLINDER(s, R=cap_r, H=cap_h * 0.12, O=0.0).translate((hx, hy, -T_TRAY + cap_h * 0.94))
                o_main.uniteWith(o_ct)
                o_ct.erase()

    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    s.setLinearDimension('D_TOWER', (-R, 0.0, 0.0), (R, 0.0, 0.0))
    s.setLinearDimension('H_WEIR', (0.0, R - 20.0, 0.0), (0.0, R - 20.0, H_WEIR))
