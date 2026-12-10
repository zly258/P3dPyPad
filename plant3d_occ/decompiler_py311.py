# -*- coding: utf-8 -*-
"""Python 3.11 (.pyc) decompiler for AutoCAD Plant 3D variants.zip.

Plant 3D 2024+ ships CPython 3.11 bytecode (magic a70d0d0a, 16-byte header).
Host apps often run 3.12+, which cannot exec 3.11 code objects directly, so we
decompile to Python 3 source and recompile on the host.
"""

from __future__ import annotations

import ast
import io
import re
from typing import Any, List, Optional, Tuple

from xdis.bytecode import Bytecode
from xdis.load import load_module_from_file_object
from xdis.op_imports import get_opcode_module

from .decompiler import (
    _format_call,
    _format_const,
    _strip_outer_parens,
    _wrap,
)
from .pyc_version import detect_pyc_version, pyc_header_size

_BINARY_OPS = {
    0: "+",
    1: "&",
    2: "//",
    3: "<<",
    4: "@",
    5: "*",
    6: "%",
    7: "|",
    8: "**",
    9: ">>",
    10: "-",
    11: "/",
    12: "^",
}
_INPLACE_OPS = {
    13: "+=",
    14: "&=",
    15: "//=",
    16: "<<=",
    17: "@=",
    18: "*=",
    19: "%=",
    20: "|=",
    21: "**=",
    22: ">>=",
    23: "-=",
    24: "/=",
    25: "^=",
}

_NULL = object()

# 出现在条件表达式区域里就说明已经离开了"求值下一个条件"的范畴，
# 后面的跳转不能再并入同一条短路条件链。
_STMT_OPS = frozenset(
    {
        "STORE_FAST",
        "STORE_NAME",
        "STORE_GLOBAL",
        "STORE_DEREF",
        "STORE_SUBSCR",
        "DELETE_FAST",
        "DELETE_NAME",
        "DELETE_GLOBAL",
        "DELETE_DEREF",
        "RETURN_VALUE",
        "RETURN_CONST",
        "RAISE_VARARGS",
        "JUMP_FORWARD",
        "JUMP_ABSOLUTE",
        "JUMP_BACKWARD",
    }
)

_COND_JUMP_OPS = frozenset(
    {
        "POP_JUMP_FORWARD_IF_FALSE",
        "POP_JUMP_IF_FALSE",
        "POP_JUMP_FORWARD_IF_TRUE",
        "POP_JUMP_IF_TRUE",
    }
)


class _DictLit:
    """3.11 builds dict literals incrementally via ``BUILD_MAP`` + ``MAP_ADD``."""

    __slots__ = ("pairs",)

    def __init__(self):
        self.pairs = []

    def add(self, key, value):
        self.pairs.append((key, value))

    def __str__(self):
        items = [f"{k}: {v}" for k, v in self.pairs]
        return "{" + ", ".join(items) + "}"

    def __repr__(self):
        return str(self)


class _TupleLit:
    """3.11 用 ``BUILD_TUPLE`` 构造元组；调用点用它区分"调用实参元组"和普通元组值。"""

    __slots__ = ("items",)

    def __init__(self, items):
        self.items = list(items)

    def __str__(self):
        if len(self.items) == 1:
            return "(%s,)" % self.items[0]
        return "(%s)" % ", ".join(self.items)

    def __repr__(self):
        return str(self)


class _Preformatted(str):
    """A default value that is already rendered as Python source.

    3.11 builds the ``__defaults__`` tuple with ``BUILD_TUPLE`` at runtime, so
    the decompiler only ever sees rendered text for those defaults.  Plain
    ``str`` values coming from a constant tuple are *not* pre-formatted, so the
    marker keeps the two apart.
    """

    __slots__ = ()


class _ModuleRef:
    """A module bound by ``import x`` at module level."""

    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.name


def _kwarg_name(key: str) -> str:
    """MAP_ADD 还原出来的键带引号（'HC'），转成关键字参数名（HC）。"""
    k = str(key).strip()
    if len(k) >= 2 and k[0] == k[-1] and k[0] in ("'", '"'):
        k = k[1:-1]
    return k


# 反编译 while 循环时需要区分"语句结束"和"表达式中间"，用来定位循环条件的求值起点。
_STMT_END_OPS = frozenset(
    (
        "STORE_FAST",
        "STORE_NAME",
        "STORE_GLOBAL",
        "STORE_DEREF",
        "STORE_SUBSCR",
        "STORE_ATTR",
        "RETURN_VALUE",
        "CALL",
        "CALL_FUNCTION",
        "CALL_METHOD",
        "CALL_FUNCTION_EX",
        "POP_JUMP_FORWARD_IF_FALSE",
        "POP_JUMP_IF_FALSE",
        "POP_JUMP_FORWARD_IF_TRUE",
        "POP_JUMP_IF_TRUE",
        "POP_JUMP_BACKWARD_IF_FALSE",
        "POP_JUMP_BACKWARD_IF_TRUE",
        "JUMP_FORWARD",
        "JUMP_ABSOLUTE",
        "JUMP_BACKWARD",
        "FOR_ITER",
    )
)


def _load_code311(raw_pyc: bytes):
    bio = io.BytesIO(raw_pyc)
    version, _ts, _magic, co, _is_pypy, _src_size, _sip = load_module_from_file_object(
        bio, "variants.pyc"
    )
    opc = get_opcode_module(version)
    return version, opc, co


def _iter_instrs(co, opc) -> List[Any]:
    return list(Bytecode(co, opc))


def _format_func_header_py311(co, defaults: list) -> str:
    n_pos = co.co_argcount
    pos_args = list(co.co_varnames[:n_pos])
    idx = n_pos
    # skip posonly already included in co_argcount for header purposes
    kwonly = getattr(co, "co_kwonlyargcount", 0) or 0
    vararg_name = None
    kwarg_name = None
    flags = getattr(co, "co_flags", 0) or 0
    if flags & 0x04:  # CO_VARARGS
        vararg_name = co.co_varnames[idx] if idx < len(co.co_varnames) else "args"
        idx += 1
    # kwonly names sit here when present
    idx += kwonly
    if flags & 0x08:  # CO_VARKEYWORDS
        kwarg_name = co.co_varnames[idx] if idx < len(co.co_varnames) else "kw"

    n_def = len(defaults or [])
    parts = []
    for i, arg in enumerate(pos_args):
        def_idx = i - (n_pos - n_def)
        if 0 <= def_idx < n_def:
            default = defaults[def_idx]
            if isinstance(default, _Preformatted):
                text = str(default)
            else:
                text = _format_const(default)
            parts.append(f"{arg}={text}")
        else:
            parts.append(arg)
    if vararg_name:
        parts.append(f"*{vararg_name}")
    if kwarg_name:
        parts.append(f"**{kwarg_name}")
    elif not vararg_name and n_pos > 0 and pos_args and pos_args[0] == "s":
        parts.append("**kw")
    return f"def {co.co_name}({', '.join(parts)}):"


