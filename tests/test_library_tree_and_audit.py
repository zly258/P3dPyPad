# -*- coding: utf-8 -*-
"""树表数据索引层、异步树模型与发布数据审计/自动补全测试。"""

import os
import sqlite3
import sys
import tempfile
import unittest

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

from plant3d_manifold.catalog import audit, inventory

SAMPLE_SCRIPT = '''# -*- coding: utf-8 -*-
from varmain.primitiv import *
from varmain.custom import *

@activate(Group="Support", TooltipShort="测试支架", LengthUnit="mm", Ports=1)
@param(D=LENGTH, TooltipShort="外径")
def TEST_LIB_PART(s, D=100.0, **kw):
    BOX(s, L=50.0, W=50.0, H=50.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
'''

_COLS = (
    "PnPID INTEGER, ContentGeometryTemplate TEXT, NominalDiameter REAL, "
    "NominalUnit TEXT, MatchingPipeOd REAL, EndType TEXT, ItemCode TEXT, "
    "ShortDescription TEXT, PartSizeLongDesc TEXT, PartFamilyLongDesc TEXT, "
    "ContentGeometryParamDefinition TEXT, ContentIsoSymbolDefinition TEXT, "
    "Material TEXT, MaterialCode TEXT, CompatibleStandard TEXT, "
    "PressureClass TEXT, Facing TEXT, LengthUnit TEXT, PartFamilyId BLOB"
)


def _write_script(folder, name="TEST_LIB_PART", csv_text="规格名,D\nrow1,100.0\n"):
    os.makedirs(folder, exist_ok=True)
    py = os.path.join(folder, name + ".py")
    with open(py, "w", encoding="utf-8") as fp:
        fp.write(SAMPLE_SCRIPT)
    if csv_text is not None:
        with open(os.path.join(folder, name + ".csv"), "w", encoding="utf-8") as fp:
            fp.write(csv_text)
    return py


def _write_library(db_path):
    con = sqlite3.connect(db_path)
    try:
        con.execute("CREATE TABLE EngineeringItems (%s)" % _COLS)
        con.execute(
            "INSERT INTO EngineeringItems VALUES (1,?,100,'mm',114.3,'BV','IC-001',"
            "'测试支架','测试支架 DN100','测试支架族','D=114.3',"
            "'TYPE=SUPPORT,SKEY=SKID','SS304','SS304','HG/T 20592','PN16','RF','mm',?)",
            ("TEST_LIB_PART", b"\x00" * 16),
        )
        con.commit()
    finally:
        con.close()


class TestInventory(unittest.TestCase):

    def test_real_rows_membership_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = os.path.join(tmp, "CPak Common")
            os.makedirs(os.path.join(content, "CustomScripts"))
            _write_script(os.path.join(content, "CustomScripts"))
            scripts_dir = os.path.join(tmp, "scripts")
            _write_script(scripts_dir)
            cat = os.path.join(content, "TEST.pcat")
            spec = os.path.join(content, "TEST.pspc")
            _write_library(cat)
            _write_library(spec)

            inventory.clear_inventory_caches(clear_inspect=True)
            inv = inventory.build_inventory(
                content, scripts_root=scripts_dir, project_spec_dir=content)
            items = inv["items_by_stem"]
            self.assertIn("TEST_LIB_PART", items)
            item = items["TEST_LIB_PART"]
            self.assertEqual([c["catalog_file"] for c in item["catalogs"]], ["TEST.pcat"])
            self.assertEqual([s["file"] for s in item["specs"]], ["TEST.pspc"])
            self.assertEqual(item["catalogs"][0]["size_count"], 1)
            self.assertEqual(item["specs"][0]["count"], 1)

            rows = inventory.query_db_rows(cat, "TEST_LIB_PART")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["ItemCode"], "IC-001")
            self.assertEqual(rows[0]["Material"], "SS304")
            self.assertEqual(rows[0]["ContentIsoSymbolDefinition"], "TYPE=SUPPORT,SKEY=SKID")
            # 第二次命中缓存，内容一致
            self.assertEqual(inventory.query_db_rows(cat, "TEST_LIB_PART"), rows)

            display_rows = inventory.rows_for_tree(cat, "TEST_LIB_PART")
            self.assertEqual(len(display_rows), 1)
            self.assertEqual(display_rows[0]["count"], "IC-001")
            self.assertIn("TYPE=SUPPORT,SKEY=SKID", display_rows[0]["status"])
            self.assertIn("SS304", display_rows[0]["libraries"])

            # 元数据缓存命中：相同路径返回同一对象
            again = inventory.read_catalog_templates(cat)
            self.assertIn("TEST_LIB_PART", again)
            cached = inventory.inspect_script_cached(item["path"], auto_generate_sizes=True)
            self.assertIs(cached, inventory.inspect_script_cached(item["path"], auto_generate_sizes=True))


