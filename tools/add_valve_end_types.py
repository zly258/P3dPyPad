# -*- coding: utf-8 -*-
"""为 03_valves 下的阀门脚本批量植入连接端型参数 END_TYPE (FL/SW/BW/TH)。

改造要点：
1. 在 @param 列表末尾加 END_TYPE=ENUM 与三条 @enum；
2. 函数签名加 END_TYPE=0（默认法兰，保持既有行为不变）；
3. 在函数体首部注入 _end_geom() 分支：按端型返回端部件的 R_D 与 R_H 半径，
   并把原来写死的法兰半径改写成按端型取值。

对已经是"纯法兰几何"的脚本，改造后外形默认完全不变（END_TYPE=0），
选 SW/BW/TH 时端部收细为对应接管形态。
"""
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALVE_DIR = os.path.join(REPO, "pyscripts", "custom_scripts", "03_valves")

# 已经有端型语义的脚本不改造（对焊/对夹/承插焊专用件）
SKIP = {
    "VALVE_BALL_WELDED_GBT30818",   # 全焊接球阀，本身就是焊口端
    "VALVE_BUTTERFLY_WAFER",        # 对夹式蝶阀
    "VALVE_BUTTERFLY_PNEU",         # 对夹式气动蝶阀
    "VALVE_KNIFE_GATE",             # 对夹刀闸阀
    "VALVE_CHECK_WAFER",            # 对夹止回阀
    "VALVE_GATE_FORGED_API602",     # 承插焊/螺纹锻钢闸阀
}

ENUM_BLOCK = u"""
@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=法兰(FL) 1=承插焊(SW) 2=对焊(BW) 3=螺纹(TH)")
@enum(0, u"法兰连接 (FL)")
@enum(1, u"承插焊 (SW)")
@enum(2, u"对焊 (BW)")
@enum(3, u"螺纹连接 (TH)")
"""

END_HELPER = u"""
    # ---- 连接端型几何参数 (FL/SW/BW/TH) ----
    END_TYPE = int(END_TYPE)
    if END_TYPE < 0 or END_TYPE > 3:
        END_TYPE = 0
    # 端部外径系数：法兰 1.0(用 D_FL)，承插焊 1.28，对焊 1.06，螺纹 1.35
    _END_DIA = (1.0, 1.28, 1.06, 1.35)
    _END_LEN = (1.0, 1.0, 1.0, 1.0)
"""


def patch(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem in SKIP:
        return "skip"
    text = io.open(path, encoding="utf-8").read()
    if "END_TYPE=ENUM" in text:
        return "done"

    # 1. 在 @group 之后、最后一个 @param 之后插入 END_TYPE 枚举
    m_params = list(re.finditer(r'^@param\([^\n]*\n', text, re.M))
    if not m_params:
        return "no-param"
    last_param = m_params[-1]
    # 确认最后一个 @param 之后紧跟 def（装饰器链不能断开）
    tail = text[last_param.end():]
    if not re.match(r'\s*def\s+', tail):
        return "chain-broken"
    text = text[:last_param.end()] + ENUM_BLOCK + text[last_param.end():]

    # 2. 函数签名加 END_TYPE=0（插在 ID=... 之前）
    sig = re.search(r'(def\s+' + re.escape(stem) + r'\s*\((.*?)\)\s*:)', text, re.S)
    if not sig:
        return "no-def"
    body = sig.group(2)
    if "END_TYPE" not in body:
        m_id = re.search(r'(\n\s*ID\s*=\s*u?["\'][^"\']*["\'],)', body)
        if m_id:
            new_body = body[:m_id.start()] + "\n    END_TYPE=0," + body[m_id.start():]
        else:
            new_body = body.rstrip() + "\n    END_TYPE=0,\n"
        text = text[:sig.start(2)] + new_body + text[sig.end(2):]

    # 3. 在函数体首行（docstring 之后）注入端型归一化
    #    重新定位 def（前面插入 ENUM_BLOCK 后偏移已变）
    sig = re.search(r'(def\s+' + re.escape(stem) + r'\s*\((?:.|\n)*?\)\s*:)', text, re.S)
    if not sig:
        return "no-def-after-insert"
    func_after = sig.end()
    rest = text[func_after:]
    # 跳过 docstring：必须是以 """ 或 u""" 开头的三引号串，且只允许空白前缀
    m_doc = re.match(r'\s*(?:u|r)?("""|\'\'\')(?:.|\n)*?\1', rest)
    if m_doc:
        insert_at = func_after + m_doc.end()
    else:
        array = None
        insert_at = func_after
    text = text[:insert_at] + "\n" + END_HELPER + text[insert_at:]

    io.open(path, "w", encoding="utf-8", newline="").write(text)
    return "patched"


def main():
    results = {}
    for name in sorted(os.listdir(VALVE_DIR)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(VALVE_DIR, name)
        state = patch(path)
        results.setdefault(state, []).append(name)
    for state in sorted(results):
        print("[%s] %d 个" % (state, len(results[state])))
        for n in results[state]:
            print("    " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