def _parse_aqa_params(type_str: str) -> list:
    params = []
    if not isinstance(type_str, str):
        return params
    for line in type_str.splitlines():
        line = line.strip()
        if "=" not in line or line.startswith(("[", ";", "@", "uniqId", "boltCalc")):
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k in ("VID", "DN", "Units"):
            continue
        ptype = v.split(",")[0].strip().upper()
        if ptype not in ("LENGTH", "LENGTH0", "ANGLE", "INT", "BOOL", "ENUM", "STRING"):
            ptype = "LENGTH"
        params.append((k, ptype))
    return params


def _group_from_aqa(type_str: str) -> str:
    if not isinstance(type_str, str):
        return "Support"
    m = re.search(r"\[Type\s+AQA-V([^\]]+)\]", type_str)
    if not m:
        return "Support"
    tag = m.group(1).upper()
    # Keep historical mapping soft: default Support; callers may override.
    return "Support"


def _cond_chain_next(insts, addr_to_idx, prev_jump: int, jump_idx: int, end_idx: int) -> bool:
    """True when ``jump_idx`` continues the short-circuit condition of ``prev_jump``.

    3.11 compiles ``if A and B:`` into two conditional jumps that share one
    target.  Only jumps that sit inside the *condition expression* belong to
    the same chain: an unrelated statement between them (an assignment, a
    return, an unconditional jump) ends the condition.  Without this guard a
    later jump that happens to reach the same address is folded into the
    condition, inventing boolean sub-expressions that never existed.
    """
    if prev_jump is None or prev_jump < 0:
        return False
    k = prev_jump + 1
    while k < end_idx and k < jump_idx:
        op = insts[k].opname
        if op == "CACHE":
            k += 1
            continue
        if op in _STMT_OPS:
            return False
        k += 1
    return True


def _parse_exception_table_311(co) -> List[Tuple[int, int, int, int]]:
    """Parse a 3.11 ``co_exceptiontable`` into (start, end, target, depth).

    All offsets are byte offsets into the code object.  3.11 and 3.12 encode
    the table the same way (start, length, target, depth<<1|lasti), so the
    stdlib parser is reused when available.
    """
    table = getattr(co, "co_exceptiontable", b"") or b""
    if not table:
        return []
    try:
        import dis as _dis

        entries = _dis._parse_exception_table(co)
        return [(e.start, e.end, e.target, e.depth) for e in entries]
    except Exception:
        return []


def _parse_except_handler(insts, addr_to_idx, start_idx: int, end_idx: int):
    """Describe a 3.11 ``except`` handler prologue.

    Layout of a handler region::

        PUSH_EXC_INFO
        <load exception type(s)>
        CHECK_EXC_MATCH
        POP_JUMP_IF_FALSE  <reraise path>
        POP_TOP
        <handler body>

    Returns ``(exception_type_text, body_start_idx, body_end_idx)``, or
    ``(None, start_idx, start_idx)`` when the region is not an ``except``
    handler (e.g. a ``finally`` cleanup).
    """
    j = start_idx
    if j < end_idx and insts[j].opname == "PUSH_EXC_INFO":
        j += 1
    types = []
    while j < end_idx:
        op = insts[j].opname
        if op == "CACHE":
            j += 1
            continue
        if op in ("LOAD_GLOBAL", "LOAD_NAME", "LOAD_FAST", "LOAD_DEREF"):
            types.append(str(insts[j].argval))
            j += 1
            continue
        if op == "LOAD_CONST":
            value = insts[j].argval
            if isinstance(value, tuple):
                types.extend(str(v) for v in value)
            else:
                types.append(str(value))
            j += 1
            continue
        break
    if not types:
        return None, start_idx, start_idx
    while j < end_idx and insts[j].opname in ("BUILD_TUPLE", "BUILD_LIST"):
        j += 1
    while j < end_idx and insts[j].opname != "CHECK_EXC_MATCH":
        if insts[j].opname in ("STORE_FAST", "STORE_NAME", "RETURN_VALUE"):
            return None, start_idx, start_idx
        j += 1
    if j >= end_idx:
        return None, start_idx, start_idx
    j += 1  # CHECK_EXC_MATCH
    # the "no match" jump points at the reraise path, which marks the end of
    # this handler's body
    body_end = end_idx
    while j < end_idx and insts[j].opname in ("CACHE", "POP_TOP"):
        j += 1
    if j < end_idx and insts[j].opname.startswith("POP_JUMP"):
        dest = insts[j].argval
        no_match = addr_to_idx.get(dest)
        if no_match is not None:
            body_end = no_match
        j += 1
    while j < end_idx and insts[j].opname in ("CACHE", "POP_TOP"):
        j += 1
    if len(types) == 1:
        return types[0], j, body_end
    return "(" + ", ".join(types) + ")", j, body_end


