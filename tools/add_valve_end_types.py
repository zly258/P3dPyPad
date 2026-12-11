# -*- coding: utf-8 -*-
"""为 03_valves 下的阀门脚本植入连接端型参数 END_TYPE (FL/SW/BW/TH)。

安全约束（2026-12 修复）：
1. 严格禁止在 @activate/@group/@param/@enum 与 def 之间引入空行（SKILL.md 铁律 3）；
2. 写入前通过 AST 校验语法与引用，禁止向未实际读取 END_TYPE 的脚本注入死参数；
3. 自动跳过纯执行机构（ACTUATOR_ELECTRIC_MULTI）及单端型专用阀。
"""
import ast
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALVE_DIR = os.path.join(REPO, "pyscripts", "custom_scripts", "03_valves")

# 已经有端型语义的脚本与纯执行机构不改造
SKIP = {
    "ACTUATOR_ELECTRIC_MULTI",      # 纯电动执行机构，无管道连接端
    "VALVE_BALL_WELDED_GBT30818",   # 全焊接球阀，本身就是焊口端
    "VALVE_BUTTERFLY_WAFER",        # 对夹式蝶阀
    "VALVE_BUTTERFLY_PNEU",         # 对夹式气动蝶阀
    "VALVE_KNIFE_GATE",             # 对夹刀闸阀
    "VALVE_CHECK_WAFER",            # 对夹止回阀
    "VALVE_GATE_FORGED_API602",     # 承插焊/螺纹锻钢闸阀
}

ENUM_BLOCK = (
    u'@param(END_TYPE=ENUM, TooltipShort=u"连接端型式", TooltipLong=u"0=法兰(FL) 1=承插焊(SW) 2=对焊(BW) 3=螺纹(TH)")\n'
    u'@enum(0, u"法兰连接 (FL)")\n'
    u'@enum(1, u"承插焊 (SW)")\n'
    u'@enum(2, u"对焊 (BW)")\n'
    u'@enum(3, u"螺纹连接 (TH)")\n'
)

END_HELPER = u"""
    # ---- 连接端型几何参数 (FL/SW/BW/TH) ----
    END_TYPE = int(END_TYPE)
    if END_TYPE < 0 or END_TYPE > 3:
        END_TYPE = 0
"""


def _has_decorator_gap(text):
    return bool(re.search(r'\)\r?\n(?:[ \t]*\r?\n)+(@(?:activate|group|param|enum)\(|def\s+)', text))


def _param_read_in_body(code_text, param_name):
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
    if not _param_read_in_body(text, "END_TYPE"):
        return "skip-unreferenced"

    m_params = list(re.finditer(r'^@param\([^\n]*\n', text, re.M))
    if not m_params:
        return "no-param"
    last_param = m_params[-1]
    tail = text[last_param.end():]
    if not re.match(r'def\s+', tail):
        return "chain-broken"
    text = text[:last_param.end()] + ENUM_BLOCK + text[last_param.end():]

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

    sig = re.search(r'(def\s+' + re.escape(stem) + r'\s*\((?:.|\n)*?\)\s*:)', text, re.S)
    if not sig:
        return "no-def-after-insert"
    func_after = sig.end()
    rest = text[func_after:]
    m_doc = re.match(r'\s*(?:u|r)?("""|\'\'\')(?:.|\n)*?\1', rest)
    insert_at = func_after + m_doc.end() if m_doc else func_after
    text = text[:insert_at] + "\n" + END_HELPER + text[insert_at:]

    ast.parse(text)
    if _has_decorator_gap(text):
        raise RuntimeError("Decorator chain gap detected in %s" % path)

    if not dry_run:
        io.open(path, "w", encoding="utf-8", newline="\n").write(text)
    return "patched" if not dry_run else "would-patch"


def main():
    dry_run = "--apply" not in sys.argv[1:]
    results = {}
    for name in sorted(os.listdir(VALVE_DIR)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(VALVE_DIR, name)
        state = patch(path, dry_run=dry_run)
        results.setdefault(state, []).append(name)
    for state in sorted(results):
        print("[%s] %d 个" % (state, len(results[state])))
        for n in results[state]:
            print("    " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
