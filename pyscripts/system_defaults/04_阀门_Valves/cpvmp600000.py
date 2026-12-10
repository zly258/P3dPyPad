# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *
from aqa.math import *
from varmain.flangesub.cpflo import *
from varmain.valvsub.cpvmp600sub.cpvmp600_util import *


@activate(Group="Support", TooltipShort="CPVMP600000", TooltipLong="CPVMP600000", LengthUnit="mm", Ports=1)
@group("MainDimensions")
@param(D1=LENGTH, TooltipShort="D1")
@param(D2=LENGTH, TooltipShort="D2")
@param(D3=LENGTH, TooltipShort="D3")
@param(D4=LENGTH, TooltipShort="D4")
@param(D5=LENGTH, TooltipShort="D5")
@param(D6=LENGTH, TooltipShort="D6")
@param(L1=LENGTH, TooltipShort="L1")
@param(L2=LENGTH, TooltipShort="L2")
@param(L3=LENGTH, TooltipShort="L3")
@param(L4=LENGTH, TooltipShort="L4")
@param(L5=LENGTH, TooltipShort="L5")
@param(L6=LENGTH, TooltipShort="L6")
@param(H1=LENGTH, TooltipShort="H1")
@param(H2=LENGTH, TooltipShort="H2")
@param(H3=LENGTH, TooltipShort="H3")
@param(H4=LENGTH, TooltipShort="H4")
@param(H5=LENGTH, TooltipShort="H5")
@param(H6=LENGTH, TooltipShort="H6")
@param(W1=LENGTH, TooltipShort="W1")
@param(W2=LENGTH, TooltipShort="W2")
@param(W3=LENGTH, TooltipShort="W3")
@param(W4=LENGTH, TooltipShort="W4")
@param(W5=LENGTH, TooltipShort="W5")
@param(W6=LENGTH, TooltipShort="W6")
@param(D=LENGTH, TooltipShort="D")
@param(L12=LENGTH, TooltipShort="L12")
@param(L23=LENGTH, TooltipShort="L23")
@param(A1=ANGLE, TooltipShort="A1")
@param(A2=ANGLE, TooltipShort="A2")
@param(OF=LENGTH, TooltipShort="OF")
@param(B1=LENGTH, TooltipShort="B1")
@param(B2=LENGTH, TooltipShort="B2")
@param(B3=LENGTH, TooltipShort="B3")
@param(B4=LENGTH, TooltipShort="B4")
@param(B5=LENGTH, TooltipShort="B5")
@param(B6=LENGTH, TooltipShort="B6")
@param(ID=STRING, TooltipShort="组件标识")
def CPVMP600000(s, D1=114.3, D2=0.0, D3=0.0, D4=0.0, D5=0.0, D6=0.0, L1=175.0, L2=0.0, L3=0.0, L4=0.0, L5=0.0, L6=0.0, H1=220.0, H2=0.0, H3=0.0, H4=0.0, H5=0.0, H6=0.0, W1=0.0, W2=0.0, W3=0.0, W4=0.0, W5=0.0, W6=0.0, D=200.0, L12=0.0, L23=0.0, A1=0.0, A2=0.0, OF=-1.0, B1=22.0, B2=0.0, B3=0.0, B4=0.0, B5=0.0, B6=0.0, ID='CPVMP600000', **kw):
    oC = CPVMP600_MakeBody(s, D1=D1, L1=L1, H1=H1, B1=B1, W1=W1, A1=0, D2=D2, L2=L2, H2=H2, B2=B2, W2=W2, A2=180, M2=1, D3=D3, L3=L3, H3=H3, B3=B3, W3=W3, A3=A1, D4=D4, L4=L4, H4=H4, B4=B4, W4=W4, A4=A1 + 180, M4=1, D5=D5, L5=L5, H5=H5, B5=B5, W5=W5, A5=A2, D6=D6, L6=L6, H6=H6, B6=B6, W6=W6, A6=A2 + 180, M6=1, D=D, L12=L12, L23=L23, OF=OF)