def _decompile_body(co, opc, indent: int = 1) -> List[str]:
    insts = _iter_instrs(co, opc)
    addr_to_idx = {ins.offset: idx for idx, ins in enumerate(insts)}
    n_insts = len(insts)

    # 3.11 用异常表（co_exceptiontable）描述 try/except/finally，字节码里
    # 只剩 PUSH_EXC_INFO / CHECK_EXC_MATCH / RERAISE 这类线性指令。这里把
    # 异常表翻译回结构化信息，供 eval_range 还原 try:/except: 块。
    exc_ranges = []
    for _start, _end, _target, _depth in _parse_exception_table_311(co):
        _si = addr_to_idx.get(_start)
        _ei = addr_to_idx.get(_end)
        _ti = addr_to_idx.get(_target)
        if _si is None or _ei is None or _ti is None:
            continue
        exc_ranges.append((_si, _ei, _ti, _depth))

    def _after_try(insts_, body_end_idx: int, limit: int) -> int:
        """Index of the code that follows a complete try/except block.

        3.11 ends the protected range with an unconditional jump that skips the
        handler, so the jump's target is where execution continues.
        """
        k = body_end_idx
        while k < limit and insts_[k].opname == "CACHE":
            k += 1
        if k < limit and insts_[k].opname in ("JUMP_FORWARD", "JUMP_ABSOLUTE"):
            dest = insts_[k].argval
            nxt = addr_to_idx.get(dest)
            if nxt is not None:
                return nxt
        return body_end_idx

    def eval_range(
        start_idx: int,
        end_idx: int,
        cur_indent: int,
        stack_seed=None,
        cond_ctx=None,
        exc_skip=None,
        capture_stack=None,
        capture_out=None,
    ) -> List[str]:
        out_lines: List[str] = []
        # 分支区间从跳转处开始执行，入栈状态要继承自跳转前的位置，
        # 否则分支里的 stack.pop() 会因为栈是空的而抛 IndexError。
        stack: List[Any] = list(stack_seed) if stack_seed else []
        pending_kw_names: Optional[Tuple[str, ...]] = None
        i = start_idx
        pad = "    " * cur_indent

        while i < end_idx:
            ins = insts[i]
            op = ins.opname
            arg = ins.arg
            argval = ins.argval

            # ---- try/except 还原 ----
            if exc_ranges and not (exc_skip and i in exc_skip):
                entry = None
                for (_si, _ei, _ti, _depth) in exc_ranges:
                    if _si == i:
                        entry = (_si, _ei, _ti, _depth)
                        break
                if entry is not None:
                    _si, _ei, _ti, _depth = entry
                    handler = None
                    for (_s2, _e2, _t2, _d2) in exc_ranges:
                        if _d2 == _depth + 1 and _s2 == _ti:
                            handler = (_s2, _e2)
                            break
                    exc_text = None
                    h_body_start = _si
                    h_body_end = _si
                    if handler is not None:
                        exc_text, h_body_start, h_body_end = _parse_except_handler(
                            insts, addr_to_idx, handler[0], handler[1]
                        )
                    if exc_text is not None:
                        body_lines = eval_range(
                            _si,
                            _ei,
                            cur_indent + 1,
                            stack,
                            exc_skip={_si},
                        )
                        handler_lines = eval_range(
                            h_body_start,
                            h_body_end,
                            cur_indent + 1,
                            stack,
                        )
                        out_lines.append(f"{pad}try:")
                        out_lines.extend(body_lines or [f"{pad}    pass"])
                        out_lines.append(f"{pad}except {exc_text}:")
                        out_lines.extend(handler_lines or [f"{pad}    pass"])
                        i = _after_try(insts, _ei, end_idx)
                        continue

            if op in ("CACHE", "RESUME", "PRECALL", "NOP", "EXTENDED_ARG", "GEN_START"):
                i += 1
                continue

            if op == "PUSH_NULL":
                stack.append(_NULL)
                i += 1
                continue

            if op == "LOAD_CONST":
                stack.append(_format_const(argval))
                i += 1
                continue

            if op == "LOAD_FAST":
                stack.append(str(argval))
                i += 1
                continue

            if op == "LOAD_GLOBAL":
                # 3.11 packs NULL bit into oparg; xdis argval is the name.
                stack.append(str(argval))
                i += 1
                continue

            if op in ("LOAD_NAME",):
                stack.append(str(argval))
                i += 1
                continue

            if op in ("LOAD_ATTR", "LOAD_METHOD"):
                obj = stack.pop()
                while obj is _NULL and stack:
                    obj = stack.pop()
                stack.append(f"{_wrap(str(obj))}.{argval}")
                i += 1
                continue

            if op == "LOAD_DEREF":
                stack.append(str(argval))
                i += 1
                continue

            if op == "BINARY_OP":
                right = stack.pop()
                left = stack.pop()
                if arg in _INPLACE_OPS:
                    iop = _INPLACE_OPS[arg]
                    # pattern: BINARY_OP inplace; STORE_FAST same name
                    if i + 1 < end_idx and insts[i + 1].opname in ("STORE_FAST", "STORE_NAME"):
                        target = str(insts[i + 1].argval)
                        if target == str(left):
                            out_lines.append(
                                f"{pad}{target} {iop} {_strip_outer_parens(str(right))}"
                            )
                            i += 2
                            continue
                    bop = iop[:-1]
                    stack.append(f"({_wrap(str(left))} {bop} {_wrap(str(right))})")
                else:
                    bop = _BINARY_OPS.get(arg, "+")
                    stack.append(f"({_wrap(str(left))} {bop} {_wrap(str(right))})")
                i += 1
                continue

            if op == "COMPARE_OP":
                right = stack.pop()
                left = stack.pop()
                cop = argval if isinstance(argval, str) else "=="
                # xdis sometimes returns ('<', False) style tuples on newer
                if isinstance(argval, tuple):
                    cop = argval[0]
                stack.append(f"({_wrap(str(left))} {cop} {_wrap(str(right))})")
                i += 1
                continue

            if op in ("UNARY_NEGATIVE", "UNARY_POSITIVE", "UNARY_NOT", "UNARY_INVERT"):
                val = stack.pop()
                mapping = {
                    "UNARY_NEGATIVE": "-{0}",
                    "UNARY_POSITIVE": "+{0}",
                    "UNARY_NOT": "(not {0})",
                    "UNARY_INVERT": "~{0}",
                }
                stack.append(mapping[op].format(_wrap(str(val))))
                i += 1
                continue

            if op == "BINARY_SUBSCR":
                sub = stack.pop()
                obj = stack.pop()
                stack.append(f"{_wrap(str(obj))}[{_strip_outer_parens(str(sub))}]")
                i += 1
                continue

            if op == "BUILD_TUPLE":
                items = [_strip_outer_parens(str(stack.pop())) for _ in range(arg)][::-1]
                stack.append(_TupleLit(items))
                i += 1
                continue

            if op == "BUILD_LIST":
                items = [_strip_outer_parens(str(stack.pop())) for _ in range(arg)][::-1]
                stack.append(f"[{', '.join(items)}]")
                i += 1
                continue

            if op == "BUILD_MAP":
                # 3.x BUILD_MAP consumes 2*arg stack items (k,v)*arg bottom-up
                # 3.11 prefixes dict literals with LOAD_CONST () (the keys tuple)
                if stack and str(stack[-1]) in ("()", "{}"):
                    # 这里的 () 有两种来源：dict 字面量的键元组，以及
                    # CALL_FUNCTION_EX 的空实参元组。后者不能丢——
                    # 丢掉之后 CALL_FUNCTION_EX 取不到实参列表，栈会下溢。
                    # 判据：下面还压着可调用对象时，这个 () 就是实参元组。
                    if len(stack) >= 2 and isinstance(stack[-2], str) and stack[-2] not in ("()", "{}"):
                        stack[-1] = _TupleLit([])
                    else:
                        stack.pop()
                d = _DictLit()
                for _ in range(arg):
                    v = _strip_outer_parens(str(stack.pop()))
                    k = _strip_outer_parens(str(stack.pop()))
                    d.add(k, v)
                d.pairs.reverse()
                stack.append(d)
                i += 1
                continue

            if op == "MAP_ADD":
                # stack: [dict, key, value]; 3.11 stores value then key
                value = _strip_outer_parens(str(stack.pop()))
                key = _strip_outer_parens(str(stack.pop()))
                container = stack.pop()
                if isinstance(container, _DictLit):
                    container.add(key, value)
                    # dict 仍在栈上，后续 MAP_ADD 要继续往同一个 dict 里加键。
                    # 这里漏了重新入栈的话，第二个键之后整个 kwargs 字典会丢失，
                    # 被误还原成 `(s,).update({...})` 的链式调用。
                    stack.append(container)
                else:
                    stack.append(f"{container}.update({{{key}: {value}}})")
                i += 1
                continue

            if op == "BUILD_CONST_KEY_MAP":
                keys = stack.pop()
                # keys is a formatted tuple string like "('a', 'b')" or actual tuple from const
                key_items = []
                if isinstance(argval, tuple):
                    key_items = [repr(k) if not isinstance(k, str) else _format_const(k) for k in argval]
                else:
                    # parse from stack formatted const
                    raw_keys = keys
                    if isinstance(raw_keys, str) and raw_keys.startswith("(") and raw_keys.endswith(")"):
                        try:
                            key_items = [x.strip() for x in raw_keys[1:-1].split(",") if x.strip()]
                        except Exception:
                            key_items = [str(raw_keys)] * arg
                    else:
                        key_items = [str(raw_keys)] * arg
                vals = [_strip_outer_parens(str(stack.pop())) for _ in range(arg)][::-1]
                pairs = [f"{_strip_outer_parens(k) if k.startswith(chr(39)) else k}: {v}" for k, v in zip(key_items, vals)]
                # keys already repr'd
                pairs = []
                for k, v in zip(key_items, vals):
                    ks = k if isinstance(k, str) else _format_const(k)
                    if not (ks.startswith("'") or ks.startswith('"')):
                        # BUILD often leaves keys as quoted via _format_const already
                        pass
                    pairs.append(f"{ks}: {v}")
                stack.append("{" + ", ".join(pairs) + "}")
                i += 1
                continue

            if op == "LIST_EXTEND":
                seq = _strip_outer_parens(str(stack.pop()))
                lst = stack.pop()
                if lst == "[]":
                    stack.append(seq if seq.startswith("[") else f"list({seq})")
                else:
                    stack.append(f"({_wrap(str(lst))} + list({seq}))")
                i += 1
                continue

            if op == "KW_NAMES":
                if isinstance(argval, tuple):
                    pending_kw_names = argval
                else:
                    pending_kw_names = tuple(argval) if argval else tuple()
                i += 1
                continue

            if op == "CALL_FUNCTION_EX":
                # 3.11 的 f(*args, **kwargs) 走 CALL_FUNCTION_EX：
                # 栈顶依次是 kwargs dict、实参元组、可调用对象。
                oparg = arg or 0
                kw_obj = None
                if oparg >= 1:
                    kw_obj = stack.pop()
                args_obj = stack.pop()
                if isinstance(args_obj, _TupleLit):
                    pos_items = list(args_obj.items)
                else:
                    pos_items = [_strip_outer_parens(str(args_obj))]
                fn_expr = stack.pop()
                while fn_expr is _NULL and stack:
                    fn_expr = stack.pop()
                if stack and stack[-1] is _NULL:
                    stack.pop()
                if isinstance(kw_obj, _DictLit):
                    kw_pairs = ["%s=%s" % (_kwarg_name(k), v) for k, v in kw_obj.pairs]
                elif kw_obj is not None:
                    kw_pairs = []
                    pos_items.append("**%s" % _strip_outer_parens(str(kw_obj)))
                else:
                    kw_pairs = []
                stack.append(_format_call(str(fn_expr), pos_items, kw_pairs))
                i += 1
                continue

            if op in ("CALL", "CALL_FUNCTION", "CALL_METHOD"):
                argc = arg or 0
                kw_pairs = []
                n_kw = len(pending_kw_names) if pending_kw_names else 0
                if n_kw:
                    kw_vals = [_strip_outer_parens(str(stack.pop())) for _ in range(n_kw)][::-1]
                    for name, val in zip(pending_kw_names, kw_vals):
                        kw_pairs.append(f"{name}={val}")
                    pending_kw_names = None
                    n_pos = max(0, argc - n_kw)
                else:
                    n_pos = argc
                pos_items = [_strip_outer_parens(str(stack.pop())) for _ in range(n_pos)][::-1]
                fn_expr = stack.pop()
                while fn_expr is _NULL and stack:
                    fn_expr = stack.pop()
                # discard leftover NULL under callable
                if stack and stack[-1] is _NULL:
                    stack.pop()
                stack.append(_format_call(str(fn_expr), pos_items, kw_pairs))
                i += 1
                continue

            if op in ("STORE_FAST", "STORE_NAME", "STORE_GLOBAL"):
                target = str(argval)
                val = _strip_outer_parens(str(stack.pop())) if stack else "None"
                out_lines.append(f"{pad}{target} = {val}")
                i += 1
                continue

            if op == "STORE_SUBSCR":
                sub = _strip_outer_parens(str(stack.pop()))
                obj = stack.pop()
                val = _strip_outer_parens(str(stack.pop()))
                out_lines.append(f"{pad}{obj}[{sub}] = {val}")
                i += 1
                continue

            if op == "STORE_ATTR":
                obj = stack.pop()
                val = _strip_outer_parens(str(stack.pop()))
                out_lines.append(f"{pad}{obj}.{argval} = {val}")
                i += 1
                continue

            if op == "UNPACK_SEQUENCE":
                seq = _strip_outer_parens(str(stack.pop()))
                targets = []
                ok = True
                last_idx = i
                k = i + 1
                while len(targets) < arg and k < end_idx:
                    nxt = insts[k]
                    # 3.11 会在指令之间插入 CACHE 填充项，查找解包目标时必须跳过。
                    if nxt.opname in ("CACHE", "NOP", "EXTENDED_ARG", "RESUME", "PRECALL", "GEN_START"):
                        k += 1
                        continue
                    if nxt.opname in ("STORE_FAST", "STORE_NAME"):
                        targets.append(str(nxt.argval))
                        last_idx = k
                    else:
                        ok = False
                        break
                    k += 1
                if not ok:
                    raise RuntimeError("Complex UNPACK_SEQUENCE")
                out_lines.append(f"{pad}{', '.join(targets)} = {seq}")
                i = last_idx + 1
                continue

            if op == "POP_TOP":
                if stack:
                    expr = stack.pop()
                    if expr is not _NULL and str(expr) not in ("None",):
                        out_lines.append(f"{pad}{_strip_outer_parens(str(expr))}")
                i += 1
                continue

            if op == "DUP_TOP":
                if stack:
                    stack.append(stack[-1])
                i += 1
                continue

            if op == "COPY":
                # 3.11 的 COPY n：复制栈顶往下第 n 个元素（n=1 即栈顶）。
                n = arg or 1
                if len(stack) >= n:
                    stack.append(stack[-n])
                i += 1
                continue

            if op == "SWAP":
                # 3.11 的 SWAP n：栈顶与往下第 n 个元素交换。
                n = arg or 2
                if len(stack) >= n:
                    stack[-1], stack[-n] = stack[-n], stack[-1]
                i += 1
                continue

            if op == "ROT_TWO":
                if len(stack) >= 2:
                    stack[-1], stack[-2] = stack[-2], stack[-1]
                i += 1
                continue

            if op == "ROT_THREE":
                if len(stack) >= 3:
                    a = stack.pop(); b = stack.pop(); c = stack.pop()
                    stack.extend([a, c, b])
                i += 1
                continue

            if op == "RETURN_VALUE":
                val = "None"
                if stack:
                    top = stack.pop()
                    if top is not _NULL:
                        val = _strip_outer_parens(str(top))
                if i >= end_idx - 1 and val == "None" and cur_indent == indent:
                    pass
                elif val == "None":
                    out_lines.append(f"{pad}return")
                else:
                    out_lines.append(f"{pad}return {val}")
                i += 1
                continue

            if op in (
                "POP_JUMP_FORWARD_IF_FALSE",
                "POP_JUMP_IF_FALSE",
                "POP_JUMP_FORWARD_IF_TRUE",
                "POP_JUMP_IF_TRUE",
                "POP_JUMP_BACKWARD_IF_FALSE",
                "POP_JUMP_BACKWARD_IF_TRUE",
            ):
                raw_cond = _strip_outer_parens(str(stack.pop())) if stack else "False"
                is_false_jump = op.endswith("_IF_FALSE")
                cond = raw_cond if is_false_jump else f"(not {raw_cond})"
                target = argval if isinstance(argval, int) else arg
                # 跳转目标可能落在当前子区间之外（外层 if/else 的收尾跳转）。
                # 不做钳制的话子区间会越过 end_idx 继续展开，嵌套 if 呈指数级放大，
                # 表现为反编译单个脚本卡死几分钟。
                target_idx = min(addr_to_idx.get(target, end_idx), end_idx)

                if op in ("POP_JUMP_BACKWARD_IF_FALSE", "POP_JUMP_BACKWARD_IF_TRUE") and target_idx <= i:
                    # 3.11 把 `while cond:` 编译成"条件在循环体末尾求值、真时向后跳回循环头"：
                    #     loop_head: <body> ... <cond> POP_JUMP_BACKWARD_IF_TRUE loop_head
                    # 条件里引用的变量是在循环体里赋值的，条件不能提到循环外，
                    # 所以还原成 while True + 末尾 if not cond: break。
                    loop_cond = raw_cond if op.endswith("_IF_TRUE") else f"(not {raw_cond})"
                    k = i - 1
                    while k >= 0 and insts[k].opname not in _STMT_END_OPS:
                        k -= 1
                    cond_start = max(k + 1, target_idx)
                    out_lines.append(f"{pad}while True:")
                    body_lines = eval_range(target_idx, cond_start, cur_indent + 1, stack)
                    out_lines.extend(body_lines or [f"{pad}    pass"])
                    out_lines.append(f"{pad}    if not ({loop_cond}):")
                    out_lines.append(f"{pad}        break")
                    i += 1
                    continue

                # `if A or B:` 形态：3.11 编译成
                #     <A> POP_JUMP_FORWARD_IF_TRUE  -> body
                #     <B> POP_JUMP_FORWARD_IF_FALSE -> end
                # 两个跳转目标不同，既不是 `and` 链（同一目标）也不是
                # `not (A or B)`（body 在跳转目标之前）。若不合并，条件会被
                # 还原成嵌套 if，body 被甩到 if 外面——最典型的是
                # `if (LFC <= 0) or (LFC <= BFC): LFC = BFC + 0.0001`
                # 被还原成赋值无条件执行，构件尺寸直接算错。
                if not is_false_jump and target_idx > i:
                    def _next_cond_jump(start, limit):
                        k = start
                        while k < limit:
                            opn = insts[k].opname
                            if opn == "CACHE":
                                k += 1
                                continue
                            if opn in _COND_JUMP_OPS:
                                return k
                            if opn in _STMT_OPS:
                                return None
                            k += 1
                        return None

                    def _eval_cond_expr(start, stop):
                        captured = []
                        try:
                            eval_range(start, stop, cur_indent, stack,
                                       capture_stack=captured)
                        except Exception:
                            return None
                        return str(captured[-1]) if captured else None

                    or_conds = [raw_cond]
                    or_skip = None
                    scan = i + 1
                    while True:
                        j = _next_cond_jump(scan, end_idx)
                        if j is None:
                            break
                        op2 = insts[j].opname
                        if op2.endswith("_IF_TRUE") and insts[j].argval == target:
                            value = _eval_cond_expr(scan, j)
                            if value is None:
                                break
                            or_conds.append(value)
                            scan = j + 1
                            continue
                        if op2.endswith("_IF_FALSE"):
                            skip_idx = addr_to_idx.get(insts[j].argval)
                            if (skip_idx is not None and skip_idx > target_idx
                                    and all(insts[m].opname == "CACHE"
                                            for m in range(j + 1, target_idx))):
                                value = _eval_cond_expr(scan, j)
                                if value is not None:
                                    or_conds.append(value)
                                    or_skip = skip_idx
                        break

                    if or_skip is not None and len(or_conds) >= 2:
                        body_lines = eval_range(target_idx, or_skip, cur_indent + 1, stack)
                        out_lines.append(f"{pad}if {' or '.join(or_conds)}:")
                        out_lines.extend(body_lines or [f"{pad}    pass"])
                        i = or_skip
                        continue

                # 短路条件合并：3.11 把 `if A and B:` 编译成两个指向同一 else 的
                # POP_JUMP_IF_FALSE（`if A or B:` 则是两个指向同一 body 的
                # POP_JUMP_IF_TRUE）。若逐个跳转单独还原，条件会退化成嵌套 if，
                # else 分支也会错挂到外层 if 上——原始字节码里"任一条件不满足就走
                # else"的语义被改写成"落到内层 if 后什么都不做"，运行时表现为
                # UnboundLocalError（变量只在部分分支被赋值）。
                if (
                    cond_ctx is not None
                    and target == cond_ctx["target"]
                    and (
                        is_false_jump
                        if cond_ctx.get("mode") == "and"
                        else not is_false_jump
                    )
                    and _cond_chain_next(insts, addr_to_idx, cond_ctx["last_jump"], i, end_idx)
                ):
                    cond_ctx["conds"].append(raw_cond)
                    cond_ctx["last_jump"] = i
                    if cond_ctx.get("mode") == "and":
                        # and 链：所有条件共用同一段 body，body 紧跟最后一个跳转。
                        out_lines.extend(
                            eval_range(
                                i + 1,
                                end_idx,
                                cur_indent,
                                stack,
                                cond_ctx=cond_ctx,
                            )
                        )
                    else:
                        # and_not 链（`not (A or B)` 形态）：条件取反后合并，
                        # body 同样紧跟最后一个跳转。
                        out_lines.extend(
                            eval_range(
                                i + 1,
                                end_idx,
                                cur_indent,
                                stack,
                                cond_ctx=cond_ctx,
                            )
                        )
                    return out_lines

                # then-branch is i+1 .. jump_or_target
                then_end = target_idx
                else_start = target_idx
                else_end = target_idx
                # else 分支只在跳转目标落在当前子区间内时存在；目标在外说明这个
                # if 是外层结构的一部分，else 由外层负责。
                has_else = False
                # POP_JUMP_IF_TRUE 的分支布局与 IF_FALSE 相反：跳转目标是"条件为真"
                # 的分支，回落块是"条件为假"的分支。早先只在 IF_FALSE 下探测 else，
                # 于是 `if not pLeft: a else: b` 被还原成"先算 a 再无条件算 b"，
                # 分支语义整个反掉（原厂 CPSICORRV 就因此把 mL1 写成 None）。
                if target_idx < end_idx:
                    # if last of then is JUMP_FORWARD over else
                    # 3.11 会在跳转指令后插入 CACHE 占位，所以要跳过 CACHE
                    # 再回看真正的收尾跳转；早先没跳 CACHE，导致 else 分支
                    # 整体丢失、被当作顺序代码平铺到 if 之后。
                    j = target_idx - 1
                    while j > i and insts[j].opname == "CACHE":
                        j -= 1
                    if j > i and insts[j].opname in (
                        "JUMP_FORWARD",
                        "JUMP_ABSOLUTE",
                        "JUMP_BACKWARD",
                    ):
                        jump_dest = insts[j].argval
                        if isinstance(jump_dest, int) and jump_dest > target:
                            then_end = j
                            else_start = target_idx
                            else_end = min(addr_to_idx.get(jump_dest, end_idx), end_idx)
                            has_else = else_end > else_start

                if is_false_jump:
                    # and 链：跳到同一目标上的多个条件合并成一个复合条件。
                    # 即使没有 else 分支也要建 ctx——`if A and B:` 编译后两个
                    # 条件共用同一个跳转目标，只是目标处没有 else 代码块。
                    ctx = {
                        "target": target,
                        "mode": "and",
                        "conds": [raw_cond],
                        "last_jump": i,
                    }
                    then_lines = eval_range(
                        i + 1,
                        then_end,
                        cur_indent + 1,
                        stack,
                        cond_ctx=ctx,
                    )
                    out_lines.append(f"{pad}if {' and '.join(ctx['conds'])}:")
                elif has_else:
                    # 目标块 = 条件为真的分支；回落块 = 条件为假的分支。
                    # 多个 IF_TRUE 跳到同一目标时是 `not (A or B)` 形态，
                    # 合并后条件取反，body 仍是回落块，else 是目标块。
                    ctx = {
                        "target": target,
                        "mode": "and_not",
                        "conds": [raw_cond],
                        "last_jump": i,
                    }
                    then_lines = eval_range(
                        i + 1,
                        then_end,
                        cur_indent + 1,
                        stack,
                        cond_ctx=ctx,
                    )
                    out_lines.append(
                        f"{pad}if {' and '.join(f'(not {c})' for c in ctx['conds'])}:"
                    )
                else:
                    then_lines = eval_range(i + 1, then_end, cur_indent + 1, stack)
                    out_lines.append(f"{pad}if {cond}:")
                out_lines.extend(then_lines or [f"{pad}    pass"])
                if has_else:
                    out_lines.append(f"{pad}else:")
                    else_lines = eval_range(else_start, else_end, cur_indent + 1, stack)
                    out_lines.extend(else_lines or [f"{pad}    pass"])
                    i = else_end
                else:
                    i = target_idx
                continue

            if op in ("JUMP_FORWARD", "JUMP_ABSOLUTE", "JUMP_BACKWARD"):
                # bare jump usually ends a then-branch; handled by parent
                i += 1
                continue

            if op == "GET_ITER":
                # leave iterable on stack for FOR_ITER
                i += 1
                continue

            if op == "FOR_ITER":
                iter_expr = _strip_outer_parens(str(stack.pop())) if stack else "()"
                body_end_addr = argval
                body_end_idx = addr_to_idx.get(body_end_addr, end_idx)
                # next should store loop var
                store = insts[i + 1] if i + 1 < end_idx else None
                if store and store.opname in ("STORE_FAST", "STORE_NAME"):
                    loop_var = str(store.argval)
                    body_start = i + 2
                else:
                    loop_var = "_item"
                    body_start = i + 1
                out_lines.append(f"{pad}for {loop_var} in {iter_expr}:")
                body_lines = eval_range(body_start, body_end_idx, cur_indent + 1, stack)
                out_lines.extend(body_lines or [f"{pad}    pass"])
                i = body_end_idx
                continue

            if op == "FORMAT_VALUE":
                # used in f-strings; keep simple
                val = stack.pop()
                stack.append(f"format({_strip_outer_parens(str(val))})")
                i += 1
                continue

            if op == "BUILD_STRING":
                parts = [str(stack.pop()) for _ in range(arg)][::-1]
                stack.append(" + ".join(_wrap(_strip_outer_parens(p)) for p in parts))
                i += 1
                continue

            if op in ("IMPORT_NAME", "IMPORT_FROM", "IMPORT_STAR"):
                # shouldn't appear inside functions often
                i += 1
                continue

            if op == "PUSH_EXC_INFO":
                # 异常处理：3.11 用异常表而非字节码描述 try/except。
                # 这里不做完整的 try 还原，保留一个占位异常对象，
                # 让 try 块与 handler 块按原顺序线性还原。
                stack.append("__exc__")
                i += 1
                continue

            if op == "POP_EXCEPT":
                if stack:
                    stack.pop()
                i += 1
                continue

            if op == "CHECK_EXC_MATCH":
                if len(stack) >= 2:
                    stack.pop()
                    stack.pop()
                stack.append("True")
                i += 1
                continue

            if op == "RERAISE":
                if stack:
                    stack.pop()
                out_lines.append(f"{pad}raise")
                i += 1
                continue

            if op == "RAISE_VARARGS":
                if stack:
                    exc = stack.pop()
                    out_lines.append(f"{pad}raise {exc}")
                else:
                    out_lines.append(f"{pad}raise")
                i += 1
                continue

            if op == "CONTAINS_OP":
                right = _strip_outer_parens(str(stack.pop())) if stack else "()"
                left = _strip_outer_parens(str(stack.pop())) if stack else "None"
                keyword = "not in" if arg else "in"
                stack.append(f"({left} {keyword} {right})")
                i += 1
                continue

            if op == "BUILD_SLICE":
                items = [_strip_outer_parens(str(stack.pop())) for _ in range(arg)][::-1]
                stack.append("slice(%s)" % ", ".join(items))
                i += 1
                continue

            if op == "MAKE_FUNCTION":
                if stack:
                    stack.pop()
                stack.append("__func__")
                i += 1
                continue

            if op in ("JUMP_IF_TRUE_OR_POP", "JUMP_IF_FALSE_OR_POP"):
                # 短路求值（a and b / a or b）：左值留在栈上，真时继续求值右侧，
                # 假时丢弃右侧结果。
                left = stack[-1] if stack else "False"
                target = argval if isinstance(argval, int) else arg
                tgt_idx = min(addr_to_idx.get(target, end_idx), end_idx)
                if tgt_idx <= i + 1:
                    if stack:
                        stack.pop()
                    stack.append(left)
                    i += 1
                    continue
                captured = []
                sub_lines = eval_range(
                    i + 1,
                    tgt_idx,
                    cur_indent,
                    stack,
                    capture_stack=captured,
                )
                out_lines.extend(sub_lines)
                right = captured[-1] if captured else "None"
                if stack:
                    stack.pop()
                if op == "JUMP_IF_FALSE_OR_POP":
                    stack.append(f"({right} if {left} else {left})")
                else:
                    stack.append(f"({left} if {left} else {right})")
                i = tgt_idx
                continue

            # Unsupported opcode: bail to CFG-ish fallback by raising
            raise RuntimeError(f"Unsupported opcode in py311 decompiler: {op}")

        if capture_stack is not None:
            capture_stack.extend(stack)
        if capture_out is not None:
            capture_out.extend(stack)
        return out_lines

    lines = eval_range(0, n_insts, indent)
    return lines or ["    " * indent + "pass"]


