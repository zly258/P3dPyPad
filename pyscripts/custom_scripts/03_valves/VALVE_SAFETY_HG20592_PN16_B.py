# -*- coding: utf-8 -*-
"""
================================================================================
 零件名称 : 弹簧式安全阀 (Spring-loaded Safety Valve) — 垂直安装 / 开放式弹簧
            HG/T 20592-2009 PN16 RF（B 系列 / 公制管）法兰连接
 设计标准 : 法兰 HG/T 20592-2009 PN16 RF（B 系列）
 公称压力 : PN16 / 密封面 RF（突面 f = 2 mm）
 端   口  : 2 个，进口 FL（底部 -Z），出口 FL（侧面 +X）

 ★ 参数化方式（关键：避开 Plant 3D 保留字段冲突）：
   1) DN、D 是 ASpec 部件库保留字段（公称直径 / 匹配外径 OD），只在 CSV 作显示列，
      脚本里绝不声明同名 @param —— 否则参数绑定冲突、规格读不到；
   2) 进口管外径脚本参数用 D_IN（非保留名），脚本内部据此反查 DN 作兜底；
   3) 法兰各参数（D_FL/C_FL/K/LH/N/RF）仍全部作为脚本参数，进出口各一套；
   4) H_IN / L_OUT / H_TOP 为安装尺寸，填 0 时自动推算。
   脚本 @param 共 19 个（18 尺寸 + END_TYPE 枚举），CSV 中同名列一一对应；
   DN/D 为额外显示列。END_TYPE 为 Plant 3D 阀门元件库必需声明。

 坐标架构（垂直安装，进口朝下、出口朝右）：
   入口法兰面 Z = 0，法向 (0,0,-1)；阀体中心线位于 Z = H_IN
   出口法兰面 X = L_OUT，法向 (1,0,0)
   顶部开放式弹簧框架：立柱 + 螺旋弹簧 + 顶部圆阀帽 + 下垂手柄
================================================================================
"""

import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

import math as _m

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *


# ==============================================================================
# 内置参考表：仅当某法兰参数为 0（缺省）时按 DN 查表兜底。
# 正常运行时各尺寸由 CSV 逐列传入脚本参数，不依赖查表。
# DN: (法兰外径D, 孔中心圆K, 孔径L, 孔数n, 厚度C, 突面直径d)
# ==============================================================================
FLANGE_SIZE_TABLE = {
    15:  ( 95.0,  65.0, 14.0,  4, 16.0,  45.0),
    20:  (105.0,  75.0, 14.0,  4, 18.0,  58.0),
    25:  (115.0,  85.0, 14.0,  4, 18.0,  68.0),
    32:  (140.0, 100.0, 18.0,  4, 18.0,  78.0),
    40:  (150.0, 110.0, 18.0,  4, 18.0,  88.0),
    50:  (165.0, 125.0, 18.0,  4, 18.0, 102.0),
    65:  (185.0, 145.0, 18.0,  8, 18.0, 122.0),
    80:  (200.0, 160.0, 18.0,  8, 20.0, 138.0),
    100: (220.0, 180.0, 18.0,  8, 20.0, 158.0),
    125: (250.0, 210.0, 18.0,  8, 22.0, 188.0),
    150: (285.0, 240.0, 22.0,  8, 22.0, 212.0),
    200: (340.0, 295.0, 22.0, 12, 24.0, 268.0),
    250: (405.0, 355.0, 26.0, 12, 26.0, 320.0),
    300: (460.0, 410.0, 26.0, 12, 28.0, 378.0),
    350: (520.0, 470.0, 26.0, 16, 30.0, 438.0),
    400: (580.0, 525.0, 30.0, 16, 32.0, 490.0),
    450: (640.0, 585.0, 30.0, 20, 40.0, 550.0),
    500: (715.0, 650.0, 33.0, 20, 44.0, 610.0),
}

# B 系列（公制管）钢管外径
PIPE_OD_TABLE = {
    15: 18.0,  20: 25.0,  25: 32.0,  32: 38.0,  40: 45.0,
    50: 57.0,  65: 76.0,  80: 89.0, 100: 108.0, 125: 133.0,
    150: 159.0, 200: 219.0, 250: 273.0, 300: 325.0,
    350: 377.0, 400: 426.0, 450: 478.0, 500: 530.0,
}


