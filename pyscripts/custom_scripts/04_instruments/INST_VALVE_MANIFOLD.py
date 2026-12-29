# -*- coding: utf-8 -*-
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass

from aqa.math import *
from varmain.primitiv import *
from varmain.var_basic import *
from varmain.custom import *

@activate(Group="Instrument",
          TooltipShort=u"差压变送器阀组 (IEC 61518)",
          TooltipLong=u"IEC 61518 标准 54mm 中心距差压变送器三阀组/五阀组，含锻钢阀块、顶部腰形仪表安装法兰台、底部双过程六角接头、左右隔离针阀、前侧平衡针阀及后侧排污堵头",
          LengthUnit="mm",
          Ports="4",
          FirstPortEndtypes="THD")
@group("MainDimensions", TooltipLong=u"IEC 61518 仪表阀组中心距、阀块外形及手柄包络尺寸")
@param(D=LENGTH, TooltipShort=u"接口外径", TooltipLong=u"过程接口管外径参考 D (mm)")
@param(C_DIST=LENGTH, TooltipShort=u"接口中心距", TooltipLong=u"IEC 61518 双过程/仪表接口中心距 (mm, 标准 54.0)", Ask4Dist=True)
@param(L_BODY=LENGTH, TooltipShort=u"阀块长度", TooltipLong=u"锻钢阀块 X 向总长 (mm)")
@param(W_BODY=LENGTH, TooltipShort=u"阀块宽度", TooltipLong=u"锻钢阀块 Y 向厚度 (mm)")
@param(H_BODY=LENGTH, TooltipShort=u"端面总高", TooltipLong=u"底部过程接口端面至顶部变送器安装面高度 (mm)", Ask4Dist=True)
@param(L_HANDLE=LENGTH, TooltipShort=u"阀杆伸出长", TooltipLong=u"侧面隔离阀盖至 T 型手柄中心伸出长度 (mm)")
def INST_VALVE_MANIFOLD(
    s,
    D=21.3,
    C_DIST=54.0,
    L_BODY=108.0,
    W_BODY=38.0,
    H_BODY=64.0,
    L_HANDLE=58.0,
    ID=u"INST_VALVE_MANIFOLD",
    **kw
):
    u"""IEC 61518 差压变送器阀组 (Port 1/2 底部过程口 Z=0 朝 -Z, Port 3/4 顶部仪表口 Z=H_BODY 朝 +Z, 间距 C_DIST=54mm)。"""
    D = max(12.0, float(D))
    C_DIST = max(36.0, float(C_DIST))
    L_BODY = max(C_DIST + 36.0, float(L_BODY))
    W_BODY = max(28.0, float(W_BODY))
    H_BODY = max(44.0, float(H_BODY))
    L_HANDLE = max(38.0, float(L_HANDLE))

    half_c = C_DIST / 2.0
    boss_h = 12.0
    pad_h = 10.0
    block_h = max(24.0, H_BODY - boss_h - pad_h)
    z_block_bot = boss_h
    z_block_top = z_block_bot + block_h

    # 1. 主锻钢矩形阀块 + 底部双过程接头凸台 (Z=0 精确贴合 Port 1/2)
    o_main = CORNERBOX(s, L=L_BODY, W=W_BODY, H=block_h + 2.0).translate((-L_BODY / 2.0, -W_BODY / 2.0, z_block_bot - 1.0))

    boss_r = max(13.0, min(half_c - 6.0, D * 0.68))
    for sx in (-1.0, 1.0):
        o_boss = CYLINDER(s, R=boss_r, H=boss_h + 2.0, O=0.0).translate((sx * half_c, 0.0, 0.0))
        o_main.uniteWith(o_boss)
        o_boss.erase()

    # 2. 顶部 IEC 61518 仪表法兰安装台 (Z=H_BODY 精确贴合 Port 3/4)
    pad_l = max(C_DIST + 38.0, L_BODY * 0.92)
    pad_w = max(W_BODY + 8.0, 44.0)
    o_pad = CORNERBOX(s, L=pad_l, W=pad_w, H=pad_h + 2.0).translate((-pad_l / 2.0, -pad_w / 2.0, z_block_top - 2.0))
    o_main.uniteWith(o_pad)
    o_pad.erase()

    # 3. 左右双侧隔离针阀 (阀盖 + 阀杆 + T 型手柄, 沿 ±X)
    z_v_mid = z_block_bot + block_h * 0.50
    bon_l = L_HANDLE * 0.52
    stem_l = L_HANDLE * 0.48
    tbar_l = max(56.0, W_BODY * 1.45)

    for sx in (-1.0, 1.0):
        x_start = sx * (L_BODY / 2.0 - 2.0)
        x_bon_end = sx * (L_BODY / 2.0 + bon_l)
        x_tip = sx * (L_BODY / 2.0 + L_HANDLE)
        x_b0 = min(x_start, x_bon_end)
        o_bon = CYLINDER(s, R=12.0, H=abs(x_bon_end - x_start), O=0.0).rotateY(90.0).translate((x_b0, 0.0, z_v_mid))
        o_main.uniteWith(o_bon)
        o_bon.erase()

        x_s0 = min(x_bon_end - sx * 2.0, x_tip)
        o_st = CYLINDER(s, R=5.5, H=stem_l + 2.0, O=0.0).rotateY(90.0).translate((x_s0, 0.0, z_v_mid))
        o_main.uniteWith(o_st)
        o_st.erase()

        o_th = CYLINDER(s, R=6.5, H=tbar_l, O=0.0).rotateX(-90.0).translate((x_tip, -tbar_l / 2.0, z_v_mid))
        o_main.uniteWith(o_th)
        o_th.erase()

    # 4. 前侧 (+Y) 平衡针阀 + T 型手柄
    y_eq_bon = W_BODY / 2.0 + bon_l * 0.85
    y_eq_tip = W_BODY / 2.0 + L_HANDLE * 0.88
    o_eq_bon = CYLINDER(s, R=11.0, H=bon_l * 0.85 + 2.0, O=0.0).rotateX(-90.0).translate((0.0, W_BODY / 2.0 - 2.0, z_v_mid))
    o_main.uniteWith(o_eq_bon)
    o_eq_bon.erase()

    o_eq_st = CYLINDER(s, R=5.0, H=y_eq_tip - y_eq_bon + 4.0, O=0.0).rotateX(-90.0).translate((0.0, y_eq_bon - 2.0, z_v_mid))
    o_main.uniteWith(o_eq_st)
    o_eq_st.erase()

    o_eq_th = CYLINDER(s, R=6.0, H=tbar_l * 0.90, O=0.0).rotateY(90.0).translate((-tbar_l * 0.45, y_eq_tip, z_v_mid))
    o_main.uniteWith(o_eq_th)
    o_eq_th.erase()

    # 5. 后侧 (-Y) 双排污/校验堵头
    for sx in (-1.0, 1.0):
        o_plug = CYLINDER(s, R=8.0, H=16.0, O=0.0).rotateX(-90.0).translate((sx * half_c, -W_BODY / 2.0 - 14.0, z_v_mid))
        o_main.uniteWith(o_plug)
        o_plug.erase()

    o_main.setColor(253)
    s.setPoint((-half_c, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((half_c, 0.0, 0.0), (0.0, 0.0, -1.0))
    s.setPoint((-half_c, 0.0, H_BODY), (0.0, 0.0, 1.0))
    s.setPoint((half_c, 0.0, H_BODY), (0.0, 0.0, 1.0))
    s.setLinearDimension('C_DIST', (-half_c, 0.0, 0.0), (half_c, 0.0, 0.0))
    s.setLinearDimension('H_BODY', (0.0, 0.0, 0.0), (0.0, 0.0, H_BODY))
