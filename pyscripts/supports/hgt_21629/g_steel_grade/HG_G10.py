# -*- coding: utf-8 -*-
# HG/T 21629-2021 G10 软管站用支架（图 C.7-10）
# 严格遵循 plant3d-python-cad-generator 规范：全部 CYLINDER 使用 O=0.0 并显式差集挖孔。
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="软管站用支架", TooltipLong="HG/T 21629-2021 G10 软管站用支架 图C.7-10", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="支承管道外径")
@param(SPAN=LENGTH, TooltipShort="跨距", TooltipLong="门形/三角/横担跨距或宽度")
@param(SH=LENGTH, TooltipShort="架高", TooltipLong="立柱高度或生根距离", Ask4Dist=True)
@param(B=LENGTH, TooltipShort="截面宽", TooltipLong="型钢截面高度/翼缘宽度")
@param(T=LENGTH, TooltipShort="板厚", TooltipLong="型钢壁厚/连接板厚")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def HG_G10(s, D=114.3, SPAN=750.0, SH=600.0, B=100.0, T=10.0, ID=u"G10", **kw):
    D = float(D); SPAN = float(SPAN); SH = float(SH); B = float(B); T = float(T)
    if B < 45.0: B = 60.3
    if T < 4.0: T = 8.0
    if SPAN < 280.0: SPAN = 600.0
    if SH < 400.0: SH = 1100.0
    r_post=max(20.0,B*0.42)
    r_post_in=max(10.0,r_post-T*0.6)
    r_bar=r_post*0.88
    base_t=T*1.4
    base_w=min(max(180.0,r_post*6.5),SPAN*0.85)
    base_top=-SH+base_t
    post_h=-base_top
    for sy in (-1.0,1.0):
        yc=sy*SPAN/2.0
        post=CYLINDER(s,R=r_post,H=post_h,O=0.0).translate((0.0,yc,base_top))
        bore=CYLINDER(s,R=r_post_in,H=post_h+4.0,O=0.0).translate((0.0,yc,base_top-2.0))
        post.subtractFrom(bore);bore.erase()
        base=BOX(s,L=base_w,W=base_t,H=base_w).translate((0.0,yc,-SH+base_t/2.0))
        for sx in (-1.0,1.0):
            for sq in (-1.0,1.0):
                hole=CYLINDER(s,R=T*0.9,H=base_t+4.0,O=0.0).translate((sx*base_w*0.36,yc+sq*base_w*0.36,-SH-2.0))
                base.subtractFrom(hole);hole.erase()
    # Horizontal hollow members use real fish-mouth ends, not intersecting solid cylinders.
    R_saddle=min(SPAN*0.46,SH*0.46)
    z_sc=-R_saddle
    upper_z=z_sc-r_bar+T*0.25
    lower_z=max(base_top+r_bar,min(-SH*0.82,upper_z-2.1*r_bar))
    bar_z=(upper_z,lower_z)
    bars=[]
    for z_bar in bar_z:
        bar=CYLINDER(s,R=r_bar,H=SPAN,O=0.0).rotateX(90.0).translate((0.0,SPAN/2.0,z_bar))
        inner=CYLINDER(s,R=max(r_bar-T*0.65,r_bar*0.50),H=SPAN+4.0,O=0.0).rotateX(90.0).translate((0.0,SPAN/2.0+2.0,z_bar))
        bar.subtractFrom(inner);inner.erase()
        for sy in (-1.0,1.0):
            post_env=CYLINDER(s,R=r_post,H=SH+4.0,O=0.0).translate((0.0,sy*SPAN/2.0,-SH-2.0))
            bar.subtractFrom(post_env);post_env.erase()
        bars.append(bar)
    # Saddle centered between columns, crown seated on the top crossbar.
    sad_w=max(140.0,B*2.5)
    saddle=CYLINDER(s,R=R_saddle,H=sad_w,O=0.0).rotateY(90.0).translate((-sad_w/2.0,0.0,z_sc))
    inner=CYLINDER(s,R=R_saddle-T,H=sad_w+4.0,O=0.0).rotateY(90.0).translate((-(sad_w/2.0+2.0),0.0,z_sc))
    saddle.subtractFrom(inner);inner.erase()
    lower=BOX(s,L=R_saddle*2.5,W=R_saddle*2.0,H=sad_w+10.0).translate((0.0,0.0,z_sc-R_saddle))
    saddle.subtractFrom(lower);lower.erase()
    for z_bar in bar_z:
        bar_env=CYLINDER(s,R=r_bar,H=SPAN,O=0.0).rotateX(90.0).translate((0.0,SPAN/2.0,z_bar))
        saddle.subtractFrom(bar_env);bar_env.erase()
    for sy in (-1.0,1.0):
        post_env=CYLINDER(s,R=r_post,H=SH+4.0,O=0.0).translate((0.0,sy*SPAN/2.0,-SH-2.0))
        saddle.subtractFrom(post_env);post_env.erase()
    # Round stops sit in a machined notch against the actual saddle; trim to eliminate penetration.
    for angle in (-50.0,0.0,50.0):
        a=radians(angle);rr=R_saddle+T*0.65
        yr=rr*sin(a);zr=z_sc+rr*cos(a)
        stop=CYLINDER(s,R=T*0.75,H=sad_w+T*4.0,O=0.0).rotateY(90.0).translate((-(sad_w/2.0+T*2.0),yr,zr))
        stop.subtractFrom(saddle)
        for z_bar in bar_z:
            env=CYLINDER(s,R=r_bar,H=SPAN,O=0.0).rotateX(90.0).translate((0.0,SPAN/2.0,z_bar))
            stop.subtractFrom(env);env.erase()
        for sy in (-1.0,1.0):
            env=CYLINDER(s,R=r_post,H=SH+4.0,O=0.0).translate((0.0,sy*SPAN/2.0,-SH-2.0))
            stop.subtractFrom(env);env.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('SH', (0.0, 0.0, 0.0), (0.0, 0.0, -SH))
