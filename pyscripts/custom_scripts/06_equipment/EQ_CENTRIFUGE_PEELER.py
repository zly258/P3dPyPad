# -*- coding: utf-8 -*-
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

_HGT20592_PN16_A = {
    40: (48.3, 150.0, 18.0), 50: (60.3, 165.0, 18.0), 65: (76.1, 185.0, 18.0),
    80: (88.9, 200.0, 20.0), 100: (114.3, 220.0, 20.0), 125: (139.7, 250.0, 22.0),
    150: (168.3, 285.0, 22.0), 200: (219.1, 340.0, 24.0), 250: (273.0, 405.0, 26.0),
    300: (323.9, 460.0, 28.0), 350: (355.6, 520.0, 30.0), 400: (406.4, 580.0, 32.0),
}


def _std_fl(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od * 0.5, d_fl * 0.5, t_fl
    od = float(dn_val) * 1.05
    return od * 0.5, (od + 110.0) * 0.5, 24.0


@activate(Group="Equipment",
          TooltipShort=u"卧式刮刀卸料离心机 (JB/T 10769)",
          TooltipLong=u"卧式全自动刮刀卸料过滤离心机工程包络模型，含减振公共底座、卧式转鼓机壳、前开门盖与进料口、侧向滤液出口、前下斜槽滤饼排料口、后轴承箱及驱动电机（3 × FL 端口）",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"卧式刮刀离心机转鼓直径、机座外形与进料/滤液/滤饼接口尺寸")
@param(D_DRUM=LENGTH, TooltipShort=u"转鼓直径", TooltipLong=u"卧式转鼓公称直径 D (mm)")
@param(L_TOTAL=LENGTH, TooltipShort=u"整机总长", TooltipLong=u"公共底座沿 X 方向总长度 L (mm)", Ask4Dist=True)
@param(W_BASE=LENGTH, TooltipShort=u"底座宽度", TooltipLong=u"减振公共底座沿 Y 方向宽度 W (mm)", Ask4Dist=True)
@param(H_AXIS=LENGTH, TooltipShort=u"主轴中心高", TooltipLong=u"底座底面 Z=0 至转鼓主轴中心线高度 H (mm)", Ask4Dist=True)
@param(DN_FEED=LENGTH, TooltipShort=u"进料口DN", TooltipLong=u"前门盖进料法兰公称通径 DN (mm)")
@param(DN_FILT=LENGTH, TooltipShort=u"滤液口DN", TooltipLong=u"侧向滤液/清液出口法兰公称通径 DN (mm)")
@param(DN_CAKE=LENGTH, TooltipShort=u"滤饼口DN", TooltipLong=u"滤饼/固相排料口公称通径 DN (mm)")
def EQ_CENTRIFUGE_PEELER(
    s,
    D_DRUM=600.0,
    L_TOTAL=1850.0,
    W_BASE=1050.0,
    H_AXIS=780.0,
    DN_FEED=50.0,
    DN_FILT=80.0,
    DN_CAKE=200.0,
    ID=u"EQ_CENTRIFUGE_PEELER",
    **kw
):
    u"""卧式刮刀卸料离心机 (底座底面在 Z=0；Port1 进料 -X，Port2 滤液/清液 +Y，Port3 滤饼/固相排料 -Z)。"""
    D_DRUM = max(400.0, float(D_DRUM))
    R_CASE = D_DRUM * 0.58
    L_TOTAL = max(1400.0, float(L_TOTAL))
    W_BASE = max(D_DRUM * 1.45, float(W_BASE))
    H_AXIS = max(R_CASE + 240.0, float(H_AXIS))

    t_base = max(90.0, min(180.0, D_DRUM * 0.14))
    l_case = max(420.0, D_DRUM * 0.68)
    x_case_front = -L_TOTAL * 0.42
    x_case_back = x_case_front + l_case

    # 1. 公共减振机座（后端主底座 + 前端双侧纵梁，前下方留出滤饼出料斜槽空间）
    l_rear_base = L_TOTAL * 0.64
    o_main = CORNERBOX(s, L=l_rear_base, W=W_BASE, H=t_base).translate(
        (L_TOTAL * 0.5 - l_rear_base, -W_BASE * 0.5, 0.0)
    )
    beam_w = max(140.0, W_BASE * 0.22)
    l_front_beam = L_TOTAL - l_rear_base + 80.0
    for sy in (-1.0, 1.0):
        o_fb = CORNERBOX(s, L=l_front_beam, W=beam_w, H=t_base).translate(
            (-L_TOTAL * 0.5, sy * (W_BASE * 0.5 - beam_w * 0.5) - beam_w * 0.5, 0.0)
        )
        o_main.uniteWith(o_fb)
        o_fb.erase()

    # 2. 卧式转鼓外机壳 + 前门法兰盖 + 机壳支座立腿
    o_case = CYLINDER(s, R=R_CASE, H=l_case, O=0.0).rotateY(90.0).translate((x_case_front, 0.0, H_AXIS))
    o_main.uniteWith(o_case)
    o_case.erase()

    t_door = max(55.0, D_DRUM * 0.075)
    o_door = CYLINDER(s, R=R_CASE * 1.06, H=t_door, O=0.0).rotateY(90.0).translate(
        (x_case_front - t_door + 6.0, 0.0, H_AXIS)
    )
    o_main.uniteWith(o_door)
    o_door.erase()

    # 机壳两侧支座脚连接至底座纵梁
    for sy in (-1.0, 1.0):
        o_leg = CORNERBOX(s, L=l_case * 0.85, W=beam_w * 0.9, H=H_AXIS - t_base * 0.5).translate(
            (x_case_front + l_case * 0.08, sy * (W_BASE * 0.5 - beam_w * 0.55) - beam_w * 0.45, t_base * 0.5)
        )
        o_main.uniteWith(o_leg)
        o_leg.erase()

    # 3. 后端主轴轴承箱 + 驱动电机与皮带轮罩 (+X)
    l_brg = max(320.0, (L_TOTAL * 0.5 - x_case_back) * 0.62)
    w_brg = max(260.0, D_DRUM * 0.42)
    o_brg = CORNERBOX(s, L=l_brg + 40.0, W=w_brg, H=H_AXIS + w_brg * 0.45 - t_base * 0.5).translate(
        (x_case_back - 30.0, -w_brg * 0.5, t_base * 0.5)
    )
    o_main.uniteWith(o_brg)
    o_brg.erase()

    # 后端皮带护罩
    x_guard = x_case_back + l_brg - 10.0
    l_guard = max(140.0, L_TOTAL * 0.5 - x_guard - 40.0)
    o_guard = CORNERBOX(s, L=l_guard, W=W_BASE * 0.68, H=H_AXIS * 0.88).translate(
        (x_guard, -W_BASE * 0.34, t_base * 0.6)
    )
    o_main.uniteWith(o_guard)
    o_guard.erase()

    # 侧置主驱动电机 (-Y 侧)
    r_mot = max(130.0, min(320.0, D_DRUM * 0.20))
    l_mot = max(360.0, l_brg * 0.88)
    y_mot = -(w_brg * 0.5 + r_mot + 45.0)
    o_mbase = CORNERBOX(s, L=l_mot, W=r_mot * 1.5, H=H_AXIS * 0.55).translate(
        (x_case_back + 20.0, y_mot - r_mot * 0.75, t_base * 0.5)
    )
    o_main.uniteWith(o_mbase)
    o_mbase.erase()
    o_mot = CYLINDER(s, R=r_mot, H=l_mot + 40.0, O=0.0).rotateY(90.0).translate(
        (x_case_back + 10.0, y_mot, t_base * 0.5 + H_AXIS * 0.55)
    )
    o_main.uniteWith(o_mot)
    o_mot.erase()

    # 4. Port 1: 前端进料法兰 (-X)
    r_fd, r_fd_fl, t_fd_fl = _std_fl(DN_FEED)
    ext_fd = max(160.0, D_DRUM * 0.22)
    x_feed_port = x_case_front - t_door + 6.0 - ext_fd
    z_feed = H_AXIS + R_CASE * 0.22
    o_fd = CYLINDER(s, R=r_fd, H=ext_fd + 30.0, O=0.0).rotateY(90.0).translate((x_feed_port, 0.0, z_feed))
    o_main.uniteWith(o_fd)
    o_fd.erase()
    o_fd_fl = CYLINDER(s, R=r_fd_fl, H=t_fd_fl, O=0.0).rotateY(90.0).translate((x_feed_port, 0.0, z_feed))
    o_main.uniteWith(o_fd_fl)
    o_fd_fl.erase()

    # 5. Port 2: 侧向滤液/清液出口法兰 (+Y)
    r_fi, r_fi_fl, t_fi_fl = _std_fl(DN_FILT)
    y_filt_port = R_CASE + max(180.0, D_DRUM * 0.24)
    x_filt = x_case_front + l_case * 0.55
    z_filt = H_AXIS - R_CASE * 0.35
    o_fi = CYLINDER(s, R=r_fi, H=y_filt_port - R_CASE * 0.4, O=0.0).rotateX(-90.0).translate(
        (x_filt, R_CASE * 0.4, z_filt)
    )
    o_main.uniteWith(o_fi)
    o_fi.erase()
    o_fi_fl = CYLINDER(s, R=r_fi_fl, H=t_fi_fl, O=0.0).rotateX(-90.0).translate(
        (x_filt, y_filt_port - t_fi_fl, z_filt)
    )
    o_main.uniteWith(o_fi_fl)
    o_fi_fl.erase()

    # 6. Port 3: 底部滤饼/固相排料口 (-Z，位于前门下方净空区，法兰面精确在 Z = z_cake_port)
    r_ck, r_ck_fl, t_ck_fl = _std_fl(DN_CAKE)
    x_cake = x_case_front + l_case * 0.32
    z_cake_port = max(80.0, t_base * 0.75)
    o_ck = CYLINDER(s, R=r_ck, H=H_AXIS - R_CASE * 0.4 - z_cake_port, O=0.0).translate((x_cake, 0.0, z_cake_port))
    o_main.uniteWith(o_ck)
    o_ck.erase()
    o_ck_fl = CYLINDER(s, R=r_ck_fl, H=t_ck_fl, O=0.0).translate((x_cake, 0.0, z_cake_port))
    o_main.uniteWith(o_ck_fl)
    o_ck_fl.erase()

    # 3 个法兰端口：进料(-X)、滤液(+Y)、滤饼(-Z)
    o_main.setColor(155)
    s.setPoint((x_feed_port, 0.0, z_feed), (-1.0, 0.0, 0.0))
    s.setPoint((x_filt, y_filt_port, z_filt), (0.0, 1.0, 0.0))
    s.setPoint((x_cake, 0.0, z_cake_port), (0.0, 0.0, -1.0))

    s.setLinearDimension('L_TOTAL', (-L_TOTAL * 0.5, 0.0, 0.0), (L_TOTAL * 0.5, 0.0, 0.0))
    s.setLinearDimension('W_BASE', (0.0, -W_BASE * 0.5, 0.0), (0.0, W_BASE * 0.5, 0.0))
    s.setLinearDimension('H_AXIS', (0.0, 0.0, 0.0), (0.0, 0.0, H_AXIS))