class TestPublishAudit(unittest.TestCase):

    def test_audit_reports_source_derived_and_engineering_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            py = _write_script(tmp)
            res = audit.audit_publish_script(py)
            self.assertTrue(res["ok_required"])
            auto_keys = {f["key"] for f in res["auto_filled"]}
            self.assertIn("iso", auto_keys)
            self.assertIn("item_code", auto_keys)
            self.assertIn("short", auto_keys)
            self.assertIn("long_desc", auto_keys)
            missing = {m["key"]: m for m in res["missing"]}
            self.assertIn("material", missing)
            self.assertEqual(missing["material"]["severity"], "recommended")
            self.assertNotIn("iso", missing)
            self.assertEqual(res["suggested"].get("material"), "CS")

    def test_auto_complete_job_fills_missing_fields(self):
        job = {
            "stem": "TEST_AUTO",
            "path": "",
            "pnp_class": "Elbow",
            "tooltip_short": "测试弯头",
            "params": [("D", "LENGTH")],
            "sizes": [{
                "preset": "TEST_AUTO-DN100",
                "nominals": [100.0],
                "ods": [114.3],
                "ends": ["BV"],
                "short": "",
                "long": "",
                "item_code": "",
                "iso": "",
                "material": "SS304",
                "standard": "ASME B16.9",
                "material_code": "",
                "design_std": "",
                "weight": 2.5,
                "weight_unit": "",
                "param_def": "D=114.3",
            }],
        }
        info = audit.auto_complete_job(job)
        filled_keys = {f["key"] for f in info["filled"]}
        self.assertTrue({"short", "long_desc", "item_code", "iso"} <= filled_keys)
        size = job["sizes"][0]
        self.assertEqual(size["item_code"], "TEST_AUTO-DN100")
        self.assertIn("SKEY=", size["iso"])
        self.assertEqual(size["material_code"], "SS304")
        self.assertEqual(size["design_std"], "ASME B16.9")
        self.assertEqual(size["weight_unit"], "kg")

        # 自动补全后再审计：必要数据齐全，仅剩可确认的工程数据
        res = audit.audit_publish_job(job, auto_complete=False)
        self.assertTrue(res["ok_required"])
        self.assertNotIn("iso", {m["key"] for m in res["missing"]})

    def test_audit_paths_aggregate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = _write_script(tmp, name="TEST_AUDIT_A")
            p2 = _write_script(tmp, name="TEST_AUDIT_B")
            results, agg = audit.audit_publish_paths([p1, p2])
            self.assertEqual(agg["scripts"], 2)
            self.assertIn("iso", agg["auto_filled"])
            self.assertIn("material", agg["recommended"])
            self.assertEqual(len(results), 2)


class TestLibraryTreeModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PySide6 import QtWidgets
        except Exception as exc:
            raise unittest.SkipTest("PySide6 unavailable: %s" % exc)
        cls.QtWidgets = QtWidgets
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_group_check_and_lazy_real_rows(self):
        from PySide6 import QtCore
        from plant3d_manifold.gui.library_tree_view import LibraryTreeModel, LibraryTreeView

        with tempfile.TemporaryDirectory() as tmp:
            py = _write_script(tmp)
            item_a = {
                "stem": "TEST_LIB_PART", "path": py, "group": "Support",
                "_name": "测试支架 (TEST_LIB_PART)", "_category": "Support",
                "_count": "1", "_count_value": 1, "_libs": "TEST.pcat(1)",
                "_status": "已入库", "_checkable": True,
                "_row_source": py, "_thumb": "",
            }
            item_b = dict(item_a)
            item_b.update({"stem": "OTHER_PART", "_name": "其他构件", "_checkable": True})
            model = LibraryTreeModel()
            model.set_row_loader(
                lambda it: inventory.rows_for_tree(it.get("_row_source"), it.get("stem"), limit=10))
            model.set_groups([{"key": "Support", "label": "Support", "items": [item_a, item_b]}])
            view = LibraryTreeView(model)
            view.expandToDepth(0)

            self.assertEqual(model.rowCount(), 1)
            group_idx = model.index(0, 0)
            self.assertEqual(model.rowCount(group_idx), 2)
            # 组勾选为部分选中
            first_item_idx = model.index(0, 0, group_idx)
            model.setData(first_item_idx, QtCore.Qt.Checked, QtCore.Qt.CheckStateRole)
            self.assertEqual(
                model.data(group_idx, QtCore.Qt.CheckStateRole),
                QtCore.Qt.PartiallyChecked)
            self.assertEqual(len(model.checked_items()), 1)
            model.setData(group_idx, QtCore.Qt.Checked, QtCore.Qt.CheckStateRole)
            self.assertEqual(model.data(group_idx, QtCore.Qt.CheckStateRole), QtCore.Qt.Checked)
            self.assertEqual(len(model.checked_items()), 2)
            model.invert_checked()
            self.assertEqual(len(model.checked_items()), 0)
            model.set_all_checked(True)
            self.assertEqual(len(model.checked_items()), 2)

            # 展开按需加载真实规格行（来自脚本同名 CSV）
            item_idx = model.index(0, 0, group_idx)
            self.assertTrue(model.canFetchMore(item_idx))
            model.fetchMore(item_idx)
            QtCore.QThreadPool.globalInstance().waitForDone(5000)
            for _ in range(20):
                self.app.processEvents()
            self.assertGreaterEqual(model.rowCount(item_idx), 1)
            row_name = model.data(model.index(0, model.COL_NAME, item_idx))
            self.assertTrue(row_name)
            row_count = model.data(model.index(0, model.COL_COUNT, item_idx))
            self.assertTrue(row_count)
            model.clear_icon_cache()


if __name__ == "__main__":
    unittest.main(verbosity=2)
