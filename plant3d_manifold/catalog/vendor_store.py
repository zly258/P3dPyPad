# -*- coding: utf-8 -*-
"""原厂构件的 zip 仓库：按需取用原厂脚本源码。

AutoCAD Plant 3D 把全部原厂脚本放在 `ContentScripts\variants.zip` 里，
运行时按 import 需求取用。P3dPyPad 采用同样的做法：

  * `plant3d_manifold/vendor_libs/vendor_py311.zip` 内按**原厂模块路径**存放
    A 级构件（2930）与 C 级公共库（4319）；
  * `components_manifest.json` 记录 stem → 模块路径 / 中文名 / 分类 / 分组；
  * 本模块提供按 stem 取源码、按需执行的能力，磁盘上没有散文件也能跑。
"""

from __future__ import annotations

import json
import os
import shutil
import zipfile

MANIFEST_NAME = "components_manifest.json"
DEFAULT_ZIP = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "vendor_libs", "vendor_py311.zip",
)


def _zip_candidates():
    env = os.environ.get("PLANT3D_MANIFOLD_VENDOR_LIB") or os.environ.get("PLANT3D_OCC_VENDOR_LIB")
    if env:
        yield os.path.abspath(env)
    yield os.path.abspath(DEFAULT_ZIP)


class VendorComponentStore:
    """原厂构件 zip 的只读访问器（进程内单例）。"""

    _instance = None

    def __init__(self, zip_path=None):
        self.zip_path = None
        self._zf = None
        self._manifest = None
        self._by_stem = {}
        self._by_entry = {}
        for cand in ([zip_path] if zip_path else list(_zip_candidates())):
            if cand and os.path.isfile(cand):
                self.zip_path = os.path.abspath(cand)
                break
        if not self.zip_path:
            return
        try:
            self._zf = zipfile.ZipFile(self.zip_path, "r")
        except Exception:
            self._zf = None
            return
        try:
            raw = self._zf.read(MANIFEST_NAME)
            self._manifest = json.loads(raw.decode("utf-8"))
        except Exception:
            self._manifest = {"items": []}
        for item in self._manifest.get("items", []):
            stem = (item.get("stem") or "").lower()
            if stem:
                self._by_stem[stem] = item
            entry = (item.get("entry") or "").lower()
            if entry:
                self._by_entry[entry] = item

    # ---- 单例 ----------------------------------------------------------
    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ---- 查询 ----------------------------------------------------------
    @property
    def available(self):
        return self._zf is not None

    def count(self):
        return len(self._by_stem)

    def manifest(self):
        return self._manifest or {}

    def list_components(self, category=None, query=None):
        """列出构件条目，可按分类目录 / 关键字过滤。"""
        items = list(self._manifest.get("items", []))
        if category:
            items = [i for i in items if i.get("category") == category]
        if query:
            q = query.lower()
            items = [
                i for i in items
                if q in (i.get("stem") or "").lower()
                or q in (i.get("zh") or "").lower()
                or q in (i.get("group") or "").lower()
            ]
        return items

    def categories(self):
        counts = {}
        for item in self._manifest.get("items", []):
            cat = item.get("category") or "未分类"
            counts[cat] = counts.get(cat, 0) + 1
        return sorted(counts.items())

    def find(self, stem):
        if not stem:
            return None
        return self._by_stem.get(stem.lower())

    def source_for(self, stem):
        """取构件脚本源码（按 stem 或模块路径）。"""
        if not self._zf:
            return None
        item = self.find(stem)
        entry = None
        if item:
            entry = item.get("entry")
        if entry is None:
            cand = stem.replace(".", "/").lower()
            entry = self._by_entry.get(cand + ".py", {}).get("entry")
        if entry is None:
            return None
        try:
            return self._zf.read(entry).decode("utf-8", "replace")
        except KeyError:
            return None

    def run(self, stem, kwargs=None, script_path=None):
        """按需从 zip 取源码并在沙箱里执行，返回 (session, entry_name, shapes)。"""
        from ..runner.sandbox import run_script_source_in_sandbox

        source = self.source_for(stem)
        if source is None:
            raise RuntimeError("原厂构件 zip 中找不到脚本: %s" % stem)
        return run_script_source_in_sandbox(
            source, filename_hint=script_path or stem, kwargs=kwargs,
        )


def get_vendor_store():
    """返回进程内的原厂构件 zip 仓库单例。"""
    return VendorComponentStore.instance()


DEFAULT_CACHE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "pyscripts", "system_defaults",
)


def materialize(cache_dir=None, store=None, force=False):
    """把 zip 里的 A 级构件物化到磁盘缓存目录（按分类分目录）。

    zip 是唯一真源；磁盘上的 ``pyscripts/system_defaults`` 只是**可再生缓存**
    （不纳入 git），供 GUI 的目录树浏览、编辑器打开、发布拷贝等需要物理路径
    的功能使用。删掉缓存不会丢东西，下次访问会自动重建。

    返回 (写出文件数, 缓存目录)。
    """
    store = store or get_vendor_store()
    if not store.available:
        return 0, cache_dir or DEFAULT_CACHE_DIR
    cache_dir = cache_dir or DEFAULT_CACHE_DIR

    items = store.list_components()
    if not force and os.path.isdir(cache_dir):
        have = sum(
            1 for _b, _d, files in os.walk(cache_dir) for f in files
            if f.endswith(".py")
        )
        if have >= len(items):
            return have, cache_dir

    if os.path.isdir(cache_dir):
        shutil.rmtree(cache_dir, ignore_errors=True)
    os.makedirs(cache_dir, exist_ok=True)

    written = 0
    for item in items:
        source = store.source_for(item["stem"])
        if source is None:
            continue
        cat = item.get("category") or "未分类"
        cat_dir = os.path.join(cache_dir, cat)
        os.makedirs(cat_dir, exist_ok=True)
        target = os.path.join(cat_dir, item["stem"] + ".py")
        with open(target, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(source)
        written += 1
    return written, cache_dir


def ensure_materialized(cache_dir=None, store=None):
    """确保缓存存在；返回缓存目录（不可用时返回 None）。"""
    store = store or get_vendor_store()
    if not store.available:
        return None
    count, path = materialize(cache_dir=cache_dir, store=store)
    if not count:
        return None
    return path
