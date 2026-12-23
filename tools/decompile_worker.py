# -*- coding: utf-8 -*-
"""单个 pyc 的反编译工作进程（供 extract_vendor_scripts.py 以子进程方式调用）。"""

from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def main():
    variants_zip, entry, dest = sys.argv[1], sys.argv[2], sys.argv[3]
    import zipfile

    from plant3d_manifold.decompiler import decompile_pyc_bytes

    with zipfile.ZipFile(variants_zip) as zf:
        raw = zf.read(entry)
    src = decompile_pyc_bytes(raw)
    if not src or "def " not in src:
        print("no entry point", flush=True)
        return 2
    with open(dest, "w", encoding="utf-8") as fp:
        fp.write(src)
    print("ok", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
