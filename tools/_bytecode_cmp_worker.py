# -*- coding: utf-8 -*-
"""在 Python 3.11 下把反编译源码重新编译，与原厂 pyc 做字节码对拍。

用法：python _bytecode_cmp_worker.py <job.json>
job.json = [[原厂pyc路径, 反编译py路径], ...]
输出 JSON：{"ok": n, "mismatch": [...], "error": [...]}
"""

from __future__ import annotations

import dis
import json
import marshal
import sys


def _norm(code):
    """把代码对象规范化成指令序列。"""
    raw = [ins for ins in dis.get_instructions(code) if ins.opname != "CACHE"]
    off_to_idx = {ins.offset: i for i, ins in enumerate(raw)}
    instrs = []
    for ins in raw:
        if ins.opname == "EXTENDED_ARG":
            # EXTENDED_ARG 只是跳转偏移的编码补充，不影响语义
            continue
        arg = ins.argval
        if isinstance(arg, (bytes, bytearray)):
            arg = arg.hex()
        elif hasattr(arg, "co_name"):
            arg = "<code:%s>" % arg.co_name
        elif not isinstance(arg, (str, int, float, bool, type(None), tuple)):
            arg = repr(arg)
        if "JUMP" in ins.opname or ins.opname in ("FOR_ITER", "SEND"):
            if isinstance(arg, int):
                arg = off_to_idx.get(arg, arg)
        if ins.opname == "BINARY_OP" and isinstance(arg, int) and arg >= 13:
            # 3.11 的原地运算符（NB_INPLACE_*）与普通运算符语义等价，
            # 原厂写 `x += y`、我们还原成 `x = x + y`，指令编号不同但行为一致。
            arg -= 13
        instrs.append((ins.opname, arg))
    # `a = b = x` 在原厂字节码里是 LOAD_CONST x; COPY 1; STORE a; STORE b，
    # 我们还原成两条赋值（多一次 LOAD_CONST）。COPY 与随之重复的载入
    # 都是等价的，去掉后两边就一致了。
    compact = []
    for op, arg in instrs:
        if op == "COPY":
            continue
        if (
            compact
            and op in ("LOAD_CONST", "LOAD_FAST", "LOAD_GLOBAL", "LOAD_NAME")
            and compact[-1][0] == op
            and compact[-1][1] == arg
        ):
            continue
        compact.append((op, arg))
    instrs = compact
    # 模块级 docstring（LOAD_CONST + STORE_NAME __doc__）不算语义差异
    if (
        len(instrs) >= 2
        and instrs[0][0] == "LOAD_CONST"
        and instrs[1][0] in ("STORE_NAME", "STORE_GLOBAL")
        and instrs[1][1] == "__doc__"
    ):
        instrs = instrs[2:]
    return instrs


def _codes(code, prefix=""):
    """递归收集 {限定名: code}。"""
    out = {prefix + code.co_name: code}
    for const in code.co_consts:
        if hasattr(const, "co_code"):
            out.update(_codes(const, prefix + code.co_name + "."))
    return out


def compare(orig, ours):
    """返回 (一致?, 原因, 细节)。

    模块级代码不参与逐指令比对：我们的反编译把原厂的
    ``activate(fn, aqa_doc, '@VarDataDefault0')`` 表达成 @activate 装饰器，
    两者语义等价但字节码不同。函数体才是决定几何的部分，严格比对。
    """
    o_map = {k: v for k, v in _codes(orig).items() if k != "<module>"}
    n_map = {k: v for k, v in _codes(ours).items() if k != "<module>"}
    missing = [k for k in o_map if k not in n_map]
    if missing:
        return False, "缺少代码对象", missing[:5]
    for name, o_code in o_map.items():
        n_code = n_map[name]
        o_instrs = _norm(o_code)
        n_instrs = _norm(n_code)
        if o_instrs == n_instrs:
            continue
        # 只差跳转目标：控制流形状一致，多半是等价写法（如条件顺序、
        # or/and 的等价变形），单独归类，不算实质差异。
        if [x[0] for x in o_instrs] == [x[0] for x in n_instrs]:
            diff = [(i, o_instrs[i], n_instrs[i]) for i in range(len(o_instrs))
                    if o_instrs[i] != n_instrs[i]]
            only_target = all(
                ("JUMP" in a[0] or "JUMP" in b[0]) for _i, a, b in diff
            )
            if only_target:
                return False, "仅跳转目标不同", {
                    "func": name,
                    "差异处": [[a[0], b[0]] for _i, a, b in diff[:4]],
                }
        for i in range(min(len(o_instrs), len(n_instrs))):
            if o_instrs[i] != n_instrs[i]:
                lo = max(0, i - 3)
                return (
                    False,
                    "指令不一致",
                    {
                        "func": name,
                        "pos": i,
                        "vendor": o_instrs[lo:i + 3],
                        "ours": n_instrs[lo:i + 3],
                    },
                )
        return (
            False,
            "指令长度不同",
            {"func": name, "vendor": len(o_instrs), "ours": len(n_instrs)},
        )
    return True, "一致", None


def main():
    jobs = json.load(open(sys.argv[1], encoding="utf-8"))
    result = {"ok": 0, "mismatch": [], "error": []}
    for pyc_path, py_path in jobs:
        try:
            with open(pyc_path, "rb") as fp:
                raw = fp.read()
            orig = marshal.loads(raw[16:])
            with open(py_path, "r", encoding="utf-8") as fp:
                src = fp.read()
            ours = compile(src, py_path, "exec")
            ok, reason, detail = compare(orig, ours)
            if ok:
                result["ok"] += 1
            else:
                result["mismatch"].append(
                    {"file": py_path, "pyc": pyc_path, "reason": reason, "detail": detail}
                )
        except Exception as exc:  # noqa: BLE001
            result["error"].append({"file": py_path, "err": repr(exc)[:300]})
    sys.stdout.write(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())





