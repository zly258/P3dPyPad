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

from p3d_cad_ext import chamfered_cylinder

@activate(Group="Valve",
          TooltipShort=u"安全阀三通切换阀 (API 520 Part II)",
          TooltipLong=u"API 520 Part II /《实用阀门设计手册》一备一用安全阀联动三通切换阀，含底部进口单法兰、顶部左右双安全阀出口法兰、联动切换阀体、压差平衡管与操作手轮",
          LengthUnit="mm",
          Ports="3",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"安全阀三通切换阀主要几何参数")
@param(D=LENGTH, TooltipShort=u"公称管外径", TooltipLong=u"连接管道公称外径 D (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"端法兰外径 D_FL (mm)")
@param(C_FL=LENGTH, TooltipShort=u"法兰厚度", TooltipLong=u"端法兰厚度 C_FL (mm)")
@param(W_SPAN=LENGTH, TooltipShort=u"双出口中心距", TooltipLong=u"左右两个安全阀出口法兰中心距 W_SPAN (mm)", Ask4Dist=True)
@param(H_TOT=LENGTH, TooltipShort=u"总高度", TooltipLong=u"底部进口法兰面至顶部出口法兰面总高度 H_TOT (mm)", Ask4Dist=True)
@param(D_HW=LENGTH, TooltipShort=u"手轮直径", TooltipLong=u"切换手轮外径 D_HW (mm)", Ask4Dist=True)
def VALVE_PSV_CHANGEOVER_3WAY(
    s,
    D=114.3,
    D_FL=230.0,
    C_FL=24.0,
    W_SPAN=460.0,
    H_TOT=380.0,
    D_HW=250.0,
    ID=u"VALVE_PSV_CHANGEOVER_3WAY",
    **kw
):
    u"""安全阀三通切换阀 (Port 1 在 (0,0,0) 朝 -Z 进口, Port 2 在 (-W_SPAN/2,0,H_TOT) 朝 +Z, Port 3 在 (+W_SPAN/2,0,H_TOT) 朝 +Z)。"""
    D = max(30.0, float(D))
    D_FL = max(D + 45.0, float(D_FL))
    C_FL = max(14.0, float(C_FL))
    W_SPAN = max(D_FL + 80.0, float(W_SPAN))
    H_TOT = max(200.0, float(H_TOT))
    D_HW = max(140.0, float(D_HW))

    r_p = D / 2.0
    r_fl = D_FL / 2.0
    r_hw = D_HW / 2.0
    half_w = W_SPAN / 2.0
    z_split = H_TOT * 0.42

    # 1. 底部进口法兰 + 立管
    o_main = CYLINDER(s, R=r_fl, H=C_FL, O=0.0)
    o_in = CYLINDER(s, R=r_p * 1.18, H=z_split + 10.0, O=0.0)
    o_main.uniteWith(o_in)
    o_in.erase()

    # 2. 水平分流三通主管 + 联动换向阀腔
    o_hdr = CYLINDER(s, R=r_p * 1.25, H=W_SPAN, O=0.0).rotateY(90.0).translate((-half_w, 0.0, z_split))
    o_main.uniteWith(o_hdr)
    o_hdr.erase()
    o_box = CORNERBOX(s, L=D * 1.3, W=D * 1.4, H=D * 1.3).translate((-D * 0.65, -D * 0.7, z_split - D * 0.65))
    o_main.uniteWith(o_box)
    o_box.erase()

    # 3. 左右双安全阀出口立管 + 法兰
    for sx in (-1.0, 1.0):
        px = sx * half_w
        o_riser = CYLINDER(s, R=r_p * 1.15, H=H_TOT - z_split, O=0.0).translate((px, 0.0, z_split))
        o_main.uniteWith(o_riser)
        o_riser.erase()
        o_fl_out = chamfered_cylinder(s, r=r_fl, h=C_FL, c_bot=min(2.5, (C_FL) * 0.16), c_top=min(2.5, (C_FL) * 0.16)).translate((px, 0.0, H_TOT - C_FL))
        o_main.uniteWith(o_fl_out)
        o_fl_out.erase()

    # 4. 压差平衡旁通管（前侧小管包络）
    y_byp = r_p * 1.45
    o_byp = CYLINDER(s, R=10.0, H=W_SPAN * 0.75, O=0.0).rotateY(90.0).translate((-W_SPAN * 0.375, y_byp, z_split + r_p * 0.6))
    o_main.uniteWith(o_byp)
    o_byp.erase()
    for sx in (-1.0, 1.0):
        o_byp_leg = CYLINDER(s, R=10.0, H=y_byp, O=0.0).rotateX(-90.0).translate((sx * W_SPAN * 0.375, 0.0, z_split + r_p * 0.6))
        o_main.uniteWith(o_byp_leg)
        o_byp_leg.erase()

    # 5. 前向切换阀杆与手轮
    y_hw = -(r_p * 1.4 + 90.0)
    o_stem = CYLINDER(s, R=max(10.0, r_p * 0.20), H=abs(y_hw), O=0.0).rotateX(90.0).translate((0.0, 0.0, z_split))
    o_rim = TORUS(s, R1=r_hw, R2=max(8.0, r_hw * 0.07)).rotateX(90.0).translate((0.0, y_hw, z_split))
    o_hw_grp = o_rim
    # 水平辐条沿 X 轴 (-r_hw -> +r_hw)
    o_sp_x = CYLINDER(s, R=max(6.0, r_hw * 0.045), H=r_hw * 2.0, O=0.0).rotateY(90.0).translate((-r_hw, y_hw, z_split))
    o_hw_grp.uniteWith(o_sp_x)
    o_sp_x.erase()
    # 竖直辐条沿 Z 轴 (z_split - r_hw -> z_split + r_hw)
    o_sp_z = CYLINDER(s, R=max(6.0, r_hw * 0.045), H=r_hw * 2.0, O=0.0).translate((0.0, y_hw, z_split - r_hw))
    o_main.uniteWith(o_sp_z)
    o_sp_z.erase()

    o_main.setColor(155)
    o_stem.setColor(254)
    o_hw_grp.setColor(12)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((-half_w, 0.0, H_TOT), (0.0, 0.0, 1.0))
    s.setPoint((half_w, 0.0, H_TOT), (0.0, 0.0, 1.0))
    s.setLinearDimension('W_SPAN', (-half_w, 0.0, H_TOT), (half_w, 0.0, H_TOT))
    s.setLinearDimension('H_TOT', (0.0, 0.0, 0.0), (0.0, 0.0, H_TOT))
    s.setLinearDimension('D_HW', (-r_hw, y_hw, z_split), (r_hw, y_hw, z_split))
