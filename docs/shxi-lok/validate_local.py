# -*- coding: utf-8 -*-
"""Local zero-dependency static validator for SHXI-LOK Plant 3D custom scripts."""

import ast
import csv
import glob
import io
import os
import sys
import tokenize


def validate_pair(py_path):
    errors = []
    stem = os.path.splitext(os.path.basename(py_path))[0]
    csv_path = os.path.splitext(py_path)[0] + ".csv"

    raw = open(py_path, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("UTF-8 BOM detected")
    text = raw.decode("utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "# -*- coding: utf-8 -*-":
        errors.append("Line 1 must be '# -*- coding: utf-8 -*-'")
    if "from __future__ import" in text:
        errors.append("Forbidden 'from __future__ import'")

    tree = ast.parse(text, filename=py_path)
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            errors.append("f-string found at line %d" % node.lineno)

    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.STRING and any(ord(c) > 127 for c in tok.string):
            prefix = tok.string.split('"')[0].split("'")[0].lower()
            if "u" not in prefix:
                errors.append("Non-ASCII string without u-prefix at line %d" % tok.start[0])

    entry_fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == stem), None)
    if entry_fn is None:
        return ["Missing entry function %s" % stem], 0

    decs = entry_fn.decorator_list
    for ln in range(decs[0].lineno, entry_fn.lineno):
        s = lines[ln - 1].strip()
        if not s or s.startswith("#"):
            errors.append("Blank/comment line in decorator block at line %d" % ln)

    param_names = []
    for d in decs:
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "param":
            pkw = {kw.arg: kw.value for kw in d.keywords}
            pnames = [k for k in pkw if k not in {"TooltipShort", "TooltipLong", "Ask4Dist", "DisplayName"}]
            if len(pnames) == 1:
                param_names.append(pnames[0])

    args = [a.arg for a in entry_fn.args.args]
    defaults = [ast.literal_eval(d) for d in entry_fn.args.defaults]
    default_map = dict(zip(args[len(args) - len(defaults):], defaults))

    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if rows[0][0] != "预设名" or rows[0][1:] != param_names:
        errors.append("CSV header mismatch: %r vs %r" % (rows[0], ["预设名"] + param_names))
    for i, pname in enumerate(param_names):
        if abs(float(rows[1][i + 1]) - float(default_map[pname])) > 1e-6:
            errors.append("Default mismatch for %s" % pname)
    return errors, len(rows) - 1


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    py_files = [
        p for p in sorted(glob.glob(os.path.join(root, "*.py")))
        if os.path.basename(p) != "validate_local.py"
    ]
    total_rows = 0
    failed = 0
    for py_path in py_files:
        errs, nrows = validate_pair(py_path)
        total_rows += nrows
        rel = os.path.relpath(py_path, root)
        if errs:
            failed += 1
            print("[FAIL] %s: %s" % (rel, "; ".join(errs)))
        else:
            print("[PASS] %s (%d models)" % (rel, nrows))
    print("Checked %d scripts, %d total catalog models, %d failures." % (len(py_files), total_rows, failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
