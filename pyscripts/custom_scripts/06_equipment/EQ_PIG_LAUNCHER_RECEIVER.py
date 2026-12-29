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
    25: (33.7, 115.0, 18.0), 40: (48.3, 150.0, 18.0), 50: (60.3, 165.0, 18.0),
    80: (88.9, 200.0, 20.0), 100: (114.3, 220.0, 20.0), 150: (168.3, 285.0, 22.0),
    200: (219.1, 340.0, 24.0), 250: (273.0, 405.0, 26.0), 300: (323.9, 460.0, 28.0),
    400: (406.4, 580.0, 32.0), 500: (508.0, 715.0, 44.0), 600: (610.0, 840.0, 54.0),
}


def _std_fl(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od * 0.5, d_fl * 0.5, t_fl
    od = float(dn_val) * 1.016
    return od * 0.5, (od + 210.0) * 0.5, 48.0


@activate(Group="Equipment",
          TooltipShort=u"清管器发/收球筒 (ASME B31.4/B31.8 / SY/T 0517)",
          TooltipLong=u"长输管道清管器发/收球筒工程包络模型，含主管接管与大小头变径段、扩径大筒体、快开盲板及铰链臂、双鞍座，以及主管/旁通驱动/放空/排污四法兰接管",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"清管器发/收球筒主管径、大筒径、总长、鞍座高与旁通/放空/排污接口尺寸")
@param(D_PIPE=LENGTH, TooltipShort=u"主管外径", TooltipLong=u"干线主管外径 D (mm)")
@param(D_BARREL=LENGTH, TooltipShort=u"大筒外径", TooltipLong=u"清管器扩径大筒体外径 (mm)")
@param(L_TOTAL=LENGTH, TooltipShort=u"球筒总长", TooltipLong=u"主管法兰面至快开盲板末端总长 L (mm)", Ask4Dist=True)
@param(H_SADDLE=LENGTH, TooltipShort=u"鞍座中心高", TooltipLong=u"鞍座底板底面至大筒中心线高度 H (mm)", Ask4Dist=True)
@param(DN_KICK=LENGTH, TooltipShort=u"旁通/驱动DN", TooltipLong=u"侧向旁通/驱动接管公称通径 DN (mm)")
@param(DN_VENT=LENGTH, TooltipShort=u"放空口DN", TooltipLong=u"顶部放空口公称通径 DN (mm)")
@param(DN_DRAIN=LENGTH, TooltipShort=u"排污口DN", TooltipLong=u"底部排污口公称通径 DN (mm)")
def EQ_PIG_LAUNCHER_RECEIVER(
    s,
    D_PIPE=168.3,
    D_BARREL=219.1,
    L_TOTAL=2400.0,
    H_SADDLE=520.0,
    DN_KICK=50.0,
    DN_VENT=40.0,
    DN_DRAIN=50.0,
    ID=u"EQ_PIG_LAUNCHER_RECEIVER",
    **kw
):
    u"""清管器发/收球筒 (Port1 主管 -X 在 X=0；Port2 旁通/驱动 +Y；Port3 放空 +Z；Port4 排污 -Z；鞍座底面在 Z=-H_SADDLE)。"""
    D_PIPE = max(114.0, float(D_PIPE))
    R_P = D_PIPE * 0.5
    D_BARREL = max(D_PIPE + 40.0, float(D_BARREL))
    R_B = D_BARREL * 0.5
    L_TOTAL = max(1600.0, float(L_TOTAL))
    H_SADDLE = max(R_B + 220.0, float(H_SADDLE))

    l_minor = max(320.0, L_TOTAL * 0.22)
    l_red = max(180.0, min(550.0, (D_BARREL - D_PIPE) * 2.2 + 120.0))
    l_qoc = max(140.0, min(320.0, D_BARREL * 0.24))
    l_barrel = max(600.0, L_TOTAL - l_minor - l_red - l_qoc)

    # 1. 主管段 (X: 0 -> l_minor) + 变径段 (l_minor -> l_minor+l_red) + 扩径大筒体 + 快开盲板 (+X)
    o_main = CYLINDER(s, R=R_P, H=l_minor + 20.0, O=0.0).rotateY(90.0)

    r_pfl = R_P + max(58.0, D_PIPE * 0.17)
    t_pfl = max(22.0, min(60.0, D_PIPE * 0.06))
    o_pfl = CYLINDER(s, R=r_pfl, H=t_pfl, O=0.0).rotateY(90.0)
    o_main.uniteWith(o_pfl)
    o_pfl.erase()

    # 变径大小头
    o_red = CONE(s, R1=R_P, R2=R_B, H=l_red + 16.0).rotateY(90.0).translate((l_minor - 8.0, 0.0, 0.0))
    o_main.uniteWith(o_red)
    o_red.erase()

    x_bar_start = l_minor + l_red
    o_bar = CYLINDER(s, R=R_B, H=l_barrel + 12.0, O=0.0).rotateY(90.0).translate((x_bar_start - 6.0, 0.0, 0.0))
    o_main.uniteWith(o_bar)
    o_bar.erase()

    # 快开盲板锁环、盲板盖与侧向铰链臂 (+X 末端)
    x_qoc = x_bar_start + l_barrel
    r_qoc = R_B + max(38.0, D_BARREL * 0.09)
    o_qring = CYLINDER(s, R=r_qoc, H=l_qoc * 0.55, O=0.0).rotateY(90.0).translate((x_qoc - 6.0, 0.0, 0.0))
    o_main.uniteWith(o_qring)
    o_qring.erase()
    o_qdoor = CYLINDER(s, R=r_qoc * 0.92, H=l_qoc * 0.50, O=0.0).rotateY(90.0).translate(
        (x_qoc + l_qoc * 0.50 - 6.0, 0.0, 0.0)
    )
    o_main.uniteWith(o_qdoor)
    o_qdoor.erase()
    # 快开盲板铰链臂 (-Y 侧)
    o_hinge = CORNERBOX(s, L=l_qoc * 0.9, W=r_qoc * 0.45, H=max(40.0, R_B * 0.22)).translate(
        (x_qoc - 10.0, -r_qoc - r_qoc * 0.25, -max(20.0, R_B * 0.11))
    )
    o_main.uniteWith(o_hinge)
    o_hinge.erase()

    # 2. 双鞍座（分别支承小筒体与大筒体，底面精确位于 Z = -H_SADDLE）
    sad_l = max(140.0, D_BARREL * 0.24)
    sad_w = max(D_BARREL * 0.80, 220.0)
    base_t = max(18.0, min(36.0, D_BARREL * 0.03))
    web_t = max(14.0, min(26.0, D_BARREL * 0.022))
    z_base_top = -H_SADDLE + base_t
    for xc, r_sup in ((l_minor * 0.55, R_P), (x_bar_start + l_barrel * 0.65, R_B)):
        sw = max(r_sup * 1.60, 200.0)
        o_bp = CORNERBOX(s, L=sad_l, W=sw, H=base_t).translate((xc - sad_l * 0.5, -sw * 0.5, -H_SADDLE))
        o_main.uniteWith(o_bp)
        o_bp.erase()
        web_h = max(30.0, (-r_sup * 0.35) - z_base_top)
        o_web = CORNERBOX(s, L=web_t, W=sw * 0.85, H=web_h).translate((xc - web_t * 0.5, -sw * 0.425, z_base_top - 2.0))
        o_main.uniteWith(o_web)
        o_web.erase()

    # 3. Port 2: 侧向旁通/驱动接管 (+Y，位于大筒体近盲板端)
    r_kk, r_kk_fl, t_kk_fl = _std_fl(DN_KICK)
    x_kick = x_bar_start + l_barrel * 0.80
    y_kick_port = R_B + max(180.0, D_BARREL * 0.24)
    o_kk = CYLINDER(s, R=r_kk, H=y_kick_port - R_B * 0.4, O=0.0).rotateX(-90.0).translate((x_kick, R_B * 0.4, 0.0))
    o_main.uniteWith(o_kk)
    o_kk.erase()
    o_kk_fl = CYLINDER(s, R=r_kk_fl, H=t_kk_fl, O=0.0).rotateX(-90.0).translate((x_kick, y_kick_port - t_kk_fl, 0.0))
    o_main.uniteWith(o_kk_fl)
    o_kk_fl.erase()

    # 4. Port 3: 顶部放空接管 (+Z)
    r_vt, r_vt_fl, t_vt_fl = _std_fl(DN_VENT)
    x_vent = x_bar_start + l_barrel * 0.35
    z_vent_port = R_B + max(160.0, D_BARREL * 0.22)
    o_vt = CYLINDER(s, R=r_vt, H=z_vent_port - R_B * 0.4, O=0.0).translate((x_vent, 0.0, R_B * 0.4))
    o_main.uniteWith(o_vt)
    o_vt.erase()
    o_vt_fl = CYLINDER(s, R=r_vt_fl, H=t_vt_fl, O=0.0).translate((x_vent, 0.0, z_vent_port - t_vt_fl))
    o_main.uniteWith(o_vt_fl)
    o_vt_fl.erase()

    # 5. Port 4: 底部排污接管 (-Z，位于大筒体前下部，避开鞍座)
    r_dr, r_dr_fl, t_dr_fl = _std_fl(DN_DRAIN)
    x_drain = x_bar_start + l_barrel * 0.25
    z_drain_port = -(R_B + max(140.0, min(H_SADDLE - R_B - 40.0, D_BARREL * 0.20)))
    o_dr = CYLINDER(s, R=r_dr, H=(-z_drain_port) - R_B * 0.4, O=0.0).translate((x_drain, 0.0, z_drain_port))
    o_main.uniteWith(o_dr)
    o_dr.erase()
    o_dr_fl = CYLINDER(s, R=r_dr_fl, H=t_dr_fl, O=0.0).translate((x_drain, 0.0, z_drain_port))
    o_main.uniteWith(o_dr_fl)
    o_dr_fl.erase()

    # 4 个法兰端口：主管(-X)、旁通/驱动(+Y)、放空(+Z)、排污(-Z)
    o_main.setColor(155)

    # v3 refinement: pig barrel flange collars & closure ring
    _v3_br = D_BARREL * 0.5
    _v3_bcol = CYLINDER(s, R=_v3_br * 1.18, H=max(24.0, D_BARREL * 0.11), O=_v3_br * 0.99).rotateY(90.0).translate((L_TOTAL * 0.35, 0.0, 0.0))
    _v3_bcol2 = CYLINDER(s, R=_v3_br * 1.22, H=max(28.0, D_BARREL * 0.12), O=_v3_br * 0.99).rotateY(90.0).translate((L_TOTAL * 0.85, 0.0, 0.0))
    _v3_bcol.uniteWith(_v3_bcol2); _v3_bcol2.erase()
    _v3_bcol.setColor(253)

    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((x_kick, y_kick_port, 0.0), (0.0, 1.0, 0.0))
    s.setPoint((x_vent, 0.0, z_vent_port), (0.0, 0.0, 1.0))
    s.setPoint((x_drain, 0.0, z_drain_port), (0.0, 0.0, -1.0))

    s.setLinearDimension('L_TOTAL', (0.0, 0.0, 0.0), (L_TOTAL, 0.0, 0.0))
    s.setLinearDimension('H_SADDLE', (x_bar_start, 0.0, -H_SADDLE), (x_bar_start, 0.0, 0.0))
