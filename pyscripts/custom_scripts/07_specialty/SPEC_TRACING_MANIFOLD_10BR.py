# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except Exception:
    pass

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(
    Group="Valve",
    TooltipShort=u"伴热分配站/集管",
    TooltipLong=u"蒸汽/热水伴热分配站（集管），含主进气法兰、排凝底堵、挂墙支架与4~12路带隔离阀伴热支路，参考伴热设计规定与SH/T 3040（待核实）",
    LengthUnit="mm",
    Ports="11",
)
@group("MainDimensions", TooltipLong=u"伴热分配站/集管主要几何参数")
@param(D=LENGTH, TooltipShort=u"集管外径", TooltipLong=u"分配站主集管外径(mm)")
@param(L=LENGTH, Ask4Dist=True, TooltipShort=u"集管总长", TooltipLong=u"主进法兰面至末端封头总长(mm)")
@param(FLG_D=LENGTH, TooltipShort=u"主法兰外径", TooltipLong=u"主入口法兰外径(mm)")
@param(FLG_T=LENGTH, TooltipShort=u"主法兰厚度", TooltipLong=u"主入口法兰厚度(mm)")
@param(N_BRANCH=INT, TooltipShort=u"支路数量", TooltipLong=u"伴热支路数(4/6/8/10/12路)")
@param(PITCH=LENGTH, TooltipShort=u"支路间距", TooltipLong=u"相邻伴热支路中心距(mm)")
@param(BR_D=LENGTH, TooltipShort=u"支路管径", TooltipLong=u"伴热支路接管外径(mm)")
@param(BR_H=LENGTH, TooltipShort=u"支路高度", TooltipLong=u"主集管顶面至支路出口端面高度(mm)")
def SPEC_TRACING_MANIFOLD_10BR(
    s,
    D=88.9,
    L=1280.0,
    FLG_D=200.0,
    FLG_T=22.0,
    N_BRANCH=10,
    PITCH=105.0,
    BR_D=26.9,
    BR_H=160.0,
    ID="SPEC_TRACING_MANIFOLD_10BR",
    **kw
):
    r_hdr = max(D * 0.5, 20.0)
    l_tot = max(L, 360.0)
    r_flg = max(FLG_D * 0.5, r_hdr + 20.0)
    t_flg = max(FLG_T, 14.0)
    if float(N_BRANCH) != 10:
        raise ValueError("Port count is fixed for the 10-branch family")
    n_br = 10
    pitch = max(PITCH, 65.0)
    r_br = max(BR_D * 0.5, 8.0)
    h_br = max(BR_H, 80.0)

    # 若支路总跨度超出集管长度，自动压缩间距避免悬空
    usable_span = max(l_tot - t_flg - r_hdr * 2.4, 80.0)
    if n_br > 1 and (n_br - 1) * pitch > usable_span:
        pitch = usable_span / float(n_br - 1)

    # 1. 主集管筒体（沿 X 轴 -L/2 ~ +L/2）
    body = CYLINDER(s, R=r_hdr, H=l_tot, O=0.0).rotateY(90.0).translate((-l_tot * 0.5, 0.0, 0.0))

    # 2. 左侧主进法兰（-L/2 端面）
    flg = CYLINDER(s, R=r_flg, H=t_flg, O=0.0).rotateY(90.0).translate((-l_tot * 0.5, 0.0, 0.0))
    body.uniteWith(flg)
    flg.erase()

    # 3. 右侧末端加厚封头圈 + 底部排凝/疏水短节与丝堵
    cap_ring = CYLINDER(s, R=r_hdr * 1.12, H=18.0, O=0.0).rotateY(90.0).translate((l_tot * 0.5 - 18.0, 0.0, 0.0))
    body.uniteWith(cap_ring)
    cap_ring.erase()

    drain_x = l_tot * 0.5 - max(55.0, r_hdr * 1.1)
    drain_stub = CYLINDER(s, R=r_br * 1.05, H=44.0, O=0.0).translate((drain_x, 0.0, -r_hdr - 34.0))
    body.uniteWith(drain_stub)
    drain_stub.erase()
    drain_plug = CYLINDER(s, R=r_br * 1.38, H=14.0, O=0.0).translate((drain_x, 0.0, -r_hdr - 44.0))
    body.uniteWith(drain_plug)
    drain_plug.erase()

    # 4. 背面(-Y)双挂墙安装支架
    brk_off = min(l_tot * 0.5 - 75.0, max((n_br - 1) * pitch * 0.5 + 35.0, l_tot * 0.32))
    for bx in (-brk_off, brk_off):
        clamp = CYLINDER(s, R=r_hdr + 8.0, H=28.0, O=0.0).rotateY(90.0).translate((bx - 14.0, 0.0, 0.0))
        body.uniteWith(clamp)
        clamp.erase()
        arm = BOX(s, L=24.0, W=r_hdr + 46.0, H=28.0).translate((bx, -(r_hdr + 46.0) * 0.5, 0.0))
        body.uniteWith(arm)
        arm.erase()
        plate = BOX(s, L=72.0, W=12.0, H=90.0).translate((bx, -(r_hdr + 46.0), 0.0))
        body.uniteWith(plate)
        plate.erase()

    # 5. N_BRANCH 路伴热支路（短节 + 锻钢隔离阀 + T形手柄 + 顶部出口套筒）
    z_out = r_hdr + h_br
    x_center = t_flg * 0.35
    for i in range(n_br):
        bx = x_center - 0.5 * (n_br - 1) * pitch + i * pitch

        # 支路主管
        stub = CYLINDER(s, R=r_br, H=h_br + 10.0, O=0.0).translate((bx, 0.0, r_hdr - 10.0))
        body.uniteWith(stub)
        stub.erase()

        # 支路隔离阀阀体与阀盖
        z_val = r_hdr + h_br * 0.48
        v_body = CYLINDER(s, R=r_br * 1.68, H=h_br * 0.34, O=0.0).translate((bx, 0.0, z_val - h_br * 0.17))
        body.uniteWith(v_body)
        v_body.erase()

        # 隔离阀侧向阀杆与手柄（沿 +Y 方向，避免相邻支路干涉）
        v_stem = CYLINDER(s, R=5.5, H=r_br * 1.68 + 34.0, O=0.0).rotateX(-90.0).translate((bx, 0.0, z_val))
        body.uniteWith(v_stem)
        v_stem.erase()
        v_hdl = CYLINDER(s, R=4.5, H=48.0, O=0.0).rotateY(90.0).translate(
            (bx - 24.0, r_br * 1.68 + 30.0, z_val)
        )
        body.uniteWith(v_hdl)
        v_hdl.erase()

        # 顶部出口接口套筒（顶面精确位于 Z = z_out）
        boss = CYLINDER(s, R=r_br * 1.32, H=18.0, O=0.0).translate((bx, 0.0, z_out - 18.0))
        body.uniteWith(boss)
        boss.erase()

    # 端口：Port1 左侧主进法兰(-X)；Port2~Port(N+1) 各支路顶部出口(+Z)
    s.setPoint((-l_tot * 0.5, 0.0, 0.0), (-1.0, 0.0, 0.0))
    for i in range(n_br):
        bx = x_center - 0.5 * (n_br - 1) * pitch + i * pitch
        s.setPoint((bx, 0.0, z_out), (0.0, 0.0, 1.0))

    s.setLinearDimension("L", (-l_tot * 0.5, 0.0, 0.0), (l_tot * 0.5, 0.0, 0.0))
