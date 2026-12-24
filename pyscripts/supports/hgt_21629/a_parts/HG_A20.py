# -*- coding: utf-8 -*-
# HG/T 21629-2021 A20 不保温立管用3螺栓管夹（图 C.1-20）
# 严格遵循 plant3d-python-cad-generator 规范：全部 CYLINDER 使用 O=0.0 并显式差集挖孔。
from __future__ import division
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="不保温立管用3螺栓管夹", TooltipLong="HG/T 21629-2021 A20 不保温立管用3螺栓管夹 图C.1-20", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="管道外径")
@param(H=LENGTH, TooltipShort="螺栓跨距", TooltipLong="管心至螺栓孔中心距离", Ask4Dist=True)
@param(B=LENGTH, TooltipShort="板宽", TooltipLong="管夹扁钢宽度")
@param(T=LENGTH, TooltipShort="板厚", TooltipLong="管夹扁钢厚度")
@param(d=LENGTH, TooltipShort="螺栓径", TooltipLong="夹紧/悬吊螺栓直径")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def HG_A20(s, D=114.3, H=113.9, B=38.4, T=8.0, d=12.0, ID=u"A20", **kw):
    D = float(D); H = float(H); B = float(B); T = float(T); d = float(d)
    if D < 15.0: D = 15.0
    if T < 4.0: T = 6.0
    if B < 25.0: B = 40.0
    if d < 8.0: d = 12.0
    R1 = D / 2.0; R2 = R1 + T
    if H < (R1 + d * 3.2): H = R1 + d * 4.2
    gap = max(10.0, d * 1.1)
    # Two real clamp halves. Each half is cut and drilled on its own.
    halves=[]
    up_h=(H+d*1.6)-R1
    low_h=d*3.0
    for sign in (-1.0,1.0):
        half=CYLINDER(s,R=R2,H=B,O=0.0).rotateY(90.0).translate((-B/2.0,0.0,0.0))
        keep=BOX(s,L=R2,W=2.0*R2+4.0,H=B+4.0).translate((0.0,sign*(R2/2.0+gap/2.0),0.0))
        half.intersectWith(keep);keep.erase()
        inner=CYLINDER(s,R=R1,H=B+4.0,O=0.0).rotateY(90.0).translate((-B/2.0-2.0,0.0,0.0))
        half.subtractFrom(inner);inner.erase()
        sy=sign*(gap/2.0+T/2.0)
        upper=BOX(s,L=T,W=up_h,H=B).translate((0.0,sy,R1+up_h/2.0-3.0))
        lower=BOX(s,L=T,W=low_h,H=B).translate((0.0,sy,-(R1+low_h/2.0-3.0)))
        half.uniteWith(upper);upper.erase()
        half.uniteWith(lower);lower.erase()
        clear=CYLINDER(s,R=R1,H=B+4.0,O=0.0).rotateY(90.0).translate((-B/2.0-2.0,0.0,0.0))
        half.subtractFrom(clear);clear.erase()
        halves.append(half)
    def make_hex(af, height):
        prism = CYLINDER(s, R=af/1.7320508075688772, H=height, O=0.0)
        for ang in (0.0, 60.0, 120.0):
            tool = BOX(s, L=af, W=height+2.0, H=af*2.0).translate((0.0, 0.0, height/2.0)).rotateZ(ang)
            prism.intersectWith(tool); tool.erase()
        return prism
    def attach_fastener(x, y, z, axis_y=False):
        # Nominal hex fastener display dimensions; actual standard sizes use the catalog table.
        grip=gap+2.0*T
        nh=d*0.8
        hh=d*0.65
        af=d*1.5
        def place(obj, offset):
            if axis_y:
                return obj.rotateX(-90.0).translate((x,y+offset,z))
            return obj.translate((x,y,z+offset))
        hole=place(CYLINDER(s, R=d/2.0+0.5, H=grip+2.0, O=0.0), -grip/2.0-1.0)
        for half in halves:half.subtractFrom(hole)
        hole.erase()
        bolt=CYLINDER(s,R=d/2.0,H=grip+nh+d*0.15,O=0.0)
        head=make_hex(af,hh).translate((0.0,0.0,-hh))
        bolt.uniteWith(head); head.erase()
        place(bolt,-grip/2.0)
        bolt.setColor(254)
        nut=make_hex(af,nh)
        bore=CYLINDER(s,R=d/2.0+0.05,H=nh+2.0,O=0.0).translate((0.0,0.0,-1.0))
        nut.subtractFrom(bore); bore.erase()
        place(nut,grip/2.0)
        nut.setColor(254)
    for zb in (R1+d*1.5,H,-(R1+d*1.5)):
        attach_fastener(0.0,0.0,zb,True)
    for half in halves:half.setColor(252)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('H', (0.0, 0.0, 0.0), (0.0, 0.0, H))
