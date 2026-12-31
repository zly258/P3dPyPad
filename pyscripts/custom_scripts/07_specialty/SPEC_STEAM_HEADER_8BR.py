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
    65: (76.1, 185.0, 18.0), 80: (88.9, 200.0, 20.0), 100: (114.3, 220.0, 20.0),
    150: (168.3, 285.0, 22.0), 200: (219.1, 340.0, 24.0), 250: (273.0, 405.0, 26.0),
    300: (323.9, 460.0, 28.0), 400: (406.4, 580.0, 32.0), 450: (457.0, 640.0, 40.0),
    500: (508.0, 715.0, 44.0), 600: (610.0, 840.0, 54.0),
}


def _std_fl(dn_val):
    dn_i = int(round(float(dn_val)))
    if dn_i in _HGT20592_PN16_A:
        od, d_fl, t_fl = _HGT20592_PN16_A[dn_i]
        return od * 0.5, d_fl * 0.5, t_fl
    od = float(dn_val) * 1.05
    return od * 0.5, (od + 115.0) * 0.5, 22.0


@activate(Group="Equipment",
          TooltipShort=u"蒸汽分配集管/分汽缸 (GB/T 150 / ASME B31.1)",
          TooltipLong=u"工业蒸汽分配集管（分汽缸），含主入口法兰、筒体与椭球封头、双鞍座支座、底部疏水排凝口及 4/6/8 路带法兰蒸汽支路",
          LengthUnit="mm",
          Ports="9",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"蒸汽集管主管径、总长、支路数量、支路间距与支路通径")
