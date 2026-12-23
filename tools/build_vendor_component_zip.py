# -*- coding: utf-8 -*-
"""把原厂构件脚本按**原厂模块路径**打包成一个 zip，供 plant3d_manifold 按需调用。

模仿 AutoCAD Plant 3D 自身的做法：原厂把 `varmain.*` / `aqa.*` 全部放进
`ContentScripts\variants.zip`，运行时按 import 需求取用。这里做同样的事：

  * A 级构件脚本（2930 个）放回它们在原厂 zip 里的原始位置，
    例如 `varmain/arcsub/cpbdsub/cpbd.py`；
  * C 级公共库（4319 个）按原厂包结构收录，
    例如 `varmain/primitiv.py`、`aqa/math/__init__.py`；
  * 附一份 `components_manifest.json`，记录 stem → 构件条目 / 中文名 /
    分类 / 原厂分组，供 GUI 目录树与"按需取用"索引。

与 `build_vendor_lib_zip.py`（只收 A 级依赖闭包，用于库 import）的区别：
本脚本收录**全部** A 级构件本体，体积更大，但调用方式与原厂一致。

用法:
    python tools/build_vendor_component_zip.py \
        --src "D:\植物3D原厂提取" \
        --out plant3d_manifold/vendor_libs/vendor_py311.zip
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from build_vendor_lib_zip import build_closure, _module_imports  # noqa: E402

DEFAULT_SRC = r"D:\植物3D原厂提取"
DEFAULT_OUT = os.path.join(REPO_ROOT, "plant3d_manifold", "vendor_libs", "vendor_py311.zip")
MANIFEST = "components_manifest.json"
STUB_MARKER = "py311 fallback stub"

# 运行时必需模块：反编译后的源码不再显式 `from varmain.custom import *`
# （这些名字由宿主注入），依赖闭包扫不到它们，必须固定收录。
REQUIRED_MODULES = (
    "varmain/custom.py",
    "varmain/primitiv.py",
    "varmain/var_basic.py",
    "varmain/var_util.py",
)


def _read_index(src_root):
    """读取 索引.csv，返回 (层级, 中文名, 名称, 分组, 脚本, 原厂字节码) 列表。"""
    index_path = os.path.join(src_root, "索引.csv")
    rows = []
    if not os.path.isfile(index_path):
        return rows
    with open(index_path, "r", encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            rows.append({
                "tier": (row.get("层级") or "").strip(),
                "zh": (row.get("中文名称") or "").strip(),
                "name": (row.get("名称") or "").strip(),
                "group": (row.get("Plant3D分组") or "").strip(),
                "script": (row.get("脚本") or "").strip().replace("\\", "/"),
                "pyc": (row.get("原厂字节码") or "").strip().replace("\\", "/"),
            })
    return rows


def _entry_name(pyc_path):
    """varmain/a/b.pyc -> varmain/a/b.py"""
    if not pyc_path:
        return None
    name = pyc_path.replace("\\", "/")
    if name.endswith(".pyc"):
        return name[:-4] + ".py"
    if name.endswith(".py"):
        return name
    return None


def collect(src_root):
    """收集 (zip 内路径 -> 绝对路径) 以及构件清单。

    三个层级（A 目录构件 / B 遗留构件 / C 公共库）都按 `索引.csv` 还原成
    **原厂模块路径**，这样 zip 里的层次与原厂 variants.zip 完全一致，
    `from varmain.primitiv import *` 之类照常解析。
    """
    rows = _read_index(src_root)
    items = {}
    components = []

    for row in rows:
        entry = _entry_name(row["pyc"])
        if not entry:
            continue
        full = os.path.join(src_root, row["script"].replace("/", os.sep))
        if not os.path.isfile(full):
            continue
        # 同一个原厂模块可能被多个层级索引到，A 级优先。
        if entry not in items:
            items[entry] = full
        if row["tier"].startswith("A"):
            components.append({
                "stem": row["name"],
                "module": entry[:-3].replace("/", "."),
                "zh": row["zh"],
                "group": row["group"],
                "category": os.path.basename(os.path.dirname(row["script"])),
                "entry": entry,
            })

    return sorted(items.items()), components


def _closure_items(items, components):
    """在"全量索引"基础上收敛到 A 级构件本体 + 其运行时依赖闭包。

    原厂 variants.zip 有 4 万多个模块；我们只需要
      * 2930 个 A 级构件本体（供 plant3d_manifold 按需取用）；
      * 它们 import 到的公共库（primitiv / var_basic / custom / *_util ...）。
    这样既保证运行时不缺模块，又把 zip 体积控制在几 MB。
    """
    comp_entries = {c["entry"] for c in components}
    roots = set()
    by_entry = dict(items)
    for entry in comp_entries:
        full = by_entry.get(entry)
        if not full:
            continue
        try:
            with open(full, "r", encoding="utf-8", errors="ignore") as fp:
                roots |= _module_imports(fp.read())
        except OSError:
            continue

    closure = build_closure(items, roots)
    keep = {c["entry"] for c in components}
    for entry, _full in items:
        dotted = entry[:-3].replace("/", ".").replace(".__init__", "").lower()
        if dotted in closure:
            keep.add(entry)
    keep.update(REQUIRED_MODULES)
    return sorted((e, by_entry[e]) for e in keep if e in by_entry), len(roots)


def main():
    ap = argparse.ArgumentParser(description="Package vendor component scripts into a zip")
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--no-components", action="store_true",
                    help="只收 C 级公共库，不收 A 级构件本体")
    ap.add_argument("--all", action="store_true",
                    help="收录全部原厂模块（约 4 万个，45 MB），默认只收 A 级构件 + 依赖闭包")
    args = ap.parse_args()

    items, components = collect(args.src)
    if not items:
        print("no vendor sources found under", args.src)
        return 1

    if not args.all:
        items, roots = _closure_items(items, components)
        print("closure: %d roots -> %d modules (%d components)"
              % (roots, len(items), len(components)))
    else:
        items = [(e, f) for e, f in items
                 if not e.startswith("scripts_legacy/")]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    digest = hashlib.sha256()
    stubs = []
    written = 0
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, full in items:
            with open(full, "rb") as fp:
                data = fp.read()
            if STUB_MARKER.encode("utf-8") in data:
                stubs.append(rel)
                continue
            digest.update(rel.encode("utf-8"))
            digest.update(data)
            zf.writestr(rel, data)
            written += 1

        manifest = {
            "source_root": os.path.abspath(args.src),
            "modules": written,
            "components": len(components),
            "sha256": digest.hexdigest(),
            "note": "AutoCAD Plant 3D 原厂构件脚本（varmain.*）+ 公共库（aqa.*）",
            "items": sorted(components, key=lambda c: c["stem"]),
        }
        zf.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1))

    size = os.path.getsize(args.out)
    print("packaged %d modules (%d components) -> %s (%.2f MB, sha256=%s)"
          % (written, len(components), args.out, size / 1024.0 / 1024.0, digest.hexdigest()[:16]))
    if stubs:
        print("  ! 跳过 %d 个 stub 模块（运行时回落 pyc 现场反编译）" % len(stubs))
        for rel in stubs[:10]:
            print("    ", rel)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
