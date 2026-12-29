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

@activate(Group="Instrument",
          TooltipShort=u"罐顶阻火器 (SY/T 0512)",
          TooltipLong=u"SY/T 0512 储罐阻火器，安装于罐顶呼吸阀下部，内含多层波纹阻火芯，阻止外部火焰经呼吸口窜入罐内",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="FL")
@group("MainDimensions", TooltipLong=u"罐顶阻火器主要几何尺寸参数")
@param(DN=LENGTH, TooltipShort=u"公称通径", TooltipLong=u"阻火器公称通径 DN (mm)")
@param(D_FL=LENGTH, TooltipShort=u"法兰外径", TooltipLong=u"两端连接法兰外径 Df (mm)")
@param(H_BODY=LENGTH, TooltipShort=u"阻火段高度", TooltipLong=u"阻火芯段筒体高度 H (mm)", Ask4Dist=True)
@param(D_BODY=LENGTH, TooltipShort=u"阻火段外径", TooltipLong=u"中部阻火芯段筒体外径 Db (mm)")
@param(N_ELEM=INT, TooltipShort=u"阻火芯层数", TooltipLong=u"波纹阻火芯叠层数，常用 3~6")
def FLAME_ARRESTER_TANK(
    s,
    DN=50.0,
    D_FL=165.0,
    H_BODY=160.0,
    D_BODY=110.0,
    N_ELEM=4,
    ID=u"FLAME_ARRESTER_TANK",
    **kw
):
    u"""SY/T 0512 罐顶阻火器 (Port 1 在 X=0 罐侧，Port 2 在 X=L 呼吸阀侧)。"""
    DN = max(20.0, float(DN))
    D_FL = max(DN + 60.0, float(D_FL))
    H_BODY = max(60.0, float(H_BODY))
    D_BODY = max(DN * 1.25, float(D_BODY))
    N_ELEM = int(N_ELEM)
    if N_ELEM < 2:
        N_ELEM = 2
    if N_ELEM > 8:
        N_ELEM = 8

    r_bore = DN / 2.0
    r_fl = D_FL / 2.0
    r_body = D_BODY / 2.0
    t_fl = max(16.0, DN * 0.16)

    # 1. 中部阻火段筒体
    o_main = CYLINDER(s, R=r_body, H=H_BODY, O=0.0).rotateY(90.0).translate((t_fl, 0.0, 0.0))

    # 2. 两端连接法兰
    o_f1 = CYLINDER(s, R=r_fl, H=t_fl, O=0.0).rotateY(90.0)
    o_main.uniteWith(o_f1)
    o_f1.erase()
    o_f2 = CYLINDER(s, R=r_fl, H=t_fl, O=0.0).rotateY(90.0).translate((H_BODY + t_fl, 0.0, 0.0))
    o_main.uniteWith(o_f2)
    o_f2.erase()

    # 3. 外壁加强筋（贴筒壁外侧，径向压入筒体确保连通）
    n_rib = 4
    rib_w = 14.0
    for i in range(n_rib):
        ang = 360.0 / n_rib * i
        o_rib = CORNERBOX(s, L=H_BODY * 0.9, W=rib_w, H=rib_w).translate(
            (t_fl + H_BODY * 0.05, -rib_w / 2.0, r_body - 6.0))
        o_rib.rotateX(ang)
        o_main.uniteWith(o_rib)
        o_rib.erase()

    # 4. 先掏空阻火壳体内腔与两端贯通流道，再安装阻火芯（修正原实心内并集无效缺陷）
    r_cav = max(r_bore + 4.0, r_body - 8.0)
    h_cav = max(20.0, H_BODY - 8.0)
    o_cav = CYLINDER(s, R=r_cav, H=h_cav, O=0.0).rotateY(90.0).translate((t_fl + 4.0, 0.0, 0.0))
    o_main.subtractFrom(o_cav)
    o_cav.erase()
    o_cut = CYLINDER(s, R=r_bore, H=H_BODY + t_fl * 2.0 + 6.0, O=0.0).rotateY(90.0).translate((-3.0, 0.0, 0.0))
    o_main.subtractFrom(o_cut)
    o_cut.erase()

    # 5. 波纹阻火芯：多层同心薄环叠片，外径 r_cav+2 压入筒体内壁确保单实体连通
    elem_t = max(6.0, h_cav * 0.72 / N_ELEM)
    gap = max(2.0, (h_cav * 0.72 - elem_t * N_ELEM) / (N_ELEM + 1))
    z_start = t_fl + 4.0 + gap
    for i in range(N_ELEM):
        x_e = z_start + (elem_t + gap) * i
        r_layer = min(r_body - 2.0, r_cav + 2.0)
        r_bore_e = max(6.0, min(r_layer - 6.0, r_layer * (0.30 + 0.05 * (i % 3))))
        o_elem = CYLINDER(s, R=r_layer, H=elem_t, O=r_bore_e).rotateY(90.0).translate((x_e, 0.0, 0.0))
        o_main.uniteWith(o_elem)
        o_elem.erase()

    t_total = H_BODY + 2.0 * t_fl
    o_main.setColor(34)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((t_total, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('H_BODY', (t_fl, 0.0, 0.0), (t_fl + H_BODY, 0.0, 0.0))