@activate(Group="Valve",
          TooltipShort=u"弹簧式安全阀 HG/T 20592 PN16 RF B系列（参数对应CSV）",
          TooltipLong=u"HG/T 20592-2009 PN16 RF（B系列公制管）法兰连接弹簧式安全阀；"
                      u"垂直安装，入口朝下(-Z)、出口水平(+X)；"
                      u"顶部开放式弹簧框架：立柱+螺旋弹簧+圆阀帽+下垂手柄；"
                      u"进口按 D_IN 管外径定规格，法兰各参数逐列传入，进出口可异径；"
                      u"DN/D 为 CSV 显示列，脚本不声明同名参数。",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions",
       TooltipLong=u"18 个脚本参数与 CSV 同名列一一对应（DN/D 为显示列不在此列）；"
                   u"进口 D_IN + 法兰 D_FL_IN/C_FL_IN/K_IN/LH_IN/N_IN/RF_IN，"
                   u"出口同套；H_IN/L_OUT/H_TOP 填 0 自动推算")
# ---------- 进口规格与法兰参数（DN 为保留字段，脚本不声明；用 D_IN 定规格） ----------
@param(D_IN=LENGTH, TooltipShort=u"进口管外径",
       TooltipLong=u"进口钢管外径（B系列公制管，如 DN50=57）；"
                   u"对应 CSV 显示列 D，脚本内据此反查 DN 兜底")
@param(D_FL_IN=LENGTH, TooltipShort=u"进口法兰外径",
       TooltipLong=u"进口法兰外径 D（HG/T 20592 PN16）")
@param(C_FL_IN=LENGTH, TooltipShort=u"进口法兰厚度",
       TooltipLong=u"进口法兰厚度 C")
@param(K_IN=LENGTH, TooltipShort=u"进口螺栓孔中心圆",
       TooltipLong=u"进口法兰螺栓孔中心圆 K")
@param(LH_IN=LENGTH, TooltipShort=u"进口螺栓孔径",
       TooltipLong=u"进口法兰螺栓孔径 L")
@param(N_IN=LENGTH, TooltipShort=u"进口螺栓孔数",
       TooltipLong=u"进口法兰螺栓孔数 n")
@param(RF_IN=LENGTH, TooltipShort=u"进口突面直径",
       TooltipLong=u"进口法兰 RF 突面直径 d")
# ---------- 出口规格与法兰参数 ----------
@param(DN_OUT=LENGTH, TooltipShort=u"出口公称直径DN",
       TooltipLong=u"出口法兰 DN（15~500，可与进口异径）")
@param(D_OUT=LENGTH, TooltipShort=u"出口管外径",
       TooltipLong=u"出口钢管外径 D（B系列公制管）")
@param(D_FL_OUT=LENGTH, TooltipShort=u"出口法兰外径",
       TooltipLong=u"出口法兰外径 D")
@param(C_FL_OUT=LENGTH, TooltipShort=u"出口法兰厚度",
       TooltipLong=u"出口法兰厚度 C")
@param(K_OUT=LENGTH, TooltipShort=u"出口螺栓孔中心圆",
       TooltipLong=u"出口法兰螺栓孔中心圆 K")
@param(LH_OUT=LENGTH, TooltipShort=u"出口螺栓孔径",
       TooltipLong=u"出口法兰螺栓孔径 L")
@param(N_OUT=LENGTH, TooltipShort=u"出口螺栓孔数",
       TooltipLong=u"出口法兰螺栓孔数 n")
@param(RF_OUT=LENGTH, TooltipShort=u"出口突面直径",
       TooltipLong=u"出口法兰 RF 突面直径 d")
# ---------- 安装尺寸 ----------
@param(H_IN=LENGTH, TooltipShort=u"入口面至出口中心线高",
       TooltipLong=u"入口法兰面(Z=0)至出口中心线距离；填0自动推算", Ask4Dist=True)
@param(L_OUT=LENGTH, TooltipShort=u"阀体中心至出口法兰面距",
       TooltipLong=u"阀体中心线至出口法兰面距离；填0自动推算", Ask4Dist=True)
