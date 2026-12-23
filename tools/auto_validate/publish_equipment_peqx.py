# -*- coding: utf-8 -*-
"""把 06_equipment 下的设备脚本重新发布成 .peqx（与 GUI “发布设备”同一实现）。

用法：
    python tools/auto_validate/publish_equipment_peqx.py --content "C:\\AutoCAD Plant 3D 2026 Content\\CPak Common" [--dry-run]
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(CUR_DIR))
for _p in (CUR_DIR, REPO_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import PYSCRIPTS_DIR  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="重新发布设备 .peqx")
    parser.add_argument("--content", required=True, help="CPak Common 目录")
    parser.add_argument("--scripts", default=os.path.join(PYSCRIPTS_DIR, "custom_scripts", "06_equipment"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    from plant3d_manifold.catalog.equipment import build_peqx

    content = os.path.abspath(args.content)
    equipment_dir = os.path.join(content, "Equipment")
    scripts_dir = os.path.abspath(args.scripts)
    if not os.path.isdir(equipment_dir):
        print("缺少 Equipment 目录:", equipment_dir)
        return 2

    count = 0
    failed = 0
    for name in sorted(os.listdir(scripts_dir)):
        if not name.endswith(".py"):
            continue
        stem = os.path.splitext(name)[0]
        script_path = os.path.join(scripts_dir, name)
        out_path = os.path.join(equipment_dir, stem + ".peqx")
        preview = os.path.join(content, "CustomScripts", stem + "_200.png")
        if not os.path.isfile(preview):
            preview = None
        if args.dry_run:
            print("[dry] %s -> %s (preview=%s)" % (name, out_path, bool(preview)))
            count += 1
            continue
        try:
            if os.path.isfile(out_path):
                shutil.copy2(out_path, out_path + ".bak")
            build_peqx(script_path, out_path, preview_png=preview)
            print("[ok] %s" % os.path.basename(out_path))
            count += 1
        except Exception as exc:  # noqa: BLE001
            print("[fail] %s: %s" % (name, exc))
            failed += 1
    print("published %d, failed %d" % (count, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
