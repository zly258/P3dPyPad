# -*- coding: utf-8 -*-
# CD-ZD2010 225 加强立管焊接吊(支)座（竖直立管沿 Z 轴！左右对称焊接水平双槽钢横臂 + 顶部斜拉加强筋板）
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
@activate(Group="Support", TooltipShort="225加强立管吊座", TooltipLong="CD-ZD2010 225 加强立管焊接吊（支）座", LengthUnit="mm", Ports=1)
@group("MainDimensions", TooltipLong="主要尺寸参数")
@param(D=LENGTH, TooltipShort="管外径", TooltipLong="立管外径 OD")
@param(L=LENGTH, TooltipShort="外挑距", TooltipLong="管心至单侧吊点跨距", Ask4Dist=True)
@param(H=LENGTH, TooltipShort="总高", TooltipLong="加劲肋板高度 A")
@param(W=LENGTH, TooltipShort="横臂宽", TooltipLong="双槽钢横臂总宽 B")
@param(Rib_T=LENGTH, TooltipShort="筋厚", TooltipLong="顶部斜拉加强筋板厚度")
@param(d=LENGTH, TooltipShort="吊孔径", TooltipLong="吊杆螺栓孔径 D")
@param(ID=STRING, TooltipShort="位号", TooltipLong="部件位号")
def ZD_225(s, D=273.0, L=450.0, H=460.0, W=180.0, Rib_T=16.0, d=39.0, ID=u"ZD_225", **kw):
    D = float(D); L = float(L); H = float(H); W = float(W); Rib_T = float(Rib_T); d = float(d)
    if D < 40.0: D = 40.0
    if Rib_T < 8.0: Rib_T = 8.0
    if d < 14.0: d = 14.0
    R1 = D / 2.0
    if W < 100.0: W = 140.0
    if H < 160.0: H = 260.0
    if L <= R1 + d * 2.5 + 40.0: L = R1 + d * 4.5 + 100.0

    span=L+1.8*d
    ch_h=max(80.0,W*0.55);ch_w=max(42.0,W*0.28);ch_t=max(6.5,ch_h*0.085)
    xc_ch=min(W/2.0-ch_w/2.0,R1+ch_w*0.35)
    rib_h=max(80.0,H-ch_h)
    rib_end=L-d*1.3
    for sy in (-1.0,1.0):
        parts=[]
        # Each structural channel is a real C section with two flanges and its web.
        for sx in (-1.0,1.0):
            xc=sx*xc_ch
            beam=BOX(s,L=span,W=ch_h,H=ch_w).translate((xc,span/2.0,-ch_h/2.0))
            cavity=BOX(s,L=span+4.0,W=ch_h-2.0*ch_t,H=ch_w).translate((xc+sx*ch_t,span/2.0,-ch_h/2.0))
            beam.subtractFrom(cavity);cavity.erase()
            # Rib stands on the channel top flange, aligned over the web.
            xr=xc-sx*(ch_w/2.0-ch_t/2.0)
            rib=BOX(s,L=rib_end,W=rib_h,H=Rib_T).translate((xr,rib_end/2.0,rib_h/2.0))
            a=degrees(atan2(rib_h,rib_end));size=4.0*(span+rib_h+ch_h)
            cut=BOX(s,L=size,W=size,H=Rib_T*3.0).rotateX(-a).translate((xr,rib_end/2.0+sin(radians(a))*size/2.0,rib_h/2.0+cos(radians(a))*size/2.0))
            rib.subtractFrom(cut);cut.erase()
            parts.extend((beam,rib))
        # Local cross plate on the channel tops. It starts beyond the ribs and carries the hole.
        pad_len=2.4*d
        pad=BOX(s,L=pad_len,W=ch_t,H=W).translate((0.0,L,ch_t/2.0))
        hole=CYLINDER(s,R=d/2.0,H=ch_t+4.0,O=0.0).translate((0.0,L,-2.0))
        pad.subtractFrom(hole);hole.erase();parts.append(pad)
        for part in parts:
            host=CYLINDER(s,R=R1,H=2.0*(H+ch_h+20.0),O=0.0).translate((0.0,0.0,-H-ch_h-20.0))
            part.subtractFrom(host);host.erase()
            if sy<0:part.rotateZ(180.0)
            part.rotateY(90.0)
    def _pipe_local(p):
        return (p[2], p[1], -p[0])
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setLinearDimension('L', _pipe_local((0.0, 0.0, 0.0)), _pipe_local((0.0, L, 0.0)))
