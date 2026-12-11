# -*- coding: utf-8 -*-
"""为 02_pipe_fittings 下的对焊管件补齐 OF（壁厚）与 END_TYPE（连接端型式）参数。

安全约束（2026-12 修复）：
1. 严格禁止在 @activate/@group/@param/@enum 与 def 之间引入空行（SKILL.md 铁律 3）；
2. 写入前通过 AST 校验语法与引用，禁止向未实际读取 OF/END_TYPE 的脚本注入死参数；
3. 自动跳过已有壁厚参数 WT 的脚本与承插焊/螺纹专用件（含 CAP_SW_GBT14383）。
"""
import ast
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIT_DIR = os.path.join(REPO, "pyscripts", "custom_scripts", "02_pipe_fittings")

# 承插焊/螺纹专用件与已完成改造的脚本跳过
SKIP = {
    "CAP_SW_GBT14383",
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

PARAM_BLOCK = (
    u'@param(OF=LENGTH0, TooltipShort=u"壁厚", TooltipLong=u"管件壁厚 t (mm)，-1 表示按外径 5% 自动推导")\n'
    u'@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=对焊(BW) 1=承插焊(SW) 2=螺纹(TH)")\n'
    u'@enum(0, u"对焊连接 (BW)")\n'
    u'@enum(1, u"承插焊 (SW)")\n'
    u'@enum(2, u"螺纹连接 (TH)")\n'
)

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


def _has_decorator_gap(text):
    return bool(re.search(r'\)\r?\n(?:[ \t]*\r?\n)+(@(?:activate|group|param|enum)\(|def\s+)', text))


def _param_read_outside_helper(code_text, param_name):
    tree = ast.parse(code_text)
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef)), None)
    if not fn:
        return False
    return sum(
        1 for n in ast.walk(fn)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id == param_name
    ) > 0


def patch(path, dry_run=True):
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem in SKIP:
        return "skip"
    text = io.open(path, encoding="utf-8").read()
    if "END_TYPE=ENUM" in text:
        return "done"
    if "@param(WT=" in text:
        return "skip-has-WT"

    # 若原脚本几何体未引用 END_TYPE/OF，禁止注入死参数
    if not _param_read_outside_helper(text, "END_TYPE"):
        return "skip-unreferenced"

    m_params = list(re.finditer(r'^@param\([^\n]*\n', text, re.M))
    if not m_params:
        return "no-param"
    last_param = m_params[-1]
    tail = text[last_param.end():]
    if not re.match(r'def\s+', tail):
        return "chain-broken"

    extra = PARAM_BLOCK
    if "@param(OF=" in text:
        extra = "\n".join(PARAM_BLOCK.strip("\n").split("\n")[1:]) + "\n"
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

    # 写入前强制 AST 语法与装饰器连续性门禁
    ast.parse(text)
    if _has_decorator_gap(text):
        raise RuntimeError("Decorator chain gap detected in %s" % path)

    if not dry_run:
        io.open(path, "w", encoding="utf-8", newline="\n").write(text)
    return "patched" if not dry_run else "would-patch"


def main():
    dry_run = "--apply" not in sys.argv[1:]
    results = {}
    for name in sorted(os.listdir(FIT_DIR)):
        if not name.endswith(".py"):
            continue
        state = patch(os.path.join(FIT_DIR, name), dry_run=dry_run)
        results.setdefault(state, []).append(name)
    for state in sorted(results):
        print("[%s] %d" % (state, len(results[state])))
        for n in results[state]:
            print("    " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
