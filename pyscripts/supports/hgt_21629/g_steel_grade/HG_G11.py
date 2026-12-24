# -*- coding: utf-8 -*-
# HG/T 21629-2021 G11 混凝土上生根的悬臂架（图 C.7-11）
# 严格遵循 plant3d-python-cad-generator 规范：全部 CYLINDER 使用 O=0.0 并显式差集挖孔。
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="混凝土上生根的悬臂架", TooltipLong="HG/T 21629-2021 G11 混凝土上生根的悬臂架 图C.7-11", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="支承管道外径")
@param(L=LENGTH, TooltipShort="悬臂长", TooltipLong="悬臂挑出总长度", Ask4Dist=True)
@param(SH=LENGTH, TooltipShort="截面高", TooltipLong="悬臂根部高度或立柱高")
@param(B=LENGTH, TooltipShort="截面宽", TooltipLong="型钢截面宽度")
@param(T=LENGTH, TooltipShort="板厚", TooltipLong="型钢腹板/翼缘厚度")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def HG_G11(s, D=114.3, L=750.0, SH=600.0, B=100.0, T=10.0, ID=u"G11", **kw):
    D = float(D); L = float(L); SH = float(SH); B = float(B); T = float(T)
    if D < 15.0: D = 15.0
    if B < 40.0: B = 80.0
    if T < 4.0: T = 8.0
    if L < 120.0: L = 300.0
    if SH < 80.0: SH = 200.0
    R1 = D / 2.0
    z_arm = -(R1 + B / 2.0)
    o1 = BOX(s, L=L-T*0.8, W=B, H=T).translate((0.0, -(L-T*0.8)/2.0, z_arm))
    o_f1 = BOX(s, L=L-T*0.8, W=T, H=B).translate((0.0, -(L-T*0.8)/2.0, z_arm + B / 2.0 - T / 2.0))
    o_f2 = BOX(s, L=L-T*0.8, W=T, H=B).translate((0.0, -(L-T*0.8)/2.0, z_arm - B / 2.0 + T / 2.0))
    o1.uniteWith(o_f1); o_f1.erase()
    o1.uniteWith(o_f2); o_f2.erase()
    o_root = BOX(s, L=T * 1.6, W=SH, H=B * 1.6).translate((0.0, -L, -(SH / 2.0)))
    # The brace connects the root front face and arm underside, with mitered ends.
    y0=-L+T*0.8
    z1=-(R1+B)
    z0=z1-(SH+z1)*0.60
    y1=-L+L*0.58
    dy=y1-y0;dz=z1-z0
    theta=degrees(atan2(dz,dy))
    brace_w=min(B*0.45,(z1-z0)*0.5)
    extended=sqrt(dy*dy+dz*dz)+brace_w*3.0
    o_brace=BOX(s,L=extended,W=brace_w,H=T).rotateX(theta).translate((0.0,(y0+y1)/2.0,(z0+z1)/2.0))
    size=4.0*(L+SH+B)
    cut=BOX(s,L=size,W=size,H=B*3.0).translate((0.0,y0-size/2.0,0.0))
    o_brace.subtractFrom(cut);cut.erase()
    cut=BOX(s,L=size,W=size,H=B*3.0).translate((0.0,0.0,z1+size/2.0))
    o_brace.subtractFrom(cut);cut.erase()
    # Root plate and diagonal remain separately modeled at mating faces.
    # Anchor bolts and nuts are independent parts; each shaft has a coaxial clearance hole.
    y_back=-L-T*0.8
    anchor_r=T*0.8
    nut_h=T*0.8
    for sz_b in (-(SH*0.32),-(SH*0.68)):
        for sx_b in (-B*0.65,B*0.65):
            hole=CYLINDER(s,R=anchor_r+0.5,H=T*1.6+4.0,O=0.0).rotateX(-90.0).translate((sx_b,y_back-2.0,sz_b))
            o_root.subtractFrom(hole);hole.erase()
            anc=CYLINDER(s,R=anchor_r,H=B*1.2+T*1.6+nut_h,O=0.0).rotateX(-90.0).translate((sx_b,y_back-B*1.2,sz_b))
            nut=CYLINDER(s,R=T*1.2,H=nut_h,O=0.0)
            af=T*1.2*1.7320508075688772
            for ang in (0.0,60.0,120.0):
                tool=BOX(s,L=af,W=nut_h+2.0,H=af*2.0).translate((0.0,0.0,nut_h/2.0)).rotateZ(ang)
                nut.intersectWith(tool);tool.erase()
            bore=CYLINDER(s,R=anchor_r,H=nut_h+2.0,O=0.0).translate((0.0,0.0,-1.0))
            nut.subtractFrom(bore);bore.erase()
            nut.rotateX(-90.0).translate((sx_b,y0,sz_b))
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('L', (0.0, 0.0, 0.0), (0.0, -L, 0.0))
