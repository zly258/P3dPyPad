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
from varmain.custom import *

@activate(Group="Valve", TooltipShort=u"上海佑利法兰隔膜阀", TooltipLong=u"上海佑利G41X-16S法兰式工业隔膜阀(PN16, CPVC/UPVC)", LengthUnit="mm", Ports="2", FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(DN_OD=LENGTH, TooltipShort=u"匹配管外径dn", TooltipLong=u"公称管外径dn(mm)")
@param(A=LENGTH, TooltipShort=u"手轮直径A", TooltipLong=u"操作手轮外径A(mm)")
@param(B=LENGTH, TooltipShort=u"阀体宽度B", TooltipLong=u"隔膜阀体中心宽度B(mm)")
@param(C=LENGTH, TooltipShort=u"螺栓节圆C", TooltipLong=u"法兰螺栓孔节圆直径C(mm)")
@param(D=LENGTH, TooltipShort=u"法兰外径D", TooltipLong=u"端面法兰外径D(mm)")
@param(T=LENGTH, TooltipShort=u"法兰厚度T", TooltipLong=u"端面法兰厚度T(mm)")
@param(L=LENGTH, TooltipShort=u"结构长度L", TooltipLong=u"隔膜阀法兰面距L(mm)")
@param(H=LENGTH, TooltipShort=u"总高H", TooltipLong=u"管道中心至手轮顶总高H(mm)")
def YOULI_VALVE_DIAPH_G41X_16S(s, DN_OD=20.0, A=75.0, B=75.0, C=65.0, D=95.0, T=16.0, L=130.0, H=125.0, **kw):
    DN_OD = max(float(DN_OD), 15.0)
    A = max(float(A), 50.0)
    B = max(float(B), 40.0)
    C = max(float(C), DN_OD + 20.0)
    D = max(float(D), C + 16.0)
    T = min(max(float(T), 10.0), L * 0.25)
    L = max(float(L), 90.0)
    H = max(float(H), D * 0.9)
    r_fl = D / 2.0
    r_bc = C / 2.0
    r_pipe = max(DN_OD / 2.0 + 4.0, 12.0)
    r_bore = max(DN_OD / 2.0 - 2.0, 4.0)
    r_hw = A / 2.0
    dh = max(min((D - C) * 0.42, 22.0), 12.0)
    n_bolts = 4 if DN_OD <= 75.0 else 8
    # Two bolt-holed end flanges
    o0 = CYLINDER(s, R=r_fl, H=T, O=0.0).rotateY(90.0)
    f2 = CYLINDER(s, R=r_fl, H=T, O=0.0).rotateY(90.0).translate((L - T, 0.0, 0.0))
    o0.uniteWith(f2)
    f2.erase()
    for i in range(n_bolts):
        ang = math.radians(360.0 * i / n_bolts + 45.0)
        by, bz = r_bc * math.cos(ang), r_bc * math.sin(ang)
        for bx in [-1.0, L - T - 1.0]:
            bh = CYLINDER(s, R=dh / 2.0, H=T + 2.0, O=0.0).rotateY(90.0).translate((bx, by, bz))
            o0.subtractFrom(bh)
            bh.erase()
    # Cylindrical flow barrel connecting flanges
    barrel = CYLINDER(s, R=r_pipe, H=L - T, O=0.0).rotateY(90.0).translate((T * 0.5, 0.0, 0.0))
    o0.uniteWith(barrel)
    barrel.erase()
    # Central weir body + 4-bolt square diaphragm clamping flange
    mid_x = L / 2.0
    fl_w = min(B, L - 2.0 * T - 6.0)
    fl_z = r_pipe * 0.85
    fl_t = max(min(H * 0.10, 14.0), 7.0)
    weir = CYLINDER(s, R=fl_w * 0.44, H=fl_z + r_pipe * 0.7, O=0.0).translate((mid_x, 0.0, -r_pipe * 0.7))
    o0.uniteWith(weir)
    weir.erase()
    clamp = BOX(s, L=fl_w, W=fl_t, H=fl_w).translate((mid_x, 0.0, fl_z))
    o0.uniteWith(clamp)
    clamp.erase()
    # 4 corner bolt bosses on diaphragm flange
    b_off = fl_w * 0.36
    b_r = max(fl_w * 0.075, 3.0)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bb = CYLINDER(s, R=b_r, H=fl_t + 5.0, O=0.0).translate((mid_x + sx * b_off, sy * b_off, fl_z - fl_t * 0.5 - 2.0))
            o0.uniteWith(bb)
            bb.erase()
    # Conical/domed upper bonnet + rising indicator column
    bon_h = max((H - fl_z - fl_t) * 0.48, 16.0)
    bon = CONE(s, R1=fl_w * 0.42, R2=max(r_hw * 0.24, 10.0), H=bon_h).translate((mid_x, 0.0, fl_z + fl_t * 0.45))
    o0.uniteWith(bon)
    bon.erase()
    stem_r = max(r_hw * 0.16, 6.0)
    hw_z = H - max(r_hw * 0.14, 6.0)
    stem = CYLINDER(s, R=stem_r, H=max(hw_z - fl_z, 10.0), O=0.0).translate((mid_x, 0.0, fl_z))
    o0.uniteWith(stem)
    stem.erase()
    # Spoked handwheel (TORUS rim + hub + 4 spokes + top indicator cap)
    rim_r = max(r_hw * 0.12, 4.5)
    rim = TORUS(s, R1=max(r_hw - rim_r, 12.0), R2=rim_r).translate((mid_x, 0.0, hw_z))
    o0.uniteWith(rim)
    rim.erase()
    hub = CYLINDER(s, R=stem_r * 1.45, H=rim_r * 2.2, O=0.0).translate((mid_x, 0.0, hw_z - rim_r))
    o0.uniteWith(hub)
    hub.erase()
    ind_cap = CYLINDER(s, R=stem_r * 0.65, H=rim_r * 1.6, O=0.0).translate((mid_x, 0.0, hw_z + rim_r * 0.8))
    o0.uniteWith(ind_cap)
    ind_cap.erase()
    sp_w = max(rim_r * 0.85, 3.5)
    sp1 = BOX(s, L=sp_w, W=sp_w, H=2.0 * (r_hw - rim_r)).translate((mid_x, 0.0, hw_z))
    o0.uniteWith(sp1)
    sp1.erase()
    sp2 = BOX(s, L=2.0 * (r_hw - rim_r), W=sp_w, H=sp_w).translate((mid_x, 0.0, hw_z))
    o0.uniteWith(sp2)
    sp2.erase()
    # Flow bore
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.subtractFrom(ib)
    ib.erase()
    o0.setColor(8)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
