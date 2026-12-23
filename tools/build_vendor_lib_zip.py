# -*- coding: utf-8 -*-
"""把原厂脚本（varmain.* / aqa.*）打包成 zip，供 plant3d_manifold 按需加载。

模拟 AutoCAD Plant 3D 自身的做法：原厂把构件脚本放在 ContentScripts 的
variants.zip 里，运行时按 import 需求取用。这里把已反编译、语法校验过的
原厂源码（`D:\植物3D原厂提取`）按**原厂模块路径**原样打进一个 zip：

  * 免去每次运行都从 pyc 现场反编译的开销；
  * 源码文本与原厂逐字一致（同一份反编译产物），语义不变；
  * 保留完整的包层级，`from varmain.xxx import *` 可以原样解析；
  * 体积小（约 4 万模块、压缩后数 MB），便于随仓库分发。

用法:
    python tools/build_vendor_lib_zip.py --src <提取根目录> --out <zip>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

DEFAULT_SRC = r"D:\植物3D原厂提取"
DEFAULT_OUT = os.path.join(REPO_ROOT, "plant3d_manifold", "vendor_libs", "vendor_py311.zip")
MANIFEST = "vendor_libs_manifest.json"
STUB_MARKER = "py311 fallback stub"
VARIANTS_ZIP = r"C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip"
FALLBACK_ZIP = r"C:\Autodesk Plant 3D 2019 Content\CPak Common\variants.zip"


def _better_source(entry):
    """给反编译 stub 的模块换一个能用的实现。

    沙箱在 pyc 反编译出 stub 时会回落到 2019 备用包（2.7 字节码），
    这里复用同一套回落逻辑把真实源码补回 zip；仍然拿不到就返回 None，
    由运行时继续走它自己的回落路径。
    """
    import zipfile

    from plant3d_manifold.decompiler import decompile_pyc_bytes

    pyc_name = entry[:-3] + ".pyc" if entry.endswith(".py") else entry
    for zip_path in (VARIANTS_ZIP, FALLBACK_ZIP):
        if not os.path.isfile(zip_path):
            continue
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = zf.namelist()
                real = None
                for candidate in (pyc_name, pyc_name.lower(), pyc_name.upper()):
                    if candidate in names:
                        real = candidate
                        break
                if real is None:
                    lowered = pyc_name.lower()
                    for candidate in names:
                        if candidate.lower() == lowered:
                            real = candidate
                            break
                if real is None:
                    continue
                src = decompile_pyc_bytes(zf.read(real), use_p2_cmp=True)
        except Exception:
            continue
        if src and STUB_MARKER not in src:
            return src
    return None


def _read_index(src_root):
    """读取 索引.csv，得到 (脚本相对路径 -> 原厂模块路径)。"""
    import csv

    index_path = os.path.join(src_root, "索引.csv")
    mapping = {}
    if not os.path.isfile(index_path):
        return mapping
    with open(index_path, "r", encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            script = (row.get("脚本") or "").strip()
            pyc = (row.get("原厂字节码") or "").strip()
            if script and pyc:
                mapping[script.replace("\\", "/")] = pyc
    return mapping


def collect(src_root):
    """收集原厂模块源码，返回 {zip 内路径: 绝对路径}。"""
    import csv

    mapping = _read_index(src_root)
    items = {}

    # A/B/C 三层抽取结果：脚本按 stem 平铺存放，靠索引还原原厂模块路径
    for tier in ("scripts", "scripts_legacy"):
        tier_dir = os.path.join(src_root, tier)
        if not os.path.isdir(tier_dir):
            continue
        for base, _dirs, files in os.walk(tier_dir):
            for name in files:
                if not name.endswith(".py"):
                    continue
                full = os.path.join(base, name)
                rel = os.path.relpath(full, src_root).replace(os.sep, "/")
                pyc = mapping.get(rel)
                entry = _entry_name(pyc) if pyc else None
                if entry is None:
                    # 没有索引记录时退回按 stem 放根目录（仅作兜底）
                    entry = name
                items.setdefault(entry, full)

    # 库模块层本身就是包结构，直接按原路径收录
    lib_dir = os.path.join(src_root, "libraries")
    if os.path.isdir(lib_dir):
        for base, _dirs, files in os.walk(lib_dir):
            for name in files:
                if not name.endswith(".py"):
                    continue
                full = os.path.join(base, name)
                rel = os.path.relpath(full, lib_dir).replace(os.sep, "/")
                items.setdefault(rel, full)

    return sorted(items.items())


def _module_imports(source):
    """解析源码里的 varmain.* / aqa.* 依赖（模块级与函数内都算）。"""
    import ast

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    deps = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in ("varmain", "aqa"):
                deps.add(node.module)
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    deps.add(node.module + "." + alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in ("varmain", "aqa"):
                    deps.add(alias.name)
    return deps


def build_closure(items, roots):
    """按模块名解析依赖闭包，返回需要收录的 zip 内路径集合。"""
    by_module = {}
    for entry, full in items:
        stem = entry[:-3] if entry.endswith(".py") else entry
        dotted = stem.replace("/", ".").lower()
        if dotted.endswith(".__init__"):
            dotted = dotted[: -len(".__init__")]
        by_module.setdefault(dotted, (entry, full))

    # 包目录既可能是模块（x.py）也可能是包（x/__init__.py）
    package_members = {}
    for dotted, (entry, _full) in by_module.items():
        if "." in dotted:
            pkg, _, member = dotted.rpartition(".")
            package_members.setdefault(pkg, set()).add(member)

    wanted = set()
    queue = list(roots)
    while queue:
        name = queue.pop().lower()
        if name in wanted:
            continue
        wanted.add(name)
        hit = by_module.get(name)
        if hit is None:
            # `from varmain.a import *` 可能指向子模块
            for member in package_members.get(name, ()):  # pragma: no branch
                queue.append(name + "." + member)
            continue
        entry, full = hit
        wanted.add(name)
        try:
            with open(full, "r", encoding="utf-8", errors="ignore") as fp:
                source = fp.read()
        except OSError:
            continue
        for dep in _module_imports(source):
            if dep not in wanted:
                queue.append(dep)
    return {name for name in wanted if name in by_module}


def _entry_name(pyc_path):
    """varmain/a/b.pyc -> varmain/a/b.py"""
    if not pyc_path:
        return None
    name = pyc_path.replace("\\", "/")
    if name.endswith(".pyc"):
        name = name[:-4] + ".py"
    elif not name.endswith(".py"):
        return None
    return name


def main():
    ap = argparse.ArgumentParser(description="Package vendor library scripts into a zip")
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--all", action="store_true",
                    help="收录全部原厂模块（默认只收录 A 级构件的依赖闭包）")
    args = ap.parse_args()

    items = collect(args.src)
    if not items:
        print("no vendor sources found under", args.src)
        return 1

    if not args.all:
        roots = set()
        for entry, full in items:
            if os.sep + "scripts" + os.sep in full or "/scripts/" in full.replace(os.sep, "/"):
                if "scripts_legacy" in full:
                    continue
                try:
                    with open(full, "r", encoding="utf-8", errors="ignore") as fp:
                        source = fp.read()
                except OSError:
                    continue
                roots |= _module_imports(source)
        closure = build_closure(items, roots)
        items = [(entry, full) for entry, full in items
                 if entry[:-3].replace("/", ".").replace(".__init__", "").lower() in closure]
        print("closure: %d roots -> %d modules" % (len(roots), len(items)))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    digest = hashlib.sha256()
    replaced = 0
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, full in items:
            with open(full, "rb") as fp:
                data = fp.read()
            if STUB_MARKER.encode("utf-8") in data:
                better = _better_source(rel)
                if better is not None:
                    data = better.encode("utf-8")
                    replaced += 1
                else:
                    print("  ! 仍为 stub，剔除该模块（运行时自行回落）:", rel)
                    continue
            digest.update(rel.encode("utf-8"))
            digest.update(data)
            zf.writestr(rel, data)
        manifest = {
            "source_root": os.path.abspath(args.src),
            "modules": len(items),
            "stub_replaced": replaced,
            "sha256": digest.hexdigest(),
            "note": "AutoCAD Plant 3D 原厂库脚本（varmain.*/aqa.*）反编译源码",
        }
        zf.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1))

    size = os.path.getsize(args.out)
    print("packaged %d modules -> %s (%.2f MB, sha256=%s)"
          % (len(items), args.out, size / 1024.0 / 1024.0, digest.hexdigest()[:16]))
    if replaced:
        print("  用备用包补齐 stub 模块: %d" % replaced)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
