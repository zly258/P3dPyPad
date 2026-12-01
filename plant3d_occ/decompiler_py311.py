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
            parts.append(f"{arg}={_format_const(defaults[def_idx])}")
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


def _decompile_body(co, opc, indent: int = 1) -> List[str]:
    insts = _iter_instrs(co, opc)
    addr_to_idx = {ins.offset: idx for idx, ins in enumerate(insts)}
    n_insts = len(insts)

    def eval_range(start_idx: int, end_idx: int, cur_indent: int) -> List[str]:
        out_lines: List[str] = []
        stack: List[Any] = []
        pending_kw_names: Optional[Tuple[str, ...]] = None
        i = start_idx
        pad = "    " * cur_indent

        while i < end_idx:
            ins = insts[i]
            op = ins.opname
            arg = ins.arg
            argval = ins.argval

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
                if len(items) == 1:
                    stack.append(f"({items[0]},)")
                else:
                    stack.append(f"({', '.join(items)})")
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

            if op in ("CALL", "CALL_FUNCTION", "CALL_METHOD", "CALL_FUNCTION_EX"):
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
                for k in range(arg):
                    nxt = insts[i + 1 + k] if i + 1 + k < end_idx else None
                    if nxt and nxt.opname in ("STORE_FAST", "STORE_NAME"):
                        targets.append(str(nxt.argval))
                    else:
                        ok = False
                        break
                if not ok:
                    raise RuntimeError("Complex UNPACK_SEQUENCE")
                out_lines.append(f"{pad}{', '.join(targets)} = {seq}")
                i += 1 + arg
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
                cond = _strip_outer_parens(str(stack.pop())) if stack else "False"
                negate = op.endswith("_IF_TRUE")
                if negate:
                    cond = f"(not {cond})"
                target = argval if isinstance(argval, int) else arg
                target_idx = addr_to_idx.get(target, end_idx)

                # then-branch is i+1 .. jump_or_target
                then_end = target_idx
                else_start = target_idx
                else_end = target_idx
                # if last of then is JUMP_FORWARD over else
                if target_idx - 1 > i and insts[target_idx - 1].opname in (
                    "JUMP_FORWARD",
                    "JUMP_ABSOLUTE",
                    "JUMP_BACKWARD",
                ):
                    then_end = target_idx - 1
                    jump_dest = insts[target_idx - 1].argval
                    else_start = target_idx
                    else_end = addr_to_idx.get(jump_dest, end_idx)

                out_lines.append(f"{pad}if {cond}:")
                then_lines = eval_range(i + 1, then_end, cur_indent + 1)
                out_lines.extend(then_lines or [f"{pad}    pass"])
                if else_end > else_start:
                    out_lines.append(f"{pad}else:")
                    else_lines = eval_range(else_start, else_end, cur_indent + 1)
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
                body_lines = eval_range(body_start, body_end_idx, cur_indent + 1)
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

            # Unsupported opcode: bail to CFG-ish fallback by raising
            raise RuntimeError(f"Unsupported opcode in py311 decompiler: {op}")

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
            i += 1
            continue

        if op == "MAKE_FUNCTION":
            flags = arg or 0
            code_obj = stack.pop()
            defaults = []
            if flags & 0x01:
                defs = stack.pop()
                if isinstance(defs, tuple):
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
