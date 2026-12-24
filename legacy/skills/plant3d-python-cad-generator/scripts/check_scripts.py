# -*- coding: utf-8 -*-
"""AutoCAD Plant 3D 参数化脚本离线静态预检工具。

可独立运行（无需 AutoCAD），在提交或真机批测前一次性拦截常见致命问题：
1. Python 语法错误（compile）；
2. 元数据缺失（缺 @activate、缺入口函数、缺同名 CSV，可选 --no-csv-check）；
3. 大小写冲突 @param 参数名（如 D/d、H/h、L/l —— Plant 3D 2019 C# PresetReader 大小写不敏感导致串值）；
4. 原语导入归属错误（调用 SPHERE/LOFT/CORNERBOX 但未从 varmain.var_basic 导入）及非真机体素（EXTRUSION/HEXPRISM）；
5. 极薄空心 CYLINDER 字面量（CYLINDER(..., H<3.0, O>0) —— Plant 3D ACIS 易抛 eInvalidInput）；
6. 宿主机不支持的方法调用（.clone()）；
7. 告警项：tuple(*.pointAt(...))/tuple(*.directionAt(...))（真机 mPoint 不可迭代）、
   from __future__ import（与 DEV_PROXY 热重载冲突）、TooltipShort/TooltipLong 含未转义 XML 字符 (<, >, &)。

用法：
    python legacy/skills/plant3d-python-cad-generator/scripts/check_scripts.py <脚本或目录...>
    python legacy/skills/plant3d-python-cad-generator/scripts/check_scripts.py pyscripts/custom_scripts pyscripts/supports --json
"""
from __future__ import print_function

import argparse
import ast
import json
import os
import re
import sys

for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

# 尝试定位同仓库的 plant3d_occ，用于复用 catalog.model.inspect_script
_here = os.path.abspath(__file__)
for _ in range(6):
    _here = os.path.dirname(_here)
    if os.path.isdir(os.path.join(_here, "plant3d_occ")):
        if _here not in sys.path:
            sys.path.insert(0, _here)
        break

SKIP_BASENAMES = {
    "__init__.py",
    "DEV_PROXY.py",
    "sitecustomize.py",
    "dev_core.py",
}

VAR_BASIC_ONLY_SYMBOLS = ("SPHERE", "LOFT", "CORNERBOX")
NON_HOST_PRIMITIVES = ("EXTRUSION", "HEXPRISM")
THIN_HOLLOW_H_LIMIT = 3.0


def _collect_py_files(paths):
    files = []
    seen = set()
    for p in paths:
        ap = os.path.abspath(p)
        if os.path.isfile(ap) and ap.endswith(".py"):
            if os.path.basename(ap) not in SKIP_BASENAMES and ap not in seen:
                seen.add(ap)
                files.append(ap)
        elif os.path.isdir(ap):
            for root, dirs, fnames in os.walk(ap):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
                for fn in sorted(fnames):
                    if not fn.endswith(".py") or fn in SKIP_BASENAMES:
                        continue
                    fp = os.path.join(root, fn)
                    if fp not in seen:
                        seen.add(fp)
                        files.append(fp)
    return files


