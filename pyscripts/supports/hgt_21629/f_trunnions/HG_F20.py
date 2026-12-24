# -*- coding: utf-8 -*-
# HG/T 21629-2021 F20 小管径三通和弯头用支架(1/2"~2")（图 C.6-15）
# 严格遵循 plant3d-python-cad-generator 规范：全部 CYLINDER 使用 O=0.0 并显式差集挖孔。
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="小管径三通和弯头用支架(1/2~2", TooltipLong="HG/T 21629-2021 F20 小管径三通和弯头用支架(1/2~2) 图C.6-15", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="母管外径")
@param(SH=LENGTH, TooltipShort="支腿高", TooltipLong="母管中心至底板/耳轴端距离", Ask4Dist=True)
@param(LEG_D=LENGTH, TooltipShort="耳轴外径", TooltipLong="耳轴/支腿圆管外径")
@param(ST=LENGTH, TooltipShort="板厚", TooltipLong="底板/补强板/耳座板厚")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def HG_F20(s, D=42.4, SH=141.2, LEG_D=26.9, ST=6.0, ID=u"F20", **kw):
    D = float(D); SH = float(SH); LEG_D = float(LEG_D); ST = float(ST)
    if D < 15.0: D = 48.3
    if LEG_D < 20.0: LEG_D = max(33.7, D * 0.75)
    if ST < 4.0: ST = 6.0
    R1 = D / 2.0
    if SH < (R1 + 80.0): SH = R1 + 160.0
    R_leg = LEG_D / 2.0
    # Actual pipe bottom is z=-R1; support surfaces share exact mating planes.
    plate_t=ST*1.2
    z_top=-R1
    z_cap_bottom=z_top-plate_t
    z_base_top=-SH+plate_t
    free_h=z_cap_bottom-z_base_top
    cone_h=free_h*0.42
    post_r=R_leg*0.85
    z_join=z_base_top+cone_h
    # Concave mating face follows the pipe underside rather than touching only at a line.
    crown=min(ST*0.65,R1*0.25)
    cap=BOX(s,L=LEG_D*1.6,W=plate_t+crown,H=LEG_D*1.6).translate((0.0,0.0,z_top+(crown-plate_t)/2.0))
    fitting=CYLINDER(s,R=R1,H=LEG_D*2.0+10.0,O=0.0).rotateY(90.0).translate((-(LEG_D+5.0),0.0,0.0))
    cap.subtractFrom(fitting);fitting.erase()
    post=CYLINDER(s,R=post_r,H=z_cap_bottom-z_join,O=0.0).translate((0.0,0.0,z_join))
    cone=CONE(s,R1=R_leg*1.65,R2=post_r,H=cone_h,E=0.0).translate((0.0,0.0,z_base_top))
    base=BOX(s,L=LEG_D*3.5,W=plate_t,H=LEG_D*3.5).translate((0.0,0.0,-SH+plate_t/2.0))
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (0.0, 0.0, 0.0), (0.0, 0.0, -SH))
