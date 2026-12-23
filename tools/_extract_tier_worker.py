# -*- coding: utf-8 -*-
"""批量反编译工作进程：一次处理多个 (zip 内路径, 目标路径)。"""

from __future__ import annotations

import json
import os
import sys
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def main():
    variants_zip = sys.argv[1]
    if os.path.isfile(sys.argv[2]):
        with open(sys.argv[2], "r", encoding="utf-8") as fp:
            jobs = json.load(fp)
    else:
        jobs = json.loads(sys.argv[2])
    from plant3d_manifold.decompiler import decompile_pyc_bytes

    ok = 0
    failed = []
    with zipfile.ZipFile(variants_zip) as zf:
        for entry, dest in jobs:
            try:
                src = decompile_pyc_bytes(zf.read(entry))
            except Exception as exc:  # noqa: BLE001
                failed.append([entry, "%s: %s" % (type(exc).__name__, exc)])
                continue
            if not src:
                failed.append([entry, "empty source"])
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8") as fp:
                fp.write(src)
            ok += 1
    print(json.dumps({"ok": ok, "failed": failed}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