@param(D_HDR=LENGTH, TooltipShort=u"集管外径", TooltipLong=u"蒸汽分汽缸主筒体外径 (mm)")
@param(L_HDR=LENGTH, TooltipShort=u"集管筒长", TooltipLong=u"主进法兰面至后端封头切线长度 L (mm)", Ask4Dist=True)
@param(N_BRANCH=INT, TooltipShort=u"支路数量", TooltipLong=u"顶部蒸汽出口支路数（4/6/8 路）")
@param(PITCH=LENGTH, TooltipShort=u"支路间距", TooltipLong=u"相邻蒸汽支路中心距 (mm)", Ask4Dist=True)
@param(BR_DN=LENGTH, TooltipShort=u"支路通径", TooltipLong=u"顶部各蒸汽支路公称通径 DN (mm)")
@param(BR_H=LENGTH, TooltipShort=u"支路伸出高", TooltipLong=u"集管中心至支路法兰密封面高度 (mm)")
def SPEC_STEAM_HEADER_8BR(
    s,
    D_HDR=457.0,
    L_HDR=3300.0,
    N_BRANCH=8,
    PITCH=350.0,
    BR_DN=100.0,
    BR_H=460.0,
    ID=u"SPEC_STEAM_HEADER_8BR",
    **kw
):
    u"""蒸汽分配集管/分汽缸 (Port1 主入口在 X=0 朝 -X；Port2~Port(N+1) 顶部支路出口在 Z=BR_H 朝 +Z)。"""
    D_HDR = max(114.0, float(D_HDR))
    R_H = D_HDR * 0.5
    L_HDR = max(800.0, float(L_HDR))
    if float(N_BRANCH) != 8:
        raise ValueError("Port count is fixed for the 8-branch family")
    n_br = 8
    pitch = max(140.0, float(PITCH))
    BR_DN = max(25.0, float(BR_DN))
    r_br, r_br_fl, t_br_fl = _std_fl(BR_DN)
    BR_H = max(R_H + 120.0, float(BR_H))

    # 主入口法兰（依据主筒径近似匹配标准法兰）
    r_mfl = R_H + max(58.0, D_HDR * 0.19)
    t_mfl = max(22.0, min(54.0, D_HDR * 0.09))

    # 若支路总跨度超出筒体可用长度，自动收敛间距保证不悬空
    usable_span = max(L_HDR - t_mfl - R_H * 2.2 - 120.0, 200.0)
    if n_br > 1 and (n_br - 1) * pitch > usable_span:
        pitch = usable_span / float(n_br - 1)

    # 1. 主集管筒体 (X: 0 -> L_HDR) + 前端主进法兰 (X=0) + 后端椭球封头 (+X)
    o_main = CYLINDER(s, R=R_H, H=L_HDR, O=0.0).rotateY(90.0)

    o_mfl = CYLINDER(s, R=r_mfl, H=t_mfl, O=0.0).rotateY(90.0)
    o_main.uniteWith(o_mfl)
    o_mfl.erase()

    o_head = ELLIPSOIDHEAD(s, R=R_H).rotateY(90.0).translate((L_HDR - 2.0, 0.0, 0.0))
    o_main.uniteWith(o_head)
    o_head.erase()

    # 2. 双鞍座支座（底面位于 Z = -(R_H + h_sad)）
    h_sad = max(120.0, min(260.0, D_HDR * 0.45))
    z_bot = -(R_H + h_sad)
    sad_l = max(100.0, D_HDR * 0.32)
    sad_w = max(D_HDR * 0.82, 160.0)
    bp_t = max(14.0, min(26.0, D_HDR * 0.04))
    for xc in (L_HDR * 0.22, L_HDR * 0.78):
        o_bp = CORNERBOX(s, L=sad_l, W=sad_w, H=bp_t).translate((xc - sad_l * 0.5, -sad_w * 0.5, z_bot))
        o_main.uniteWith(o_bp)
        o_bp.erase()
        web_h = max(30.0, (-R_H * 0.35) - (z_bot + bp_t))
        o_web = CORNERBOX(s, L=max(14.0, sad_l * 0.16), W=sad_w * 0.85, H=web_h).translate(
            (xc - max(7.0, sad_l * 0.08), -sad_w * 0.425, z_bot + bp_t - 2.0)
        )
        o_main.uniteWith(o_web)
        o_web.erase()

    # 3. 底部疏水排凝短节（非端口工艺附件）
    r_drn = max(16.0, min(32.0, R_H * 0.16))
    o_drn = CYLINDER(s, R=r_drn, H=h_sad * 0.65 + 20.0, O=0.0).translate((L_HDR * 0.5, 0.0, -R_H - h_sad * 0.65))
    o_main.uniteWith(o_drn)
    o_drn.erase()
    o_drn_fl = CYLINDER(s, R=r_drn * 2.1, H=16.0, O=0.0).translate((L_HDR * 0.5, 0.0, -R_H - h_sad * 0.65))
    o_main.uniteWith(o_drn_fl)
    o_drn_fl.erase()

    # 4. N_BRANCH 路顶部蒸汽支路接管与法兰（顶面精确位于 Z = BR_H）
    x_center = L_HDR * 0.5 + t_mfl * 0.25
    branch_xs = []
    for i in range(n_br):
        bx = x_center - 0.5 * (n_br - 1) * pitch + i * pitch
        branch_xs.append(bx)
        o_bn = CYLINDER(s, R=r_br, H=BR_H - R_H * 0.55, O=0.0).translate((bx, 0.0, R_H * 0.55))
        o_main.uniteWith(o_bn)
        o_bn.erase()
        o_bfl = CYLINDER(s, R=r_br_fl, H=t_br_fl, O=0.0).translate((bx, 0.0, BR_H - t_br_fl))
        o_main.uniteWith(o_bfl)
        o_bfl.erase()

    # 端口：Port1 主入口(-X)；Port2~Port(N+1) 顶部支路出口(+Z)
    o_main.setColor(155)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    for bx in branch_xs:
        s.setPoint((bx, 0.0, BR_H), (0.0, 0.0, 1.0))

    s.setLinearDimension('L_HDR', (0.0, 0.0, 0.0), (L_HDR, 0.0, 0.0))
    if len(branch_xs) >= 2:
        s.setLinearDimension('PITCH', (branch_xs[0], 0.0, BR_H), (branch_xs[1], 0.0, BR_H))