def _const_number(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        val = _const_number(node.operand)
        return (-val) if val is not None else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
        return _const_number(node.operand)
    return None


def _is_zero_or_nonpos_literal(node):
    if node is None:
        return True
    v = _const_number(node)
    return v is not None and v <= 0.0


def _inspect_metadata(path, source, tree, check_csv=True):
    errors = []
    warnings = []
    used_model = False
    try:
        from plant3d_occ.catalog.model import inspect_script
        job = inspect_script(path)
        used_model = True
        skip = job.get("skip_reason") or ""
        if skip:
            if "没有同名 CSV" in skip and not check_csv:
                pass
            else:
                errors.append((1, "META", u"元数据校验未通过：%s" % skip))
    except Exception:
        used_model = False

    if not used_model:
        has_activate = "@activate" in source or re.search(r"\bactivate\s*\(", source) is not None
        if not has_activate:
            errors.append((1, "NO_ACTIVATE", u"缺少 @activate 装饰器"))
        has_entry = any(isinstance(n, ast.FunctionDef) and n.args.args and n.args.args[0].arg == "s" for n in tree.body)
        if not has_entry:
            errors.append((1, "NO_ENTRY", u"未找到首参数为 s 的入口函数"))
        if check_csv:
            csv_path = os.path.splitext(path)[0] + ".csv"
            if not os.path.isfile(csv_path):
                errors.append((1, "NO_CSV", u"缺少同名 CSV 预设文件：%s" % os.path.basename(csv_path)))
    return errors, warnings


def check_script(path, check_csv=True):
    """对单个 Plant 3D 脚本执行静态预检，返回 items 列表。"""
    items = []
    rel = path

    def add(line, severity, code, message):
        items.append({
            "file": rel,
            "line": int(line or 1),
            "severity": severity,
            "code": code,
            "message": message,
        })

    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fp:
            source = fp.read()
    except Exception as exc:
        add(1, "error", "READ_FAIL", u"无法读取文件：%s" % exc)
        return items

    # 1. Python syntax check
    try:
        compile(source, path, "exec")
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        add(getattr(exc, "lineno", 1), "error", "SYNTAX", u"Python 语法错误：%s" % exc.msg)
        return items

    # 2. Metadata & CSV check
    meta_errs, meta_warns = _inspect_metadata(path, source, tree, check_csv=check_csv)
    for ln, code, msg in meta_errs:
        add(ln, "error", code, msg)
    for ln, code, msg in meta_warns:
        add(ln, "warning", code, msg)

    # 3. Inspect imports & top-level definitions
    has_var_basic_star = False
    imported_from_var_basic = set()
    local_defs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            local_defs.add(node.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == "varmain.var_basic":
                for alias in node.names:
                    if alias.name == "*":
                        has_var_basic_star = True
                    else:
                        imported_from_var_basic.add(alias.asname or alias.name)
            elif mod == "__future__":
                add(node.lineno, "warning", "FUTURE_IMPORT",
                    u"包含 from __future__ import（与 DEV_PROXY.py 热重载拼接冲突，请改用显式浮点字面量）")

    # 4. Case-insensitive duplicate @param names
    param_lines = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "param":
            for kw in node.keywords:
                if kw.arg in ("TooltipShort", "TooltipLong", "Ask4Dist", "Group", "Default"):
                    continue
                if kw.arg:
                    key = kw.arg.lower()
                    param_lines.setdefault(key, []).append((kw.arg, node.lineno))
    for key, entries in sorted(param_lines.items()):
        distinct = []
        for name, ln in entries:
            if name not in [d[0] for d in distinct]:
                distinct.append((name, ln))
        if len(distinct) > 1:
            names_str = "/".join(d[0] for d in distinct)
            add(distinct[1][1], "error", "PARAM_CASE_COLLISION",
                u"@param 参数名存在仅大小写不同的冲突 (%s)：Plant 3D 2019 C# PresetReader 不区分大小写会导致串值，请改用语义后缀" % names_str)

    # 5. Walk AST calls for import ownership, thin hollow CYLINDER, .clone(), tuple(pointAt), XML chars
    reported_missing_vb = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        # 5a. VAR_BASIC_ONLY_SYMBOLS used without varmain.var_basic import
        if isinstance(node.func, ast.Name) and node.func.id in VAR_BASIC_ONLY_SYMBOLS:
            sym = node.func.id
            if (not has_var_basic_star) and (sym not in imported_from_var_basic) and (sym not in local_defs):
                if sym not in reported_missing_vb:
                    reported_missing_vb.add(sym)
                    add(node.lineno, "error", "IMPORT_OWNERSHIP",
                        u"调用了 %s 但未从 varmain.var_basic 导入（Plant 3D 真机 varmain.primitiv 不导出 %s，会抛 NameError）"
                        % (sym, sym))

        # 5b. Ultra-thin hollow CYLINDER(s, ..., H=<literal < 3.0>, O=<non-zero>)
        if isinstance(node.func, ast.Name) and node.func.id == "CYLINDER":
            kw_map = {k.arg: k.value for k in node.keywords if k.arg}
            h_node = kw_map.get("H")
            o_node = kw_map.get("O")
            if h_node is None and len(node.args) >= 3:
                h_node = node.args[2]
            if o_node is None and len(node.args) >= 4:
                o_node = node.args[3]
            h_val = _const_number(h_node) if h_node is not None else None
            if h_val is not None and 0.0 < h_val < THIN_HOLLOW_H_LIMIT and not _is_zero_or_nonpos_literal(o_node):
                add(node.lineno, "error", "THIN_HOLLOW_CYLINDER",
                    u"极薄空心 CYLINDER (H=%g mm < %.1f mm 且 O>0)：Plant 3D 2019/2026 ACIS 易报 RuntimeError: eInvalidInput，请改为实心圆柱+布尔挖孔、加厚 H 或改用 BOX"
                    % (h_val, THIN_HOLLOW_H_LIMIT))
            elif h_val is not None and h_val <= 0.0:
                add(node.lineno, "error", "NONPOS_CYLINDER",
                    u"CYLINDER 高度 H=%g <= 0：Plant 3D ACIS 会抛 RuntimeError: eInvalidInput" % h_val)

        # 5c. Unsupported .clone()
        if isinstance(node.func, ast.Attribute) and node.func.attr == "clone":
            add(node.lineno, "error", "UNSUPPORTED_CLONE",
                u"调用了 .clone()：Plant 3D 宿主 pyvariant.p3dprimitive 没有 clone 方法，请重新构造几何体")

        # 5d. tuple(x.pointAt(...)) or tuple(x.directionAt(...))
        if isinstance(node.func, ast.Name) and node.func.id in ("tuple", "list") and len(node.args) == 1:
            arg0 = node.args[0]
            if isinstance(arg0, ast.Call) and isinstance(arg0.func, ast.Attribute) and arg0.func.attr in ("pointAt", "directionAt"):
                add(node.lineno, "warning", "MPOINT_TUPLE",
                    u"对 .%s() 结果调用 %s()：Plant 3D 真机返回的 mPoint/mVector 不可迭代，会抛 TypeError（请直接传给 s.setPoint 或使用 .x()/.y()/.z()）"
                    % (arg0.func.attr, node.func.id))

        # 5e. XML illegal chars (<, >, &) in TooltipShort / TooltipLong
        if isinstance(node.func, ast.Name) and node.func.id in ("activate", "group", "param", "enum"):
            for kw in node.keywords:
                if kw.arg in ("TooltipShort", "TooltipLong") and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    bad_chars = [ch for ch in ("<", ">", "&") if ch in kw.value.value]
                    if bad_chars:
                        add(node.lineno, "warning", "XML_ILLEGAL_CHAR",
                            u"%s 包含未转义 XML 非法字符 %s，PLANTREGISTERCUSTOMSCRIPTS 写 variants.xml 会导致解析失败"
                            % (kw.arg, "".join(bad_chars)))

        # 5f. ELLIPSOIDHEAD extra keyword args (H=/A=/...) or positional args
        if isinstance(node.func, ast.Name) and node.func.id == "ELLIPSOIDHEAD":
            if len(node.args) > 1:
                add(node.lineno, "error", "ELLIPSOIDHEAD_POS_ARGS",
                    u"ELLIPSOIDHEAD 传入了位置参数：Plant 3D 真机仅接受 ELLIPSOIDHEAD(s, R=...) 关键字形式，位置参数会直接报 TypeError")
            extra_kws = [kw.arg for kw in node.keywords if kw.arg and kw.arg != "R"]
            if extra_kws:
                add(node.lineno, "warning", "ELLIPSOIDHEAD_EXTRA_KW",
                    u"ELLIPSOIDHEAD 传入额外关键字参数 (%s)：Plant 3D 真机静默忽略这些参数，高度恒为 0.5089454*R；请改用 o.parameters()['H'] 读取真实高度，或换用可调高度体素"
                    % ", ".join(extra_kws))

        # 5g. Non-host offline-only primitives (EXTRUSION / HEXPRISM)
        if isinstance(node.func, ast.Name) and node.func.id in NON_HOST_PRIMITIVES:
            sym = node.func.id
            if sym not in local_defs:
                add(node.lineno, "error", "NON_HOST_PRIMITIVE",
                    u"调用了 %s：Plant 3D 真机无此体素（仅 legacy 离线可用），请改用 3-BOX intersectWith 或原生体素组合"
                    % sym)

    # 6. HEX_UNION_PATTERN: 同一函数内 3 个 BOX + rotateZ(±60/±120) + uniteWith 拼六角
    def _call_contains_box(expr):
        for sub in ast.walk(expr):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == "BOX":
                return True
        return False

    def _has_hex_rotate_z(expr):
        for sub in ast.walk(expr):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr == "rotateZ":
                if sub.args:
                    ang = _const_number(sub.args[0])
                    if ang is not None and any(abs(abs(ang) - target) < 1e-3 for target in (60.0, 120.0)):
                        return True
        return False

    for fn_node in ast.walk(tree):
        if not isinstance(fn_node, ast.FunctionDef):
            continue
        box_count = 0
        hex_rot_vars = set()
        hex_rot_count = 0
        unite_with_hex_var = 0
        first_unite_line = None

        # 仅扫描当前函数体（不跨入嵌套 def），分两遍确保变量收集不依赖遍历顺序
        fn_nodes = []
        stack = list(reversed(fn_node.body))
        while stack:
            cur = stack.pop()
            if isinstance(cur, ast.FunctionDef):
                continue
            fn_nodes.append(cur)
            children = list(ast.iter_child_nodes(cur))
            for child in reversed(children):
                stack.append(child)

        for cur in fn_nodes:
            if isinstance(cur, ast.Assign) and len(cur.targets) == 1 and isinstance(cur.targets[0], ast.Name):
                var_name = cur.targets[0].id
                if _call_contains_box(cur.value) and _has_hex_rotate_z(cur.value):
                    hex_rot_vars.add(var_name)
            elif isinstance(cur, ast.Call):
                if isinstance(cur.func, ast.Name) and cur.func.id == "BOX":
                    box_count += 1
                elif isinstance(cur.func, ast.Attribute) and cur.func.attr == "rotateZ":
                    if cur.args:
                        ang = _const_number(cur.args[0])
                        if ang is not None and any(abs(abs(ang) - target) < 1e-3 for target in (60.0, 120.0)):
                            hex_rot_count += 1
                            if isinstance(cur.func.value, ast.Name):
                                hex_rot_vars.add(cur.func.value.id)

        for cur in fn_nodes:
            if isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute) and cur.func.attr == "uniteWith":
                if cur.args:
                    a0 = cur.args[0]
                    if (isinstance(a0, ast.Name) and a0.id in hex_rot_vars) or (
                        _call_contains_box(a0) and _has_hex_rotate_z(a0)
                    ):
                        unite_with_hex_var += 1
                        if first_unite_line is None:
                            first_unite_line = cur.lineno

        if box_count >= 3 and hex_rot_count >= 2 and unite_with_hex_var >= 2:
            add(first_unite_line or fn_node.lineno, "warning", "HEX_UNION_PATTERN",
                u"函数 %s 使用 3×BOX + rotateZ(±60/±120) + uniteWith 拼正六棱柱（32 面共面分片、易出对角三角缝且耗时）；请改用 3×BOX intersectWith 标准写法（原始 8 面干净）"
                % fn_node.name)

    return items


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plant 3D 参数化脚本离线静态预检工具")
    parser.add_argument("paths", nargs="+", help="脚本文件或目录路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON 摘要")
    parser.add_argument("--no-csv-check", action="store_true", help="跳过同名 CSV 存在性检查")
    args = parser.parse_args(argv)

    files = _collect_py_files(args.paths)
    all_items = []
    files_with_errors = set()
    files_with_warnings = set()
    code_counts = {}

    for fp in files:
        res = check_script(fp, check_csv=not args.no_csv_check)
        for it in res:
            all_items.append(it)
            code_counts[it["code"]] = code_counts.get(it["code"], 0) + 1
            if it["severity"] == "error":
                files_with_errors.add(fp)
            else:
                files_with_warnings.add(fp)

    err_count = sum(1 for it in all_items if it["severity"] == "error")
    warn_count = sum(1 for it in all_items if it["severity"] == "warning")
    summary = {
        "total": len(files),
        "ok": err_count == 0,
        "errors": err_count,
        "warnings": warn_count,
        "files_with_errors": len(files_with_errors),
        "files_with_warnings": len(files_with_warnings),
        "by_code": code_counts,
        "items": all_items,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        for it in all_items:
            tag = "ERROR" if it["severity"] == "error" else "WARN "
            print("%s:%d: [%s] [%s] %s" % (it["file"], it["line"], tag, it["code"], it["message"]))
        print("-" * 72)
        print("共检查 %d 个脚本：错误 %d 条（涉及 %d 文件），告警 %d 条（涉及 %d 文件）"
              % (len(files), err_count, len(files_with_errors), warn_count, len(files_with_warnings)))
        if code_counts:
            print("按类型统计：%s" % ", ".join("%s=%d" % (k, v) for k, v in sorted(code_counts.items())))

    return 0 if err_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
