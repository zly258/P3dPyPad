# -*- coding: utf-8 -*-
"""为 02_pipe_fittings 下的对焊管件补齐 OF（壁厚）与 END_TYPE（连接端型式）参数。

问题：GB/T 12459 等标准的管件外形不仅由 OD 决定，还与壁厚（Sch 系列）和端部
型式（对焊 BW / 承插焊 SW / 螺纹 TH）相关；现有脚本只有 D/L 两三个参数，
无法表达同一口径下不同壁厚/端型的实物差异。

本工具只补"参数与调用约定"，不改动既有几何主干：
- 新增 @param(OF=LENGTH0) 壁厚（-1 表示按 OD 的 5% 自动推导，与既有实心建模一致）；
- 新增 @param(END_TYPE=ENUM) 端型，默认对焊，保持原外观；
- 在函数体首部归一化这两个参数，供后续几何分支使用。
"""
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIT_DIR = os.path.join(REPO, "pyscripts", "custom_scripts", "02_pipe_fittings")

# 承插焊/螺纹专用件与已完成改造的脚本跳过
SKIP = {
    "ELBOW_REDUCING_GBT12459",
    "STUB_END_GBT12459",
    "ELBOW_45_SW_GBT14383",
    "FITTING_SW_GBT14383",
    "FITTING_TH_GBT14383",
    "TEE_SW_GBT14383",
    "UNION_SW_GBT14383",
    "BUSHING_HEX_TH",
    "PLUG_HEX_TH",
    "FITTING_LINED_PTFE_ELBOW",
}

PARAM_BLOCK = u"""
@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管件壁厚 t (mm)，-1 表示按外径 5% 自动推导")
@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=对焊(BW) 1=承插焊(SW) 2=螺纹(TH)")
@enum(0, u"对焊连接 (BW)")
@enum(1, u"承插焊 (SW)")
@enum(2, u"螺纹连接 (TH)")
"""

HELPER = u"""
    # ---- 壁厚与连接端型式 (OF / END_TYPE) ----
    OF = float(OF)
    END_TYPE = int(END_TYPE)
    if END_TYPE < 0 or END_TYPE > 2:
        END_TYPE = 0
    if OF < 0.0:
        _D0 = float(D) if "D" in dir() else float(D1) if "D1" in dir() else 100.0
        OF = max(1.5, _D0 * 0.05)
"""


def patch(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem in SKIP:
        return "skip"
    text = io.open(path, encoding="utf-8").read()
    if "END_TYPE=ENUM" in text:
        return "done"

    m_params = list(re.finditer(r'^@param\([^\n]*\n', text, re.M))
    if not m_params:
        return "no-param"
    last_param = m_params[-1]
    tail = text[last_param.end():]
    if not re.match(r'\s*def\s+', tail):
        return "chain-broken"
    extra = PARAM_BLOCK
    if "@param(OF=" in text:
        extra = extra.split("\n", 2)[2] if extra.startswith("\n") else extra
        # 只补 END_TYPE 那两行
        lines = PARAM_BLOCK.strip("\n").split("\n")
        extra = "\n" + "\n".join(lines[1:]) + "\n"
    text = text[:last_param.end()] + extra + text[last_param.end():]

    sig = re.search(r'def\s+' + re.escape(stem) + r'\s*\(((?:.|\n)*?)\)\s*:', text, re.S)
    if not sig:
        return "no-def"
    body = sig.group(1)
    add = []
    if "OF=" not in body:
        add.append("    OF=-1.0,")
    if "END_TYPE=" not in body:
        add.append("    END_TYPE=0,")
    if add:
        m_id = re.search(r'(\n\s*ID\s*=\s*u?["\'][^"\']*["\'],)', body)
        if m_id:
            new_body = body[:m_id.start()] + "\n" + "\n".join(add) + body[m_id.start():]
        else:
            new_body = body.rstrip() + "\n" + "\n".join(add) + "\n"
        text = text[:sig.start(1)] + new_body + text[sig.end(1):]

    sig = re.search(r'def\s+' + re.escape(stem) + r'\s*\((?:.|\n)*?\)\s*:', text, re.S)
    func_after = sig.end()
    rest = text[func_after:]
    m_doc = re.match(r'\s*(?:u|r)?("""|\'\'\')(?:.|\n)*?\1', rest)
    insert_at = func_after + m_doc.end() if m_doc else func_after
    hel = HELPER
    if "OF = float(OF)" in text:
        hel = "\n" + "\n".join(HELPER.strip("\n").split("\n")[3:]) + "\n"
    text = text[:insert_at] + hel + text[insert_at:]

    io.open(path, "w", encoding="utf-8", newline="").write(text)
    return "patched"


def main():
    results = {}
    for name in sorted(os.listdir(FIT_DIR)):
        if not name.endswith(".py"):
            continue
        state = patch(os.path.join(FIT_DIR, name))
        results.setdefault(state, []).append(name)
    for state in sorted(results):
        print("[%s] %d" % (state, len(results[state])))
        for n in results[state]:
            print("    " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
