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

@activate(Group="Equipment",
          TooltipShort=u"双锥回转真空干燥机 (SZG)",
          TooltipLong=u"《化工设备设计全书·干燥设备》SZG 系列双锥回转真空干燥机，含双锥夹套真空筒体、左右门形支撑机架、主传动减速箱、顶部进料口、底部放料口及侧端真空抽气口",
          LengthUnit="mm",
          Ports="3")
@group("MainDimensions", TooltipLong=u"双锥回转真空干燥机主要几何参数")
@param(D=LENGTH, TooltipShort=u"筒体最大直径", TooltipLong=u"双锥回转筒体中部圆柱段外径 D (mm)")
@param(L_TOT=LENGTH, TooltipShort=u"机组总长", TooltipLong=u"左右机架外端至真空抽气口总长度 L_TOT (mm)", Ask4Dist=True)
@param(H_CEN=LENGTH, TooltipShort=u"回转中心高", TooltipLong=u"地面(Z=0)至双锥回转轴线高度 H_CEN (mm)", Ask4Dist=True)
@param(H_CONE=LENGTH, TooltipShort=u"单侧锥高", TooltipLong=u"中心圆柱段至锥顶盖高度 H_CONE (mm)")
@param(D_VAC=LENGTH, TooltipShort=u"真空口外径", TooltipLong=u"侧轴真空抽气口接管外径 D_VAC (mm)")
@param(D_MAT=LENGTH, TooltipShort=u"进出料口外径", TooltipLong=u"顶部进料/底部出料法兰外径 D_MAT (mm)")
def EQ_DRYER_VACUUM_CONICAL(
    s,
    D=1600.0,
    L_TOT=3200.0,
    H_CEN=1850.0,
    H_CONE=950.0,
    D_VAC=114.3,
    D_MAT=323.9,
    ID=u"EQ_DRYER_VACUUM_CONICAL",
    **kw
):
    u"""双锥回转真空干燥机 (地面 Z=0, 回转中心轴沿 X 轴位于 (0,0,H_CEN))。"""
    D = max(700.0, float(D))
    L_TOT = max(1600.0, float(L_TOT))
    H_CONE = max(400.0, float(H_CONE))
    H_CEN = max(H_CONE + 600.0, float(H_CEN))
    D_VAC = max(48.0, float(D_VAC))
    D_MAT = max(150.0, float(D_MAT))

    r_v = D / 2.0
    h_cyl = D * 0.35
    x_frame = L_TOT * 0.36

    # 1. 左右支撑机架 + 传动箱
    o_main = CORNERBOX(s, L=180.0, W=D * 0.72, H=H_CEN + 120.0).translate((-x_frame - 90.0, -D * 0.36, 0.0))
    o_rf = CORNERBOX(s, L=180.0, W=D * 0.72, H=H_CEN + 120.0).translate((x_frame - 90.0, -D * 0.36, 0.0))
    o_main.uniteWith(o_rf)
    o_rf.erase()

    # 传动电机箱 (-X 侧外挂)
    o_drv = CORNERBOX(s, L=420.0, W=380.0, H=380.0).translate((-x_frame - 480.0, -190.0, H_CEN - 190.0))
    o_main.uniteWith(o_drv)
    o_drv.erase()

    # 2. 水平空心回转主轴 + 真空抽气端 (+X 侧)
    o_shaft = CYLINDER(s, R=85.0, H=x_frame * 2.0 + 360.0, O=0.0).rotateY(90.0).translate((-x_frame - 120.0, 0.0, H_CEN))
    o_main.uniteWith(o_shaft)
    o_shaft.erase()

    # 3. 中央双锥回转真空筒体 (Z 向立置对称于 H_CEN)
    z_c_bot = H_CEN - h_cyl / 2.0
    z_c_top = H_CEN + h_cyl / 2.0
    o_cyl = CYLINDER(s, R=r_v, H=h_cyl, O=0.0).translate((0.0, 0.0, z_c_bot))
    o_main.uniteWith(o_cyl)
    o_cyl.erase()

    o_top_c = CONE(s, R1=r_v, R2=D_MAT * 0.65, H=H_CONE, E=0.0).translate((0.0, 0.0, z_c_top - 5.0))
    o_main.uniteWith(o_top_c)
    o_top_c.erase()

    o_bot_c = CONE(s, R1=D_MAT * 0.55, R2=r_v, H=H_CONE, E=0.0).translate((0.0, 0.0, z_c_bot - H_CONE + 5.0))
    o_main.uniteWith(o_bot_c)
    o_bot_c.erase()

    # 4. 3 个接口：顶部进料口 (+Z)、底部放料口 (-Z)、+X 侧真空抽气口
    # o_in 顶部端面在 z_c_top + H_CONE - 15 + 160 = z_c_top + H_CONE + 145，
    # 端口必须落在这张端面上（原来 +140 比端面低 5 mm，被实体包住）
    z_top = z_c_top + H_CONE + 145.0
    z_bot = z_c_bot - H_CONE - 140.0
    o_in = CYLINDER(s, R=D_MAT / 2.0, H=160.0, O=0.0).translate((0.0, 0.0, z_c_top + H_CONE - 15.0))
    o_main.uniteWith(o_in)
    o_in.erase()
    o_out = CYLINDER(s, R=D_MAT * 0.42, H=160.0, O=0.0).translate((0.0, 0.0, z_bot))
    o_main.uniteWith(o_out)
    o_out.erase()

    x_vac = L_TOT / 2.0
    o_vac = CYLINDER(s, R=D_VAC / 2.0, H=x_vac - x_frame, O=0.0).rotateY(90.0).translate((x_frame, 0.0, H_CEN))
    o_main.uniteWith(o_vac)
    o_vac.erase()

    o_main.setColor(155)

    # v3 refinement: mid-body flange ring & trunnion collars
    _v3_vr = D * 0.5
    _v3_fl = CYLINDER(s, R=_v3_vr * 1.07, H=max(45.0, D * 0.04), O=_v3_vr * 0.98).translate((0.0, 0.0, H_CEN - max(22.0, D * 0.02)))
    _v3_fl.setColor(253)

    s.setPoint((0.0, 0.0, z_top), (0.0, 0.0, 1.0))
    s.setPoint((0.0, 0.0, z_bot), (0.0, 0.0, -1.0))
    s.setPoint((x_vac, 0.0, H_CEN), (1.0, 0.0, 0.0))

    s.setLinearDimension('L_TOT', (-L_TOT / 2.0, 0.0, H_CEN), (L_TOT / 2.0, 0.0, H_CEN))
    s.setLinearDimension('H_CEN', (0.0, 0.0, 0.0), (0.0, 0.0, H_CEN))
