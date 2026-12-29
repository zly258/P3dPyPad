# -*- coding: utf-8 -*-
from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Reducer", FirstPortEndtypes="BV", TooltipShort=u"玻璃钢GRUP/GRVE偏心异径管", TooltipLong=u"HG/T 21633-2024图5.4.1(b)与表5.4.2玻璃钢GRUP与GRVE偏心异径管，平底偏心过渡，长L，壁厚T。", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(D=LENGTH, TooltipShort=u"大端公称直径D", TooltipLong=u"大端内径，必须大于D1")
@param(D1=LENGTH, TooltipShort=u"小端公称直径D1", TooltipLong=u"小端内径，必须大于0")
@param(L=LENGTH, TooltipShort=u"异径管长度L", TooltipLong=u"偏心锥段长度，必须大于0", Ask4Dist=True)
@param(T=LENGTH, TooltipShort=u"最小壁厚T", TooltipLong=u"异径管最小壁厚，必须大于0")
def FRP_GRUP_ECC_REDUCER(s, D=65.0, D1=50.0, L=37.5, T=3.5, ID="FRP_GRUP_ECC_REDUCER", **kw):
    d_big = float(D)
    d_sm = float(D1)
    length = float(L)
    thk = float(T)
    if d_big <= d_sm:
        d_big = d_sm + 15.0
    if thk <= 0.5:
        thk = 3.5
    if length <= 5.0:
        length = 37.5
    r1_in = d_big / 2.0
    r1_out = r1_in + thk
    r2_in = d_sm / 2.0
    r2_out = r2_in + thk
    ecc = r1_in - r2_in
    # CONE along +Z with top center shifted +X by ecc; rotateY(90) maps +Z->+X and +X->-Z (flat bottom!)
    co = CONE(s, R1=r1_out, R2=r2_out, H=length, E=ecc).rotateY(90.0).translate((-length / 2.0, 0.0, 0.0))
    ci = CONE(s, R1=r1_in, R2=r2_in, H=length + 0.4, E=ecc).rotateY(90.0).translate((-length / 2.0 - 0.2, 0.0, 0.0))
    co.subtractFrom(ci)
    ci.erase()
    co.setColor(97)
    s.setPoint((-length / 2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    s.setPoint((length / 2.0, 0.0, -ecc), (1.0, 0.0, 0.0))
    s.setLinearDimension("L", (-length / 2.0, 0.0, -r1_out), (length / 2.0, 0.0, -r1_out))
    s.setLinearDimension("D", (-length / 2.0, 0.0, -r1_in), (-length / 2.0, 0.0, r1_in))
    s.setLinearDimension("D1", (length / 2.0, 0.0, -ecc - r2_in), (length / 2.0, 0.0, -ecc + r2_in))