@param(H_TOP=LENGTH, TooltipShort=u"入口面至顶帽高",
       TooltipLong=u"入口法兰面(Z=0)至顶帽顶面距离；填0自动推算", Ask4Dist=True)
# 连接端型式：Plant 3D 阀门元件库按 END_TYPE 归类端口，必须与 CSV 同名列匹配
@param(END_TYPE=ENUM, TooltipShort=u"连接端型式",
       TooltipLong=u"0=法兰(FL) 1=承插焊(SW) 2=对焊(BW) 3=螺纹(TH)")
@enum(0, u"法兰连接 (FL)")
@enum(1, u"承插焊 (SW)")
@enum(2, u"对焊 (BW)")
@enum(3, u"螺纹连接 (TH)")
def VALVE_SAFETY_HG20592_PN16_B(s,
                         D_IN=18.0,
                         D_FL_IN=95.0, C_FL_IN=16.0, K_IN=65.0,
                         LH_IN=14.0, N_IN=4.0, RF_IN=45.0,
                         DN_OUT=15.0, D_OUT=18.0,
                         D_FL_OUT=95.0, C_FL_OUT=16.0, K_OUT=65.0,
                         LH_OUT=14.0, N_OUT=4.0, RF_OUT=45.0,
                         H_IN=82.5, L_OUT=101.5, H_TOP=265.5,
                         END_TYPE=0,
                         ID=u"VALVE_SAFETY_HG20592_PN16_B",
                         **kw):
    u"""HG/T 20592-2009 PN16 RF（B系列）弹簧式安全阀；所有法兰尺寸由参数传入。
    DN/D 为 ASpec 保留显示字段，脚本用 D_IN 定进口规格，内部反查 DN 兜底。"""

    # ---------- 0) 解析规格；法兰参数为 0 时查表兜底 ----------
    def _resolve_dn(v):
        try:
            d = int(round(float(v)))
        except (TypeError, ValueError):
            d = 0
        if d not in FLANGE_SIZE_TABLE:
            raise ValueError(u"DN %s 不在标准表内，可选：%s" %
                             (v, sorted(FLANGE_SIZE_TABLE.keys())))
        return d

    def _dn_from_od(od):
        u"""从 B 系列管外径反查最接近的 DN（脚本不接收 DN 参数时的兜底）。"""
        best, diff = 0, 1e18
        try:
            od = float(od)
        except (TypeError, ValueError):
            od = 0.0
        for d, od_std in PIPE_OD_TABLE.items():
            delta = abs(od - od_std)
            if delta < diff:
                diff, best = delta, d
        return best

    # 进口 DN 由管外径 D_IN 反查（DN 是保留字段，脚本不接收）
    dn_in = _dn_from_od(D_IN)
    dn_out = _resolve_dn(DN_OUT)

    # 管外径：为 0 时查 B 系列表
    if D_IN <= 0:
        D_IN = PIPE_OD_TABLE.get(dn_in, 57.0)
    if D_OUT <= 0:
        D_OUT = PIPE_OD_TABLE.get(dn_out, 45.0)

    # 进口法兰各参数：为 0 时查表兜底
    _fi = FLANGE_SIZE_TABLE[dn_in]
    if D_FL_IN <= 0: D_FL_IN = _fi[0]
    if K_IN <= 0:    K_IN    = _fi[1]
    if LH_IN <= 0:   LH_IN   = _fi[2]
    if N_IN <= 0:    N_IN    = _fi[3]
    if C_FL_IN <= 0: C_FL_IN = _fi[4]
    if RF_IN <= 0:   RF_IN   = _fi[5]

    # 出口法兰各参数：为 0 时查表兜底
    _fo = FLANGE_SIZE_TABLE[dn_out]
    if D_FL_OUT <= 0: D_FL_OUT = _fo[0]
    if K_OUT <= 0:    K_OUT    = _fo[1]
    if LH_OUT <= 0:   LH_OUT   = _fo[2]
    if N_OUT <= 0:    N_OUT    = _fo[3]
    if C_FL_OUT <= 0: C_FL_OUT = _fo[4]
    if RF_OUT <= 0:   RF_OUT   = _fo[5]

    # 映射到几何内部变量
    D_fl_in, D_fl_out = D_FL_IN, D_FL_OUT      # 法兰外径（推算公式用）
    C_in, C_out = C_FL_IN, C_FL_OUT           # 法兰厚度
    K_i, L_i, n_i = K_IN, LH_IN, int(round(N_IN))
    K_o, L_o, n_o = K_OUT, LH_OUT, int(round(N_OUT))

    OD_in, OD_out = D_IN, D_OUT
    r_in = OD_in / 2.0                        # 进口管颈半径
    r_out = OD_out / 2.0                      # 出口管颈半径
    r_fl_in = D_fl_in / 2.0                   # 进口法兰半径
    r_fl_out = D_fl_out / 2.0                 # 出口法兰半径
    r_rf_in = RF_IN / 2.0                     # 进口突面半径
    r_rf_out = RF_OUT / 2.0                   # 出口突面半径
    f_rf = 2.0                                # RF 突面高度
    ov = 0.5

    # ---------- 1) 尺寸推算 ----------
    if H_IN <= 0:
        H_IN = C_in + 0.7 * D_fl_in
    if L_OUT <= 0:
        L_OUT = C_out + 0.9 * D_fl_in
    if H_TOP <= 0:
        H_TOP = H_IN + 1.4 * D_fl_in + 50.0

    H_IN = max(H_IN, C_in + 1.2 * r_out + 20.0)
    L_OUT = max(L_OUT, C_out + 1.2 * r_out + 20.0)
    H_TOP = max(H_TOP, H_IN + 1.2 * D_fl_in + 40.0)

    # 安全布尔运算封装
    def _safe_unite(base, tool, tag=""):
        try:
            base.uniteWith(tool)
        except Exception as e:
            print("UNITE ERROR [%s]: %s" % (tag, str(e)))
        finally:
            if tool:
                tool.erase()

    def _safe_subtract(base, tool, tag=""):
        try:
            base.subtractFrom(tool)
        except Exception as e:
            print("SUBTRACT ERROR [%s]: %s" % (tag, str(e)))
        finally:
            if tool:
                tool.erase()

    # ---------- 2) 螺栓孔辅助函数 ----------
    def _add_bolt_holes(flange, axis, C_thk, start_coord, K, L_hole, n_hole,
                        c_y=0.0, c_z=0.0):
        if n_hole <= 0:
            return
        r_k = K / 2.0
        r_h = L_hole / 2.0
        step = 360.0 / float(n_hole)
        ang_off = step / 2.0
        for i in range(n_hole):
            a = _m.radians(ang_off + i * step)
            u = r_k * _m.cos(a)
            v = r_k * _m.sin(a)
            if axis == 'Z':
                hole = CYLINDER(s, R=r_h, H=C_thk + 2.0 * ov, O=0.0) \
                    .translate((c_y + u, c_z + v, start_coord - ov))
            elif axis == 'X':
                hole = CYLINDER(s, R=r_h, H=C_thk + 2.0 * ov, O=0.0) \
                    .rotateY(90.0).translate((start_coord - ov, c_y + u, c_z + v))
            else:
                continue
            _safe_subtract(flange, hole, "flange_hole")

    # ---------- 3) 入口法兰及颈部（底部 -Z） ----------
    o_in_rf = CYLINDER(s, R=r_rf_in, H=f_rf + ov, O=0.0).translate((0.0, 0.0, 0.0))
    o_in_fl = CYLINDER(s, R=r_fl_in, H=C_in - f_rf + ov, O=0.0) \
        .translate((0.0, 0.0, f_rf - ov))
    _safe_unite(o_in_rf, o_in_fl, "in_flange")
    _add_bolt_holes(o_in_rf, 'Z', C_in, 0.0, K_i, L_i, n_i)
    o_main = o_in_rf

    o_in_neck = CYLINDER(s, R=r_in * 1.15, H=H_IN - C_in + ov, O=0.0) \
        .translate((0.0, 0.0, C_in - ov))
    _safe_unite(o_main, o_in_neck, "in_neck")

    # ---------- 4) 主阀体与出口法兰（+X） ----------
    r_body = max(r_out * 1.35, r_in * 1.5)
    body_h = r_body * 2.0
    o_body = CYLINDER(s, R=r_body, H=body_h, O=0.0) \
        .translate((0.0, 0.0, H_IN - body_h / 2.0))
    _safe_unite(o_main, o_body, "body")

    o_out_fl = CYLINDER(s, R=r_fl_out, H=C_out, O=0.0) \
        .rotateY(90.0).translate((L_OUT - C_out, 0.0, H_IN))
    o_out_rf = CYLINDER(s, R=r_rf_out, H=f_rf + ov, O=0.0) \
        .rotateY(90.0).translate((L_OUT - ov, 0.0, H_IN))
    _safe_unite(o_out_fl, o_out_rf, "out_rf")
    _add_bolt_holes(o_out_fl, 'X', C_out, L_OUT - C_out, K_o, L_o, n_o, c_z=H_IN)
    o_out_neck = CYLINDER(s, R=r_out * 1.12, H=L_OUT - C_out + ov, O=0.0) \
        .rotateY(90.0).translate((-ov, 0.0, H_IN))
    _safe_unite(o_out_fl, o_out_neck, "out_neck")
    _safe_unite(o_main, o_out_fl, "merge_out_flange")

    # ---------- 5) 中法兰 ----------
    z_mf_bot = H_IN + body_h / 2.0 - ov
    mf_t = max(24.0, C_out * 1.25)
    r_mf = r_body * 1.2
    o_mf = CYLINDER(s, R=r_mf, H=mf_t, O=0.0).translate((0.0, 0.0, z_mf_bot))
    _safe_unite(o_main, o_mf, "mid_flange")
    z_mf_top = z_mf_bot + mf_t

    # ---------- 6) 弹簧区尺寸 ----------
    seat_t = max(8.0, r_mf * 0.15)
    plate_t = seat_t
    cap_h = max(60.0, (H_TOP - z_mf_top) * 0.35)
    z_cap_bot = H_TOP - cap_h

    z_seat_top = z_mf_top + seat_t - ov
    z_plate_bot = z_cap_bot - plate_t
    spring_zone = max(50.0, z_plate_bot - z_seat_top)

    r_seat = r_mf * 0.72
    r_plate = r_mf * 0.55
    R_sc = r_mf * 0.35
    r_wire = max(1.5, r_mf * 0.04)

    wire_d = 2.0 * r_wire
    pitch = wire_d * 1.9
    n_coil = int(_m.floor((spring_zone - wire_d) / pitch)) + 1
    n_coil = max(4, min(12, n_coil))
    z_step = ((spring_zone - wire_d) / float(max(1, n_coil - 1))) \
        if n_coil > 1 else 0.0

    n_col = 4
    r_col_pos = r_mf * 0.62
    r_col = r_mf * 0.12
    r_cap = max(r_col_pos + r_col + 5.0, r_mf * 0.55)
    r_stem = max(2.0, r_in * 0.16)

    # ---------- 7) 弹簧罩与开窗 ----------
    r_bon = r_mf * 0.65
    o_bon = CYLINDER(s, R=r_bon, H=spring_zone + seat_t + plate_t, O=0.0) \
        .translate((0.0, 0.0, z_mf_top - ov))
    cut_w = r_bon * 2.0
    cut_l = r_bon * 2.0
    cut_h = spring_zone * 0.8
    o_cut_f = BOX(s, L=cut_l, W=cut_w, H=cut_h) \
        .translate((0.0, -r_bon, z_mf_top + cut_h / 2.0 + 5.0))
    o_cut_b = BOX(s, L=cut_l, W=cut_w, H=cut_h) \
        .translate((0.0, r_bon, z_mf_top + cut_h / 2.0 + 5.0))
    _safe_subtract(o_bon, o_cut_f, "window_front")
    _safe_subtract(o_bon, o_cut_b, "window_back")
    _safe_unite(o_main, o_bon, "bonnet")

    # ---------- 8) 内部弹簧与中心阀杆 ----------
    o_seat = CYLINDER(s, R=r_seat, H=seat_t, O=0.0) \
        .translate((0.0, 0.0, z_mf_top - ov))
    _safe_unite(o_main, o_seat, "spring_seat")

    z_stem_bot = z_mf_top - ov
    z_stem_top = H_TOP - cap_h * 0.35
    o_stem = CYLINDER(s, R=r_stem, H=z_stem_top - z_stem_bot, O=0.0) \
        .translate((0.0, 0.0, z_stem_bot))
    _safe_unite(o_main, o_stem, "stem")

    for i in range(n_coil):
        zc = z_seat_top + r_wire + i * z_step
        o_coil = None
        try:
            o_coil = TORUS(s, R1=R_sc, R2=r_wire).translate((0.0, 0.0, zc))
        except Exception:
            try:
                o_coil = TORUS(s, R1=R_sc, R2=r_wire).translate((0.0, 0.0, zc))
            except Exception:
                pass
        if o_coil:
            _safe_unite(o_main, o_coil, "spring_coil")
    # 安全阀整体设为工业天蓝 (152)
    o_main.setColor(155)

    # ---------- 9) 立柱与压盖 ----------
    col_h = (z_cap_bot + ov) - (z_mf_top - ov)
    for i in range(n_col):
        a = _m.radians(45.0 + i * 90.0)
        xc = r_col_pos * _m.cos(a)
        yc = r_col_pos * _m.sin(a)
        o_col = CYLINDER(s, R=r_col, H=col_h, O=0.0) \
            .translate((xc, yc, z_mf_top - ov))
        _safe_unite(o_main, o_col, "column")

    o_plate = CYLINDER(s, R=r_plate, H=plate_t, O=0.0) \
        .translate((0.0, 0.0, z_plate_bot))
    _safe_unite(o_main, o_plate, "top_plate")

    # ---------- 10) 顶部圆阀帽 ----------
    r_hat = max(r_cap * 1.15, r_mf * 1.10)
    hat_cyl_h = cap_h * 0.65
    hat_dome_h = cap_h * 0.35
    o_hat = CYLINDER(s, R=r_hat, H=hat_cyl_h + ov, O=0.0) \
        .translate((0.0, 0.0, z_cap_bot - ov))
    o_hat_top = CONE(s, R1=r_hat, R2=r_hat * 0.55, H=hat_dome_h + ov, E=0.0) \
        .translate((0.0, 0.0, z_cap_bot + hat_cyl_h - ov))
    _safe_unite(o_hat, o_hat_top, "hat_top")
    o_screw = CYLINDER(s, R=r_hat * 0.15, H=10.0, O=0.0) \
        .translate((0.0, 0.0, z_cap_bot + cap_h - ov))
    _safe_unite(o_hat, o_screw, "hat_screw")
    _safe_unite(o_main, o_hat, "merge_hat")

    # ---------- 11) 球阀式扁钢手柄（帽侧铰链 + 向下垂） ----------
    z_hinge = z_cap_bot + hat_cyl_h * 0.35
    t_flat = max(4.0, r_hat * 0.10)
    w_flat = max(12.0, r_hat * 0.26)
    x_rod = -r_hat
    o_hinge = CYLINDER(s, R=t_flat * 0.9, H=10.0, O=0.0) \
        .rotateY(90.0).translate((x_rod, 0.0, z_hinge))
    _safe_unite(o_main, o_hinge, "handle_hinge")
    z_rod_bot = z_mf_top + 14.0
    L_rod = z_hinge - z_rod_bot
    if L_rod > 10.0:
        o_rod = BOX(s, L=L_rod, W=w_flat, H=t_flat) \
            .rotateX(90.0).translate((x_rod, 0.0, z_rod_bot + L_rod / 2.0))
        _safe_unite(o_main, o_rod, "handle_flat")

    # ---------- 12) 端口与尺寸标注 ----------
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))              # Port 1：入口 -Z
    s.setPoint((L_OUT + f_rf, 0.0, H_IN), (1.0, 0.0, 0.0))     # Port 2：出口 +X
    s.setLinearDimension('H_IN', (0.0, 0.0, 0.0), (0.0, 0.0, H_IN))
    s.setLinearDimension('L_OUT', (0.0, 0.0, H_IN), (L_OUT, 0.0, H_IN))
    s.setLinearDimension('H_TOP', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOP))