def _decompile_body_safe(co, opc, indent: int = 1) -> List[str]:
    try:
        lines = _decompile_body(co, opc, indent=indent)
        test_src = "def _test_(s):\n" + "\n".join(lines) + "\n"
        ast.parse(test_src)
        return lines
    except Exception:
        # Fallback: emit a readable stub that still exposes signature for tooling.
        pad = "    " * indent
        return [
            f"{pad}raise NotImplementedError(",
            f"{pad}    'py311 fallback stub for {getattr(co, 'co_name', '?')}'",
            f"{pad})",
        ]


def decompile_pyc311_bytes(
    raw_pyc: bytes,
    group_override: str = None,
    tooltip_short: str = None,
    tooltip_long: str = None,
    ports: int = None,
    default_overrides: dict = None,
    only_func: str = None,
    use_p2_cmp: bool = False,
) -> str:
    ver = detect_pyc_version(raw_pyc)
    if not ver.startswith("3"):
        raise ValueError(f"decompile_pyc311_bytes expected 3.x pyc, got {ver}")

    version, opc, co = _load_code311(raw_pyc)
    insts = _iter_instrs(co, opc)

    imports = [
        "# -*- coding: utf-8 -*-",
        "#coding=utf-8",
        "import sys",
        "try:",
        "    reload(sys)",
        "    sys.setdefaultencoding('utf-8')",
        "except (NameError, AttributeError):",
        "    pass",
        "from varmain.primitiv import *",
        "from varmain.var_basic import *",
        "from varmain.custom import *",
        "from aqa.math import *",
    ]
    seen_imports = {
        "varmain.primitiv",
        "varmain.var_basic",
        "varmain.custom",
        "aqa.math",
        "pyvariant",
        "pybasmath",
    }
    globals_lines: List[str] = []
    functions = {}  # name -> (code, defaults)
    activate_meta = {}  # fn -> type_str

    stack: List[Any] = []
    pending_kw_names = None
    i = 0
    while i < len(insts):
        ins = insts[i]
        op = ins.opname
        arg = ins.arg
        argval = ins.argval

        if op in ("CACHE", "RESUME", "PRECALL", "NOP", "EXTENDED_ARG", "PUSH_NULL"):
            if op == "PUSH_NULL":
                stack.append(_NULL)
            i += 1
            continue

        if op == "LOAD_CONST":
            stack.append(argval)
            i += 1
            continue

        if op == "BUILD_TUPLE":
            # 模块级用 BUILD_TUPLE 拼出函数的 __defaults__ 元组，
            # 元素是常量原值，直接保留即可。
            items = [stack.pop() if stack else None for _ in range(arg)][::-1]
            stack.append(_TupleLit(items))
            i += 1
            continue

        if op in ("LOAD_NAME", "LOAD_GLOBAL"):
            stack.append(("NAME", str(argval)))
            i += 1
            continue

        if op == "IMPORT_NAME":
            mod_name = str(argval)
            fromlist = stack.pop() if stack else None
            _level = stack.pop() if stack else 0
            if i + 1 < len(insts) and insts[i + 1].opname == "IMPORT_STAR":
                if mod_name not in seen_imports:
                    imports.append(f"from {mod_name} import *")
                    seen_imports.add(mod_name)
                if stack and stack[-1] is _NULL:
                    stack.pop()
                i += 2
                continue
            if i + 1 < len(insts) and insts[i + 1].opname == "IMPORT_FROM":
                # chain of IMPORT_FROM + STORE_NAME
                j = i + 1
                names = []
                while j < len(insts) and insts[j].opname == "IMPORT_FROM":
                    names.append(str(insts[j].argval))
                    j += 1
                    if j < len(insts) and insts[j].opname in ("STORE_NAME", "STORE_FAST"):
                        j += 1
                if mod_name not in ("sys", "aqa.debug.trace"):
                    imports.append(f"from {mod_name} import {', '.join(names)}")
                # optional POP_TOP after import
                if j < len(insts) and insts[j].opname == "POP_TOP":
                    j += 1
                i = j
                continue
            if mod_name not in seen_imports:
                imports.append(f"import {mod_name}")
                seen_imports.add(mod_name)
            # the module object is bound by the import statement itself;
            # pushing a marker keeps STORE_NAME from emitting "math = None"
            stack.append(_ModuleRef(mod_name))
            i += 1
            continue

        if op == "MAKE_FUNCTION":
            flags = arg or 0
            code_obj = stack.pop()
            defaults = []
            if flags & 0x01:
                defs = stack.pop()
                if isinstance(defs, _TupleLit):
                    # 运行时用 BUILD_TUPLE 拼出来的默认值元组
                    defaults = list(defs.items)
                elif isinstance(defs, tuple):
                    defaults = list(defs)
                else:
                    defaults = [defs]
            if flags & 0x02:
                stack.pop()  # kwdefaults
            if flags & 0x04:
                stack.pop()  # annotations
            if flags & 0x08:
                stack.pop()  # closure
            stack.append(("FUNC", code_obj, defaults))
            i += 1
            continue

        if op == "STORE_NAME":
            name = str(argval)
            val = stack.pop() if stack else None
            if isinstance(val, tuple) and val and val[0] == "FUNC":
                _tag, fco, defaults = val
                if only_func is None or fco.co_name == only_func or name == only_func:
                    functions[name] = (fco, defaults)
            elif isinstance(val, _ModuleRef):
                # bound by the import statement, nothing to emit
                pass
            elif only_func is None:
                globals_lines.append(f"{name} = {_format_const(val)}")
            i += 1
            continue

        if op == "KW_NAMES":
            pending_kw_names = argval if isinstance(argval, tuple) else tuple(argval or ())
            i += 1
            continue

        if op in ("CALL", "CALL_FUNCTION", "CALL_METHOD"):
            argc = arg or 0
            n_kw = len(pending_kw_names) if pending_kw_names else 0
            kw_vals = []
            if n_kw:
                kw_vals = [stack.pop() for _ in range(n_kw)][::-1]
                pending_kw_names = None
                n_pos = max(0, argc - n_kw)
            else:
                n_pos = argc
            pos_items = [stack.pop() for _ in range(n_pos)][::-1]
            fn = stack.pop() if stack else None
            while fn is _NULL and stack:
                fn = stack.pop()
            if stack and stack[-1] is _NULL:
                stack.pop()

            fn_name = None
            if isinstance(fn, tuple) and fn and fn[0] == "NAME":
                fn_name = fn[1]
            # activate(FUNC, type_str, '@VarDataDefault0')
            if fn_name == "activate" and pos_items:
                target = pos_items[0]
                type_str = pos_items[1] if len(pos_items) > 1 else ""
                tname = None
                if isinstance(target, tuple) and target and target[0] == "NAME":
                    tname = target[1]
                elif isinstance(target, str):
                    tname = target
                if tname:
                    activate_meta[tname] = type_str if isinstance(type_str, str) else str(type_str)
            # discard call result
            stack.append(None)
            i += 1
            continue

        if op == "POP_TOP":
            if stack:
                stack.pop()
            i += 1
            continue

        if op == "RETURN_VALUE":
            break

        # ignore leftover module ops
        i += 1

    body_blocks = []
    for fname, (fco, defaults) in functions.items():
        if only_func and fname != only_func and fco.co_name != only_func:
            continue
        if default_overrides:
            # apply by name alignment from the end
            defaults = list(defaults)
        dec_lines = []
        type_str = activate_meta.get(fname) or activate_meta.get(fco.co_name)
        if type_str or group_override or tooltip_short:
            grp = group_override or _group_from_aqa(type_str or "")
            ts = (tooltip_short or fco.co_name).replace('"', "'")
            tl = (tooltip_long or ts).replace('"', "'")
            p_cnt = ports if ports is not None else 1
            dec_lines.append(
                f'@activate(Group="{grp}", TooltipShort="{ts}", TooltipLong="{tl}", LengthUnit="mm", Ports={p_cnt})'
            )
            dec_lines.append('@group("MainDimensions")')
            param_map = dict(_parse_aqa_params(type_str or ""))
            n_pos = fco.co_argcount
            pos_args = list(fco.co_varnames[:n_pos])
            for arg_name in pos_args[1:]:
                if arg_name == "ID":
                    dec_lines.append('@param(ID=STRING, TooltipShort="组件标识")')
                    continue
                ptype = param_map.get(arg_name, "LENGTH")
                dec_lines.append(f'@param({arg_name}={ptype}, TooltipShort="{arg_name}")')

        header = _format_func_header_py311(fco, defaults)
        fn_lines = _decompile_body_safe(fco, opc, indent=1)
        body_blocks.append("\n".join(dec_lines + [header] + fn_lines))

    # Pure re-export modules (no defs): keep imports only.
    full_parts = ["\n".join(imports)]
    if globals_lines:
        full_parts.append("\n".join(globals_lines))
    full_parts.extend(body_blocks)
    return "\n\n\n".join(full_parts) + "\n"
