# -*- coding: utf-8 -*-
"""Illustrative two-piece pipe clamp on a fabricated shoe. No host pipe model."""
import math
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
from p3d_cad_ext import hex_prism

@activate(Group="Support", TooltipShort="Pipe shoe showcase", TooltipLong="Illustrative split clamp on a fabricated pipe shoe", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(PIPE_OD=LENGTH, TooltipShort="Nominal pipe outside diameter")
def SHOWCASE_PIPE_SUPPORT(s, PIPE_OD=114.3, **kw):
    k=max(0.55,min(2.5,float(PIPE_OD)/114.3))
    def xyz(v):return tuple(float(i)*k for i in v)
    def col(o,i):
        o.setColor(i);return o
    def box(l,w,h,x,y,z):
        return CORNERBOX(s,L=l*k,W=w*k,H=h*k).translate(xyz((x,y,z)))
    def cyl(r,h,x,y,z,ax='z',bore=0):
        o=CYLINDER(s,R=r*k,H=h*k,O=0)
        if bore:
            c=CYLINDER(s,R=bore*k,H=(h+2)*k,O=0).translate((0,0,-k))
            o.subtractFrom(c);c.erase()
        if ax=='x':o.rotateY(90)
        return o.translate(xyz((x,y,z)))
    def cut(o,c):
        o.subtractFrom(c);c.erase()
    def join(o,c):
        o.uniteWith(c);c.erase()
    # Base plate with four drilled mounting holes; pipe runs along X above the shoe.
    base=box(236,156,12,-118,-78,0)
    for x in (-94,94):
        for y in (-55,55):cut(base,cyl(7,14,x,y,-1))
    col(base,252)
    for x in (-70,54):col(box(16,102,83,x,-51,12),253)
    col(box(170,16,83,-85,-8,12),253)
    # Lower saddle ring minus the upper half. Bore is 1 mm larger than host OD.
    ri=57.65;ro=65.65;zc=153.0
    for x in (-78,24):
        lower=cyl(ro,54,x,0,zc,'x',ri)
        cut(lower,box(58,144,77,x-2,-72,zc-2))
        # top and bottom halves have a 4 mm seam; bolt tabs remain visible.
        upper=cyl(ro,54,x,0,zc,'x',ri)
        cut(upper,box(58,144,77,x-2,-72,zc-75))
        for sy in (-1,1):
            y0=-99 if sy<0 else 59
            lo=box(54,40,8,x,y0,zc-10)
            up=box(54,40,8,x,y0,zc+2)
            for xx in (x+12,x+42):
                y=sy*83
                cut(lo,cyl(4.4,12,xx,y,zc-12))
                cut(up,cyl(4.4,12,xx,y,zc))
                # shank, two washers, bolt head and nut are separate geometry.
                col(cyl(4,30,xx,y,zc-13),253)
                col(cyl(7.5,2,xx,y,zc+10, bore=4.3),254)
                col(hex_prism(s,across_flats=12*k,h=5*k).translate(xyz((xx,y,zc+12))),253)
                col(cyl(7.5,2,xx,y,zc-12,bore=4.3),254)
                nut=hex_prism(s,across_flats=12*k,h=5*k).translate(xyz((xx,y,zc-17)))
                cut(nut,cyl(4.3,7,xx,y,zc-18));col(nut,253)
            join(lower,lo);join(upper,up)
        col(lower,153);col(upper,153)
    s.setPoint(xyz((0,0,zc)),(0,0,1))
    s.setLinearDimension('PIPE_OD',xyz((0,-57.15,zc)),xyz((0,57.15,zc)))
