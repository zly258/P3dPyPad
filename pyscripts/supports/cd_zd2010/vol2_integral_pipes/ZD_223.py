# -*- coding: utf-8 -*-
# CD-ZD2010 223 立管焊接支座（竖直立管沿 Z 轴！水平支承托板 + 直角三角形竖向加劲肋板）
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="223立管焊接支座", TooltipLong="CD-ZD2010 223 立管焊接支座", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="立管外径 OD")
@param(L=LENGTH, TooltipShort="外挑长", TooltipLong="支座外挑跨长", Ask4Dist=True)
@param(H=LENGTH, TooltipShort="肋板高", TooltipLong="三角形加劲肋板高度 A")
@param(W=LENGTH, TooltipShort="托板宽", TooltipLong="水平托板宽度 B")
@param(T=LENGTH, TooltipShort="板厚", TooltipLong="钢板厚度")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def ZD_223(s, D=159.0, L=320.0, H=240.0, W=120.0, T=14.0, ID=u"ZD_223", **kw):
    D = float(D); L = float(L); H = float(H); W = float(W); T = float(T)
    if D < 25.0: D = 25.0
    if T < 6.0: T = 6.0
    if T > 28.0: T = 14.0
    R1 = D / 2.0
    if W < 50.0: W = 80.0
    if W > D * 1.8 + 80.0: W = D * 0.85 + 40.0
    if H < 80.0: H = 180.0
    if H > 800.0: H = 260.0
    arm_l = L if L > R1 + 60.0 else (R1 + L + 120.0)
    if arm_l > R1 + 500.0: arm_l = R1 + 260.0

    # Horizontal support plate and triangular gusset in the construction frame.
    # Plate bottom and gusset top share z=-T. The sloping edge is a true triangle.
    o_plate = BOX(s, L=W, W=T, H=arm_l).translate((arm_l/2.0,0.0,-T/2.0))
    x0 = 0.0
    x1 = arm_l
    rib_h = H
    o_rib = BOX(s, L=T, W=rib_h, H=x1-x0).translate(((x0+x1)/2.0,0.0,-T-rib_h/2.0))
    a = degrees(atan2(rib_h,x1-x0))
    size = 4.0*(arm_l+rib_h+T)
    o_cut = BOX(s,L=T*3.0,W=size,H=size).rotateY(-a).translate(((x0+x1)/2.0+sin(radians(a))*size/2.0,0.0,-T-rib_h/2.0-cos(radians(a))*size/2.0))
    o_rib.subtractFrom(o_cut); o_cut.erase()
    # Both components are individually trimmed to the real pipe wall; no process pipe output.
    for part in (o_plate,o_rib):
        host = CYLINDER(s,R=R1,H=2.0*(H+T+20.0),O=0.0).translate((0.0,0.0,-H-T-20.0))
        part.subtractFrom(host); host.erase()
        part.rotateY(90.0)
    def _pipe_local(p):
        return (p[2], p[1], -p[0])
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('L', _pipe_local((0.0, 0.0, 0.0)), _pipe_local((arm_l, 0.0, 0.0)))
