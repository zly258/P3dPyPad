# -*- coding: utf-8 -*-
"""逐个校验提取出来的原厂脚本是否是合法 Python（反编译器可能产出坏语法）。"""

from __future__ import annotations

import argparse
import ast
import os
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(description="Syntax-check extracted vendor scripts")
    ap.add_argument("--root", required=True)
    args = ap.parse_args(argv)

    bad = []
    total = 0
    for dirpath, _dirs, files in os.walk(args.root):
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            total += 1
            path = os.path.join(dirpath, name)
            with open(path, "r", encoding="utf-8", errors="replace") as fp:
                text = fp.read()
            try:
                ast.parse(text)
            except SyntaxError as exc:
                bad.append((path, "%s line %s" % (exc.msg, exc.lineno)))
    print("checked: %d, syntax errors: %d" % (total, len(bad)))
    for path, msg in bad[:40]:
        print("  ", os.path.basename(path), "|", msg)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
