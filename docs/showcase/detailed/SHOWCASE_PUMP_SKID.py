# -*- coding: utf-8 -*-
"""Illustrative pump skid for P3dPyPad visual modelling, not a vendor catalog."""
import math
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
from p3d_cad_ext import hex_prism

@activate(Group="Equipment", TooltipShort="Pump skid showcase", TooltipLong="Illustrative end-suction motor pump skid", LengthUnit="mm", Ports=2)
@group("MainDimensions")
@param(SIZE=LENGTH, TooltipShort="Nominal envelope scale", TooltipLong="Reference length 1000 mm; scales illustrative geometry")
def SHOWCASE_PUMP_SKID(s, SIZE=1000.0, **kw):
    k=max(0.4, min(3.0, float(SIZE)/1000.0))
    def xyz(v):return tuple(float(i)*k for i in v)
    def col(o,i):
        o.setColor(i)
        return o
    def tube(r,h,x,y,z,axis='z',bore=0):
        o=CYLINDER(s,R=r*k,H=h*k,O=0.0)
        if bore:
            c=CYLINDER(s,R=bore*k,H=(h+2)*k,O=0.0).translate((0,0,-k))
            o.subtractFrom(c);c.erase()
        if axis=='x':o.rotateY(90.0)
        if axis=='y':o.rotateX(-90.0)
        return o.translate(xyz((x,y,z)))
    def block(l,w,h,x,y,z):
        return CORNERBOX(s,L=l*k,W=w*k,H=h*k).translate(xyz((x,y,z)))
    def head(r,h,x,y,z,axis='z'):
        o=hex_prism(s,across_flats=1.73*r*k,h=h*k)
        if axis=='x':o.rotateY(90.0)
        return col(o.translate(xyz((x,y,z))),253)
    def flange(r,th,bore,n,pidx,x,y,z,axis):
        o=tube(r,th,x,y,z,axis,bore)
        for i in range(n):
            a=2*math.pi*(i+0.5)/n
            u,v=pidx*math.cos(a),pidx*math.sin(a)
            if axis=='x':c=tube(5,th+2,x-1,y+u,z+v,'x')
            else:c=tube(5,th+2,x+u,y+v,z-1,'z')
            o.subtractFrom(c);c.erase()
        return col(o,253)
    # Fabricated steel base with hollow side channels and four anchor plates.
    for yy in (-155,125):
        col(block(1000,30,14,-500,yy,0),252)
        col(block(1000,10,48,-500,yy+10,14),252)
        col(block(1000,30,14,-500,yy,62),252)
    for xx in (-475,-155,165,455):
        col(block(30,250,42,xx,-125,14),252)
    col(block(1000,310,12,-500,-155,76),253)
    for x in (-465,405):
        for y in (-195,135):
            pad=block(60,60,12,x,y,0)
            cutter=tube(7,14,x+30,y+20,-1)
            pad.subtractFrom(cutter);cutter.erase();col(pad,252)
    # Motor with end bells, longitudinal cooling fins and terminal box.
    z=225
    col(tube(88,264,-390,0,z,'x'),153)
    col(tube(98,28,-418,0,z,'x'),153)
    col(tube(98,20,-126,0,z,'x'),153)
    col(tube(73,14,-432,0,z,'x'),253)
    for i in range(18):
        a=2*math.pi*i/18
        # Rectangular radial fins, placed around the motor housing along the X axis.
        fin=CORNERBOX(s,L=220*k,W=7*k,H=17*k).translate(xyz((-368,-3.5,85)))
        fin.rotateX(math.degrees(a)).translate(xyz((0,0,z)));col(fin,153)
    for y in (-100,70):
        col(block(250,30,20,-390,y,88),153)
        # Webs run from the foot pad toward the motor shell, not floating.
        col(block(200,46,67,-365,-77 if y<0 else 31,108),153)
        for x in (-350,-175):head(9,6,x,y+15,108)
    col(block(90,83,45,-305,-41,310),153)
    col(block(96,89,8,-308,-44,355),253)
    for x in (-301,-218):
        for y in (-36,36):head(4,5,x,y,363)
    # Protected coupling between motor and bearing bracket.
    col(tube(25,150,-106,0,z,'x'),253)
    guard=tube(55,105,-100,0,z,'x',45)
    col(guard,33)
    # Two supports under guard.
    col(block(18,72,89,-94,-36,88),33)
    col(block(18,72,89,-8,-36,88),33)
    # Bearing bracket and pump casing.
    col(tube(63,82,10,0,z,'x'),153)
    col(tube(70,18,92,0,z,'x'),253)
    col(block(95,105,82,16,-52.5,88),153)
    body=tube(111,90,110,0,z,'x')
    # Discharge neck is attached to the upper casing by a conical transition.
    neck=CONE(s,R1=51*k,R2=37*k,H=72*k,E=0).translate(xyz((154,0,300)))
    body.uniteWith(neck);neck.erase()
    # Model a genuine axial opening and vertical discharge aperture.
    c=tube(35,94,108,0,z,'x');body.subtractFrom(c);c.erase()
    c=tube(27,150,154,0,224);body.subtractFrom(c);c.erase();col(body,153)
    col(tube(116,14,200,0,z,'x',35),253)
    for i in range(10):
        a=2*math.pi*i/10
        head(6,7,214,99*math.cos(a),z+99*math.sin(a),'x')
    col(tube(49,58,214,0,z,'x',35),153)
    flange(75,16,35,8,59,272,0,z,'x')
    col(tube(37,24,154,0,372,'z',27),153)
    flange(65,16,27,8,51,154,0,396,'z')
    for y in (-84,49):
        col(block(100,35,100,110,y,88),153)
        for x in (124,195):head(9,6,x,y+17.5,188)
    s.setPoint(xyz((288,0,z)),(1,0,0))
    s.setPoint(xyz((154,0,412)),(0,0,1))
    s.setLinearDimension('SIZE',xyz((-500,-155,0)),xyz((500,-155,0)))
