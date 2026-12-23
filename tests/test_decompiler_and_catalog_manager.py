# -*- coding: utf-8 -*-
"""自动化测试：系统默认构件反编译器 (decompiler.py)、163 个系统构件脚本与元件库真实检索管理 (catalog/manager.py)。"""

import os
import unittest

from plant3d_manifold.catalog.manager import (
    detect_default_content_dir,
    list_catalog_databases,
    query_published_items,
    query_item_sizes_detail,
)


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _vendor_store():
    """原厂构件的唯一真源：vendor_py311.zip（仿 Plant 3D 的 variants.zip）。"""
    from plant3d_manifold.catalog.vendor_store import get_vendor_store
    return get_vendor_store()


class TestDecompilerAndSystemDefaults(unittest.TestCase):

    def test_01_system_defaults_categorized_inventory(self):
        """确保原厂 zip 里 Plant 3D 2026 的 2930 个可摆放构件按 5 大分类齐全。"""
        store = _vendor_store()
        self.assertTrue(store.available, "原厂构件 zip 不可用: %s" % store.zip_path)
        categories = store.categories()
        self.assertEqual(len(categories), 5)
        self.assertEqual(sum(c for _n, c in categories), 2930)

    def test_02_representative_system_scripts_execute_to_3d_solids(self):
        """验证各分类代表性系统构件（含子组件调用与种子体的复杂设备/支吊架/阀门）均能生成有效 3D 实体。"""
        samples = [
            "csgh005", "csgb001", "cpb", "cpflr", "cpns",
            "cpvx006", "cpi001", "capd1a", "caph1a",
        ]
        store = _vendor_store()
        for stem in samples:
            self.assertIsNotNone(store.find(stem), f"原厂 zip 缺少构件 {stem}")
            session, entry_name, shapes = store.run(stem)
            self.assertTrue(entry_name, f"{stem} should resolve entry function")
            self.assertGreaterEqual(len(shapes), 1, f"{stem} should produce at least 1 3D shape")

    def test_03_vendor_cache_materializes_from_zip(self):
        """磁盘缓存 pyscripts/system_defaults 可从 zip 完整重建（不纳入版本库）。"""
        import shutil
        import tempfile

        from plant3d_manifold.catalog.vendor_store import materialize

        tmp = tempfile.mkdtemp(prefix="p3d_vendor_cache_")
        try:
            count, _path = materialize(cache_dir=tmp, force=True)
            self.assertEqual(count, 2930)
            self.assertEqual(len(os.listdir(tmp)), 5)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestCatalogManagerRealRetrieval(unittest.TestCase):

    def test_01_query_published_catalog_and_equipment(self):
        """真实检索 CPak Common 下的 .acat / .pcat / .pspc / .peqx 已发布构件与设备。"""
        cdir = detect_default_content_dir()
        if not os.path.isdir(cdir):
            self.skipTest("CPak Common directory not present")

        dbs = list_catalog_databases(cdir)
        self.assertGreaterEqual(len(dbs), 1)

        items = query_published_items(cdir, include_builtin=True)
        self.assertGreaterEqual(len(items), 30)

        cat_items = [it for it in items if it.get("source_type") == "catalog_db"]
        self.assertTrue(cat_items)
        first_cat = cat_items[0]
        detail = query_item_sizes_detail(first_cat["catalog_path"], first_cat["script_name"])
        self.assertGreaterEqual(len(detail), 1)

        eq_items = [it for it in items if it.get("source_type") == "peqx"]
        self.assertTrue(eq_items)
        first_eq = eq_items[0]
        eq_detail = query_item_sizes_detail(first_eq["catalog_path"], first_eq["script_name"])
        self.assertGreaterEqual(len(eq_detail), 1)


if __name__ == "__main__":
    unittest.main()
