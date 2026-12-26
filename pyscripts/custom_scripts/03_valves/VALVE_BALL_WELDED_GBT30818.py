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

@activate(Group="Valve",
          TooltipShort=u"全焊接球阀 (GB/T 30818)",
          TooltipLong=u"GB/T 30818-2014 全焊接球阀，阀体为整体焊接结构、无外漏点，用于长输管线与罐区埋地敷设，含放空与排污短节",
          LengthUnit="mm",
          Ports="2",
          FirstPortEndtypes="BV")
@group("MainDimensions", TooltipLong=u"全焊接球阀主要几何尺寸参数")
@param(D=LENGTH, TooltipShort=u"管外径", TooltipLong=u"两端接管外径 D (mm)")
@param(L_FACE=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"两端焊口间结构长度 L (mm)", Ask4Dist=True)
@param(D_BODY=LENGTH, TooltipShort=u"阀体外径", TooltipLong=u"中部球体腔外径 Db (mm)")
@param(H_STEM=LENGTH, TooltipShort=u"阀杆总高", TooltipLong=u"阀体顶面至驱动装置安装面高度 (mm)", Ask4Dist=True)
@param(L_END=LENGTH, TooltipShort=u"端部接管长", TooltipLong=u"球体腔到焊口每侧接管长度 (mm)")
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管壁厚 t (mm)，0 表示实心建模")
def VALVE_BALL_WELDED_GBT30818(
    s,
    D=60.3,
    L_FACE=216.0,
    D_BODY=120.0,
    H_STEM=110.0,
    L_END=60.0,
    OF=-1.0,
    ID=u"VALVE_BALL_WELDED_GBT30818",
    **kw
):
    u"""GB/T 30818 全焊接球阀 (Port 1 在 X=-L/2，Port 2 在 X=+L/2)。"""
    D = max(20.0, float(D))
    L_FACE = max(120.0, float(L_FACE))
    D_BODY = max(D * 1.35, float(D_BODY))
    H_STEM = max(80.0, float(H_STEM))
    L_END = float(L_END)
    if L_END < 20.0:
        L_END = 20.0
    # 端部接管长度不得超过结构长度一半
    if L_END * 2.0 > L_FACE - 40.0:
        L_END = (L_FACE - 40.0) / 2.0
    if L_END < 10.0:
        L_END = 10.0

    OF = float(OF)
    r_pipe = D / 2.0
    if OF <= 0.0:
        r_bore = max(1.0, r_pipe - max(2.0, D * 0.06))
    else:
        r_bore = max(1.0, r_pipe - OF)

    half_l = L_FACE / 2.0
    r_body = D_BODY / 2.0
    # 球体腔段长度
    l_body = max(40.0, L_FACE - 2.0 * L_END)

    # 1. 中部球体腔（圆柱壳体，全焊接球阀典型外形）
    o_main = CYLINDER(s, R=r_body, H=l_body, O=0.0).rotateY(90.0).translate((-l_body / 2.0, 0.0, 0.0))

    # 2. 两侧接管（与球体腔等径过渡段 + 焊口直管段）
    for sx in (-1.0, 1.0):
        if sx < 0:
            x0 = -half_l
        else:
            x0 = l_body / 2.0
        o_p = CYLINDER(s, R=r_pipe, H=L_END, O=0.0).rotateY(90.0).translate((x0, 0.0, 0.0))
        o_main.uniteWith(o_p)
        o_p.erase()

    # 3. 球体腔与接管之间的锥形过渡段（大头贴球体腔端面，小头朝外侧接管）
    cone_h = L_END * 0.55
    for sx in (-1.0, 1.0):
        if sx < 0:
            # 左侧锥体：+Z 经 rotateY(-90) 转到 -X，大头在 -l_body/2，小头朝 -X 延伸
            o_cn = CONE(s, R1=r_body * 1.02, R2=r_pipe * 0.98, H=cone_h, E=0.0).rotateY(-90.0).translate((-l_body / 2.0, 0.0, 0.0))
        else:
            # 右侧锥体：+Z 经 rotateY(+90) 转到 +X，大头在 +l_body/2，小头朝 +X 延伸
            o_cn = CONE(s, R1=r_body * 1.02, R2=r_pipe * 0.98, H=cone_h, E=0.0).rotateY(90.0).translate((l_body / 2.0, 0.0, 0.0))
        o_main.uniteWith(o_cn)
        o_cn.erase()

    # 4. 阀颈与法兰（驱动装置安装面）
    r_neck = max(30.0, D_BODY * 0.22)
    o_neck = CYLINDER(s, R=r_neck, H=H_STEM, O=0.0).translate((0.0, 0.0, r_body * 0.72))
    o_main.uniteWith(o_neck)
    o_neck.erase()

    o_top_fl = CYLINDER(s, R=r_neck * 1.35, H=24.0, O=0.0).translate((0.0, 0.0, r_body * 0.72 + H_STEM - 24.0))
    o_main.uniteWith(o_top_fl)
    o_top_fl.erase()

    # 5. 放空短节 (顶部) 与排污短节 (底部)，全焊接球阀标准附件
    o_vent = CYLINDER(s, R=max(12.0, D_BODY * 0.04), H=90.0, O=0.0).translate((l_body * 0.28, 0.0, r_body * 0.88))
    o_vd_grp = o_vent

    o_drain = CYLINDER(s, R=max(12.0, D_BODY * 0.04), H=90.0, O=0.0).rotateX(180.0).translate((-l_body * 0.28, 0.0, -r_body * 0.88))
    o_vd_grp.uniteWith(o_drain)
    o_drain.erase()

    # 6. 贯通流道
    o_cut = CYLINDER(s, R=r_bore, H=L_FACE + 6.0, O=0.0).rotateY(90.0).translate((-half_l - 3.0, 0.0, 0.0))
    o_main.subtractFrom(o_cut)
    o_cut.erase()

    o_main.setColor(155)
    o_vd_grp.setColor(43)
    s.setPoint((-half_l, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((half_l, 0.0, 0.0), (1.0, 0.0, 0.0))
    s.setLinearDimension('L_FACE', (-half_l, 0.0, 0.0), (half_l, 0.0, 0.0))
