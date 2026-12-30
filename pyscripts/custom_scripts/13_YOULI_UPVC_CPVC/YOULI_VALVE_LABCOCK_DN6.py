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
from varmain.var_basic import *
from varmain.custom import *


@activate(Group="Valve", TooltipShort=u"上海佑利取样阀", TooltipLong=u"上海佑利CPVC/UPVC取样球阀(Labcock ball valve, DN6)", LengthUnit="mm", Ports="2", FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"主几何尺寸")
@param(D_THD=LENGTH, TooltipShort=u"外螺纹径D_THD", TooltipLong=u"左端外螺纹大径M14x1.5(mm)")
@param(L_THD=LENGTH, TooltipShort=u"螺纹长度L_THD", TooltipLong=u"左端外螺纹长度(mm)")
@param(LC=LENGTH, TooltipShort=u"端面到阀心LC", TooltipLong=u"左端面至阀体中心线距离(mm)")
@param(L=LENGTH, TooltipShort=u"总长L", TooltipLong=u"取样阀总长度(mm)")
@param(D_TIP=LENGTH, TooltipShort=u"宝塔嘴外径D_TIP", TooltipLong=u"右端宝塔嘴末端外径(mm)")
def YOULI_VALVE_LABCOCK_DN6(s, D_THD=14.0, L_THD=14.0, LC=39.5, L=88.0, D_TIP=5.5, **kw):
    D_THD = max(float(D_THD), 8.0)
    L_THD = max(float(L_THD), 6.0)
    LC = max(float(LC), L_THD + 14.0)
    L = max(float(L), LC + 24.0)
    D_TIP = max(float(D_TIP), 3.0)

    r_thd = D_THD / 2.0
    r_tip = D_TIP / 2.0
    r_bore = max(min(r_tip - 1.0, 2.0), 1.0)
    r_neck = r_thd + 1.5
    r_hex = r_thd + 4.5
    r_body = r_thd + 7.2
    body_l = 22.0
    body_x0 = LC - body_l / 2.0
    body_x1 = LC + body_l / 2.0

    # 左端外螺纹段（含简化外螺纹环槽特征）
    o0 = CYLINDER(s, R=r_thd, H=L_THD + 1.0, O=0.0).rotateY(90.0)
    n_ribs = 4
    rib_step = max((L_THD - 2.0) / float(n_ribs), 1.8)
    for i in range(n_ribs):
        rx = 1.4 + i * rib_step
        rib = CYLINDER(s, R=r_thd + 0.35, H=min(rib_step * 0.45, 1.0), O=0.0).rotateY(90.0).translate((rx, 0.0, 0.0))
        o0.uniteWith(rib)
        rib.erase()

    # 螺纹根部颈段与过渡锥肩
    neck_l = max(body_x0 - L_THD, 2.0)
    neck = CYLINDER(s, R=r_neck, H=neck_l + 1.5, O=0.0).rotateY(90.0).translate((L_THD - 0.5, 0.0, 0.0))
    o0.uniteWith(neck)
    neck.erase()

    # 阀体前端六角/八角锁紧凸缘
    nut_l = 6.5
    nut_x = body_x0 - nut_l * 0.35
    nut_w = r_hex * 1.90
    n1 = BOX(s, L=nut_w, W=nut_w, H=nut_l).translate((nut_x, 0.0, 0.0))
    n2 = BOX(s, L=nut_w, W=nut_w, H=nut_l).rotateX(45.0).translate((nut_x, 0.0, 0.0))
    n1.intersectWith(n2)
    n2.erase()
    o0.uniteWith(n1)
    n1.erase()

    # 球阀主体筒身与球形鼓包
    body = CYLINDER(s, R=r_body, H=body_l, O=0.0).rotateY(90.0).translate((body_x0, 0.0, 0.0))
    o0.uniteWith(body)
    body.erase()
    bulge = SPHERE(s, R=r_body * 1.06).translate((LC, 0.0, 0.0))
    o0.uniteWith(bulge)
    bulge.erase()

    # 阀体端盖锁紧环
    cap_fl = CYLINDER(s, R=r_body * 0.90, H=5.0, O=0.0).rotateY(90.0).translate((body_x1 - 1.5, 0.0, 0.0))
    o0.uniteWith(cap_fl)
    cap_fl.erase()

    # 右端多级宝塔软管接口（从阀体出口渐缩至末端 D_TIP，与端盖锁紧环重叠 1.5mm 确保熔合）
    barb_x0 = body_x1 + 2.0
    barb_l = max(L - barb_x0, 12.0)
    r_barb_base = min(r_body * 0.62, max(r_tip * 2.2, 8.5))
    n_seg = 5
    seg_l = barb_l / float(n_seg)
    for i in range(n_seg):
        t0 = float(i) / float(n_seg)
        t1 = float(i + 1) / float(n_seg)
        r_big = r_barb_base + (r_tip + 0.6 - r_barb_base) * t0
        r_small = r_barb_base + (r_tip - r_barb_base) * t1
        if r_small < r_tip:
            r_small = r_tip
        if r_big < r_small + 0.35:
            r_big = r_small + 0.35
        cx = barb_x0 + i * seg_l
        overlap_back = 1.5 if i == 0 else 0.6
        c = CONE(s, R1=r_big, R2=r_small, H=seg_l + overlap_back, E=0.0).rotateY(90.0).translate((cx - overlap_back, 0.0, 0.0))
        o0.uniteWith(c)
        c.erase()

    # 阀杆安装凸台（灰色本体部分，顶部到 z = r_body + 4.5，与蓝色手柄底座精确齐平）
    boss_r = 6.2
    h_stem_z0 = r_body + 4.5
    boss = CYLINDER(s, R=boss_r, H=h_stem_z0, O=0.0).translate((LC, 0.0, 0.0))
    o0.uniteWith(boss)
    boss.erase()

    # 一次性贯穿中心流道通孔（独立刀具，用毕释放）
    ib = CYLINDER(s, R=r_bore, H=L + 2.0, O=0.0).rotateY(90.0).translate((-1.0, 0.0, 0.0))
    o0.subtractFrom(ib)
    ib.erase()

    # 独立蓝色蝶形操作手柄与阀杆套（BOX(L,W,H) 轴向: H->X, L->Y, W->Z；不跨色合并）
    h_hub_h = 9.0
    h_top_z = h_stem_z0 + 17.0
    o_hdl = CYLINDER(s, R=5.5, H=h_hub_h, O=0.0).translate((LC, 0.0, h_stem_z0))
    wing_main = BOX(s, L=6.0, W=11.0, H=24.0).translate((LC, 0.0, h_stem_z0 + 11.5))
    o_hdl.uniteWith(wing_main)
    wing_main.erase()
    # 蝶形手柄两端圆弧耳（与 wing_main 的 X=24, Y=6, Z=11 完全齐平）
    for side in (-1.0, 1.0):
        ear = CYLINDER(s, R=5.5, H=6.0, O=0.0).rotateX(90.0).translate((LC + side * 12.0, 3.0, h_stem_z0 + 11.5))
        o_hdl.uniteWith(ear)
        ear.erase()
    cap_top = CYLINDER(s, R=6.0, H=3.0, O=0.0).translate((LC, 0.0, h_top_z - 2.0))
    o_hdl.uniteWith(cap_top)
    cap_top.erase()

    # 全部布尔完成后统一上色：本体深灰(ACI 8)，手柄纯蓝(ACI 5)
    o0.setColor(8)
    o_hdl.setColor(5)

    # 端口：S1 为左端外螺纹 M14x1.5，S2 为右端宝塔出口
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((L, 0.0, 0.0), (1.0, 0.0, 0.0))
