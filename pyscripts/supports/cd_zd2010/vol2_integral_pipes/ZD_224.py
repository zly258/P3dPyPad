# -*- coding: utf-8 -*-
# CD-ZD2010 224 立管焊接吊(支)座（竖直立管沿 Z 轴！立管左右两侧对称焊接水平底板 + 上部三角形竖向肋板）
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="224立管焊接吊座", TooltipLong="CD-ZD2010 224 立管焊接吊（支）座", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="立管外径 OD")
@param(L=LENGTH, TooltipShort="外挑距", TooltipLong="管心至单侧吊点跨距", Ask4Dist=True)
@param(H=LENGTH, TooltipShort="肋板高", TooltipLong="上部三角形加劲肋高度 A")
@param(W=LENGTH, TooltipShort="底板宽", TooltipLong="水平承重底板宽度 B")
@param(d=LENGTH, TooltipShort="吊孔径", TooltipLong="吊杆螺栓孔径 D")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def ZD_224(s, D=219.0, L=395.0, H=328.0, W=120.0, d=22.0, ID=u"ZD_224", **kw):
    D = float(D); L = float(L); H = float(H); W = float(W); d = float(d)
    if D < 30.0: D = 30.0
    if d < 12.0: d = 12.0
    R1 = D / 2.0
    if W < d * 2.8: W = d * 3.5
    if H < 120.0: H = 200.0
    if L <= R1 + d * 2.5 + 30.0: L = R1 + d * 4.5 + 80.0
    t_pl = max(12.0, d * 0.6)
    t_rib = max(10.0, d * 0.45)

    span = L + 1.8*d
    rib_end = L-d*1.3
    # Form two matching supports about the pipe; the plate and rib are individually welded parts.
    for sy in (-1.0,1.0):
        plate = BOX(s,L=span,W=t_pl,H=W).translate((0.0,span/2.0,-t_pl/2.0))
        rib = BOX(s,L=rib_end,W=H,H=t_rib).translate((0.0,rib_end/2.0,H/2.0))
        a=degrees(atan2(H,rib_end)); size=4.0*(span+H+t_pl)
        cut=BOX(s,L=size,W=size,H=t_rib*3.0).rotateX(-a).translate((0.0,rib_end/2.0+sin(radians(a))*size/2.0,H/2.0+cos(radians(a))*size/2.0))
        rib.subtractFrom(cut);cut.erase()
        parts=[plate,rib]
        # Each hole has its own coaxial independent threaded rod and nut; rib ends before holes.
        for sx in (-1.0,1.0):
            xh=sx*W*0.28
            hole=CYLINDER(s,R=d/2.0,H=t_pl+4.0,O=0.0).translate((xh,L,-t_pl-2.0))
            plate.subtractFrom(hole);hole.erase()
            rod_r=d*0.41
            rod=CYLINDER(s,R=rod_r,H=H*0.95+t_pl+d,O=0.0).translate((xh,L,-t_pl-d))
            nut=CYLINDER(s,R=d*0.74,H=d*0.6,O=0.0).translate((xh,L,-t_pl-d*0.6))
            bore=CYLINDER(s,R=rod_r,H=d*0.6+2.0,O=0.0).translate((xh,L,-t_pl-d*0.6-1.0))
            nut.subtractFrom(bore);bore.erase()
            parts.extend((rod,nut))
        for part in (plate,rib):
            host=CYLINDER(s,R=R1,H=2.0*(H+t_pl+20.0),O=0.0).translate((0.0,0.0,-H-t_pl-20.0))
            part.subtractFrom(host);host.erase()
        for part in parts:
            if sy<0:part.rotateZ(180.0)
            part.rotateY(90.0)
    def _pipe_local(p):
        return (p[2], p[1], -p[0])
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('L', _pipe_local((0.0, 0.0, 0.0)), _pipe_local((0.0, L, 0.0)))
