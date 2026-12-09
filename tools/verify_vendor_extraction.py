# -*- coding: utf-8 -*-
"""校验原厂脚本提取结果：逐个组件确认 .py 存在、非空、不是反编译失败桩。"""

from __future__ import annotations

import argparse
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from tools.extract_vendor_scripts import build_index, classify  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify extracted vendor scripts")
    ap.add_argument("--variants-zip", required=True)
    ap.add_argument("--metadata-root", required=True)
    ap.add_argument("--script-group-xml", required=True)
    ap.add_argument("--root", required=True, help="scripts 目录")
    args = ap.parse_args(argv)

    items = build_index(args.metadata_root, args.variants_zip, args.script_group_xml)
    missing = []
    stub = []
    ok = 0
    per_cat = {}
    for item in items:
        cat = classify(item)
        dest = os.path.join(args.root, cat, item["stem"] + ".py")
        bucket = per_cat.setdefault(cat, {"total": 0, "ok": 0, "missing": [], "stub": []})
        bucket["total"] += 1
        if not os.path.isfile(dest) or os.path.getsize(dest) < 200:
            missing.append(dest)
            bucket["missing"].append(item["stem"])
            continue
        with open(dest, "r", encoding="utf-8", errors="replace") as fp:
            text = fp.read()
        if "NotImplementedError" in text:
            stub.append(dest)
            bucket["stub"].append(item["stem"])
            continue
        ok += 1
        bucket["ok"] += 1

    print("components: %d, ok: %d, missing: %d, stub: %d" % (len(items), ok, len(missing), len(stub)))
    for cat, bucket in sorted(per_cat.items()):
        print(
            "  %-26s total=%-5d ok=%-5d missing=%-3d stub=%d"
            % (cat, bucket["total"], bucket["ok"], len(bucket["missing"]), len(bucket["stub"]))
        )
    if missing:
        print("\nMISSING:")
        for path in missing:
            print("  ", path)
    if stub:
        print("\nSTUB:")
        for path in stub:
            print("  ", path)
    return 0 if not missing and not stub else 1


if __name__ == "__main__":
    raise SystemExit(main())
