# -*- coding: utf-8 -*-
"""构建期门禁：等级库的 CatalogId / CatalogPartFamilyId 必须能对上元件库。

背景：拆库后若 .pspc 的 CatalogId 还指向已经不存在的旧单库（或拆错），
Spec Editor 打开等级库时整类零件（典型是阀门）就不显示。build_custom_catalog_bundle
在打包前调用 validate_spec_catalog_links 拦住这种不自洽的包。
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from tools.build_custom_catalog_bundle import validate_spec_catalog_links


def _make_catalog(path, name, family_ids):
    con = sqlite3.connect(str(path))
    con.execute('CREATE TABLE "RepositoryDescriptor"("Name" TEXT)')
    con.execute('INSERT INTO "RepositoryDescriptor" VALUES (?)', (name,))
    con.execute('CREATE TABLE "EngineeringItems"("PartFamilyId" BLOB)')
    con.executemany('INSERT INTO "EngineeringItems" VALUES (?)', [(f,) for f in family_ids])
    con.commit()
    con.close()


def _make_spec(path, rows):
    """rows: [(CatalogId, CatalogPartFamilyId), ...]"""
    con = sqlite3.connect(str(path))
    con.execute('CREATE TABLE "EngineeringItems"("CatalogId" TEXT, "CatalogPartFamilyId" BLOB)')
    con.executemany('INSERT INTO "EngineeringItems" VALUES (?, ?)', rows)
    con.commit()
    con.close()


class TestSpecCatalogLinks(unittest.TestCase):

    def test_links_ok(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            _make_catalog(td / "P3dPyPad Valves Catalog.pcat", "P3dPyPad Valves Catalog", [b"v1", b"v2"])
            _make_spec(td / "s.pspc", [("P3dPyPad Valves Catalog", b"v1"), ("P3dPyPad Valves Catalog", b"v2")])
            self.assertEqual(validate_spec_catalog_links(td / "s.pspc", td), [])

    def test_missing_catalog_reported(self):
        """拆库后 CatalogId 还指着旧单库（包内没有同名 pcat）→ 必须报出来。"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            _make_catalog(td / "P3dPyPad Valves Catalog.pcat", "P3dPyPad Valves Catalog", [b"v1"])
            _make_spec(td / "s.pspc", [("P3dPyPad Valves Catalog", b"v1"), ("P3dPyPadCustom", b"v1")])
            problems = validate_spec_catalog_links(td / "s.pspc", td)
            self.assertEqual(len(problems), 1)
            self.assertIn("P3dPyPadCustom", problems[0])

    def test_family_mismatch_reported(self):
        """CatalogId 对上了，但零件族的 CatalogPartFamilyId 在库里不存在 → 报出来。"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            _make_catalog(td / "P3dPyPad Valves Catalog.pcat", "P3dPyPad Valves Catalog", [b"v1"])
            _make_spec(td / "s.pspc", [("P3dPyPad Valves Catalog", b"v1"), ("P3dPyPad Valves Catalog", b"v404")])
            problems = validate_spec_catalog_links(td / "s.pspc", td)
            self.assertEqual(len(problems), 1)
            self.assertIn("1 个零件族", problems[0])

    def test_extra_dirs_covers_stock_catalogs(self):
        """等级库还引用系统内置库（CustomParts Metric Catalog）时，传入内容目录应通过。"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            stock = td / "stock"
            stock.mkdir()
            _make_catalog(td / "P3dPyPad Valves Catalog.pcat", "P3dPyPad Valves Catalog", [b"v1"])
            _make_catalog(stock / "CustomParts Metric Catalog.pcat", "CustomParts Metric Catalog", [b"c1"])
            _make_spec(td / "s.pspc", [
                ("P3dPyPad Valves Catalog", b"v1"),
                ("CustomParts Metric Catalog", b"c1"),
            ])
            self.assertNotEqual(validate_spec_catalog_links(td / "s.pspc", td), [])
            self.assertEqual(validate_spec_catalog_links(td / "s.pspc", td, extra_dirs=[stock]), [])


if __name__ == "__main__":
    unittest.main()
