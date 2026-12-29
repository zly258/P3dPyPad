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
    300: (323.9, 460.0, 28.0),
}


def _std_fl(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od * 0.5, d_fl * 0.5, t_fl
    od = float(dn_val) * 1.05
    return od * 0.5, (od + 110.0) * 0.5, 22.0


@activate(Group="Equipment",
          TooltipShort=u"转鼓真空过滤机 (HG/T 3132)",
          TooltipLong=u"卧式转鼓真空过滤机工程包络模型，含四支腿机架、下部浆料槽与进料口、水平旋转过滤转鼓、端面分配阀头与真空滤液口、刮刀卸料滑槽滤饼口及驱动减速箱（3 × FL 端口）",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"转鼓真空过滤机转鼓直径、转鼓长度、中心高与进料/滤液/滤饼接口尺寸")
@param(D_DRUM=LENGTH, TooltipShort=u"转鼓直径", TooltipLong=u"水平真空过滤转鼓外径 D (mm)")
@param(L_DRUM=LENGTH, TooltipShort=u"转鼓长度", TooltipLong=u"过滤转鼓有效长度 L (mm)", Ask4Dist=True)
@param(H_AXIS=LENGTH, TooltipShort=u"主轴中心高", TooltipLong=u"机架底面 Z=0 至转鼓中心线高度 H (mm)", Ask4Dist=True)
@param(DN_FEED=LENGTH, TooltipShort=u"浆料进料DN", TooltipLong=u"料槽浆料进料法兰公称通径 DN (mm)")
@param(DN_FILT=LENGTH, TooltipShort=u"滤液出口DN", TooltipLong=u"分配阀头真空滤液出口法兰公称通径 DN (mm)")
@param(DN_CAKE=LENGTH, TooltipShort=u"滤饼出口DN", TooltipLong=u"刮刀侧滤饼排料口等效法兰公称通径 DN (mm)")
def EQ_FILTER_ROTARY_DRUM(
    s,
    D_DRUM=1000.0,
    L_DRUM=650.0,
    H_AXIS=1050.0,
    DN_FEED=50.0,
    DN_FILT=65.0,
    DN_CAKE=150.0,
    ID=u"EQ_FILTER_ROTARY_DRUM",
    **kw
):
    u"""转鼓真空过滤机 (支腿底面在 Z=0；Port1 进料 -Y，Port2 滤液 +X，Port3 滤饼 +Y)。"""
    D_DRUM = max(700.0, float(D_DRUM))
    R_D = D_DRUM * 0.5
    L_DRUM = max(500.0, float(L_DRUM))
    H_AXIS = max(R_D + 420.0, float(H_AXIS))

    # 1. 下部浆料槽（包络转鼓下半部）与支撑机架
    l_trough = L_DRUM + max(240.0, D_DRUM * 0.18)
    w_trough = D_DRUM + max(260.0, D_DRUM * 0.22)
    h_trough = R_D * 0.92 + max(120.0, D_DRUM * 0.10)
    z_trough_bot = H_AXIS - h_trough + R_D * 0.12

    o_main = CORNERBOX(s, L=l_trough, W=w_trough, H=h_trough).translate(
        (-l_trough * 0.5, -w_trough * 0.5, z_trough_bot)
    )

    # 四角支撑立腿至 Z=0 + 底板
    leg_w = max(90.0, min(200.0, D_DRUM * 0.08))
    bp_w = leg_w * 1.7
    bp_t = max(18.0, min(32.0, leg_w * 0.18))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx = sx * (l_trough * 0.5 - leg_w * 0.5)
            ly = sy * (w_trough * 0.5 - leg_w * 0.5)
            o_leg = CORNERBOX(s, L=leg_w, W=leg_w, H=z_trough_bot + 60.0).translate(
                (lx - leg_w * 0.5, ly - leg_w * 0.5, 0.0)
            )
            o_main.uniteWith(o_leg)
            o_leg.erase()
            o_bp = CORNERBOX(s, L=bp_w, W=bp_w, H=bp_t).translate((lx - bp_w * 0.5, ly - bp_w * 0.5, 0.0))
            o_main.uniteWith(o_bp)
            o_bp.erase()

    # 2. 水平旋转过滤转鼓主体 + 两侧轴承座
    o_drum = CYLINDER(s, R=R_D, H=L_DRUM, O=0.0).rotateY(90.0).translate((-L_DRUM * 0.5, 0.0, H_AXIS))
    o_main.uniteWith(o_drum)
    o_drum.erase()

    # 转鼓中心主轴贯通两侧轴承座
    r_sh = max(55.0, min(160.0, R_D * 0.12))
    l_drive = max(320.0, D_DRUM * 0.28)
    l_valve = max(280.0, D_DRUM * 0.24)
    o_sh = CYLINDER(s, R=r_sh, H=l_trough + l_drive + l_valve, O=0.0).rotateY(90.0).translate(
        (-l_trough * 0.5 - l_drive, 0.0, H_AXIS)
    )
    o_main.uniteWith(o_sh)
    o_sh.erase()

    # 左侧 (-X) 驱动减速箱与电机托架
    o_drv = CORNERBOX(s, L=l_drive, W=max(260.0, D_DRUM * 0.30), H=max(280.0, D_DRUM * 0.32)).translate(
        (-l_trough * 0.5 - l_drive + 20.0, -max(130.0, D_DRUM * 0.15), H_AXIS - max(140.0, D_DRUM * 0.16))
    )
    o_main.uniteWith(o_drv)
    o_drv.erase()

    # 右侧 (+X) 真空分配阀头总成
    r_vh = max(140.0, min(360.0, R_D * 0.26))
    x_vh_start = l_trough * 0.5 - 10.0
    o_vh = CYLINDER(s, R=r_vh, H=l_valve, O=0.0).rotateY(90.0).translate((x_vh_start, 0.0, H_AXIS))
    o_main.uniteWith(o_vh)
    o_vh.erase()

    # 3. Port 1: 料槽进料口 (-Y)
    r_fd, r_fd_fl, t_fd_fl = _std_fl(DN_FEED)
    ext_fd = max(160.0, D_DRUM * 0.14)
    y_feed_port = -w_trough * 0.5 - ext_fd
    z_feed = z_trough_bot + h_trough * 0.45
    o_fd = CYLINDER(s, R=r_fd, H=ext_fd + 40.0, O=0.0).rotateX(-90.0).translate((0.0, y_feed_port, z_feed))
    o_main.uniteWith(o_fd)
    o_fd.erase()
    o_fd_fl = CYLINDER(s, R=r_fd_fl, H=t_fd_fl, O=0.0).rotateX(-90.0).translate((0.0, y_feed_port, z_feed))
    o_main.uniteWith(o_fd_fl)
    o_fd_fl.erase()

    # 4. Port 2: 分配阀头真空滤液出口 (+X)
    r_fi, r_fi_fl, t_fi_fl = _std_fl(DN_FILT)
    ext_fi = max(160.0, D_DRUM * 0.14)
    x_filt_port = x_vh_start + l_valve + ext_fi
    o_fi = CYLINDER(s, R=r_fi, H=ext_fi + 30.0, O=0.0).rotateY(90.0).translate(
        (x_vh_start + l_valve - 30.0, 0.0, H_AXIS)
    )
    o_main.uniteWith(o_fi)
    o_fi.erase()
    o_fi_fl = CYLINDER(s, R=r_fi_fl, H=t_fi_fl, O=0.0).rotateY(90.0).translate((x_filt_port - t_fi_fl, 0.0, H_AXIS))
    o_main.uniteWith(o_fi_fl)
    o_fi_fl.erase()

    # 5. Port 3: 刮刀卸料滑槽与滤饼出口法兰 (+Y)
    r_ck, r_ck_fl, t_ck_fl = _std_fl(DN_CAKE)
    w_chute = max(200.0, D_DRUM * 0.18)
    z_cake = z_trough_bot + h_trough * 0.68
    o_chute = CORNERBOX(s, L=L_DRUM * 0.85, W=w_chute + 40.0, H=max(110.0, D_DRUM * 0.10)).translate(
        (-L_DRUM * 0.425, w_trough * 0.5 - 40.0, z_cake - max(55.0, D_DRUM * 0.05))
    )
    o_main.uniteWith(o_chute)
    o_chute.erase()

    y_cake_port = w_trough * 0.5 + w_chute + max(100.0, D_DRUM * 0.08)
    o_ck = CYLINDER(s, R=r_ck, H=y_cake_port - (w_trough * 0.5 - 20.0), O=0.0).rotateX(-90.0).translate(
        (0.0, w_trough * 0.5 - 20.0, z_cake)
    )
    o_main.uniteWith(o_ck)
    o_ck.erase()
    o_ck_fl = CYLINDER(s, R=r_ck_fl, H=t_ck_fl, O=0.0).rotateX(-90.0).translate((0.0, y_cake_port - t_ck_fl, z_cake))
    o_main.uniteWith(o_ck_fl)
    o_ck_fl.erase()

    # 3 个法兰端口：进料(-Y)、滤液(+X)、滤饼(+Y)
    o_main.setColor(155)
    s.setPoint((0.0, y_feed_port, z_feed), (0.0, -1.0, 0.0))
    s.setPoint((x_filt_port, 0.0, H_AXIS), (1.0, 0.0, 0.0))
    s.setPoint((0.0, y_cake_port, z_cake), (0.0, 1.0, 0.0))

    s.setLinearDimension('L_DRUM', (-L_DRUM * 0.5, 0.0, H_AXIS), (L_DRUM * 0.5, 0.0, H_AXIS))
    s.setLinearDimension('H_AXIS', (0.0, 0.0, 0.0), (0.0, 0.0, H_AXIS))
