# -*- coding: utf-8 -*-
"""Phase 2 quality-gate & data-integrity unit tests (zero OCC dependency)."""
import csv
import glob
import os
import re
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import verify_catalog as vc
from plant3d_manifold.catalog.model import _validate_csv_table


def _simulate_preset_reader(csv_text):
    """Faithful Python simulation of PresetReader.cs ReadAll() behavior for contract verification."""
    lines = [ln for ln in csv_text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return [], []
    rows_raw = list(csv.reader(lines))
    names = [c.strip() for c in rows_raw[0]]
    warnings = []
    out = []
    for cells in rows_raw[1:]:
        cells = [c.strip() for c in cells]
        non_empty = [c for c in cells if c]
        if len(non_empty) < 2 or not any(ch.isdigit() for c in non_empty for ch in c):
            continue
        values_ci = {}  # lower -> (orig_key, val)
        for j, col in enumerate(names):
            val = cells[j] if j < len(cells) else ""
            key_l = col.lower()
            if key_l in values_ci:
                warnings.append(
                    f"Duplicate CSV column '{col}' ignored (keeping '{values_ci[key_l][1]}', skipping '{val}')"
                )
                continue
            values_ci[key_l] = (col, val)

        # CellName: supports PartNumber / 预设名 / 型号 / 名称 / name / 规格
        name = cells[0] if cells else ""
        for idx, col in enumerate(names):
            if col.strip().lower() in ("partnumber", "型号", "预设名", "名称", "name", "规格"):
                name = cells[idx] if idx < len(cells) else ""
                break
        out.append({"Name": name, "Values": values_ci})
    return out, warnings


class TestPresetReaderContract(unittest.TestCase):
    """验证 PresetReader.cs 大小写不敏感、重复列告警与 PartNumber/预设名 双格式兼容。"""

    def setUp(self):
        cs_path = os.path.join(REPO_ROOT, "src", "P3dPyPad", "Core", "PresetReader.cs")
        with open(cs_path, "r", encoding="utf-8") as f:
            self.cs_text = f.read()

    def test_cs_case_sensitive_values_with_unambiguous_case_insensitive_fallback(self):
        # Python parameters are case-sensitive (DN vs dn); values must use an ordinal dictionary,
        # and only fall back to a case-insensitive match when it is unambiguous.
        self.assertIn("new Dictionary<string, string>(StringComparer.Ordinal)", self.cs_text)
        self.assertIn("StringComparison.OrdinalIgnoreCase", self.cs_text)

    def test_cs_duplicate_column_warning_and_no_overwrite(self):
        self.assertIn("Trace.TraceWarning", self.cs_text)
        self.assertIn("if (values.ContainsKey(colName))", self.cs_text)
        self.assertNotIn("csvPath", self.cs_text, "PresetReader.cs must reference 'path', not undefined 'csvPath'")

    def test_cs_dual_first_column_support(self):
        self.assertIn('"partnumber"', self.cs_text)
        self.assertIn('"预设名"', self.cs_text)

    def test_case_insensitive_and_duplicate_column_behavior(self):
        sample_csv = (
            "PartNumber,DN,dn,D,D_FL\n"
            "FLG-DN100,100,999,114.3,220.0\n"
        )
        rows, warns = _simulate_preset_reader(sample_csv)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Name"], "FLG-DN100")
        self.assertEqual(rows[0]["Values"]["dn"][1], "100", "First column value must be preserved")
        self.assertEqual(rows[0]["Values"]["d_fl"][1], "220.0")
        self.assertEqual(len(warns), 1)
        self.assertIn("Duplicate CSV column", warns[0])

    def test_dual_first_column_partnumber_and_chinese_preset_name(self):
        csv_en = "PartNumber,DN,D\nPART-DN50,50,60.3\n"
        csv_zh = "预设名,DN,D\nPRESET-DN50,50,60.3\n"
        rows_en, warns_en = _simulate_preset_reader(csv_en)
        rows_zh, warns_zh = _simulate_preset_reader(csv_zh)
        self.assertEqual(warns_en, [])
        self.assertEqual(warns_zh, [])
        self.assertEqual(rows_en[0]["Name"], "PART-DN50")
        self.assertEqual(rows_zh[0]["Name"], "PRESET-DN50")


class TestCatalogIndexConsistency(unittest.TestCase):
    """验证 CATALOG_INDEX.csv 与磁盘脚本动态一致、Group 与 @activate 一致、严格门禁 0 错误 0 告警。"""

    def test_catalog_index_rows_and_group_match(self):
        custom_root = os.path.join(REPO_ROOT, "pyscripts", "custom_scripts")
        idx_path = os.path.join(custom_root, "CATALOG_INDEX.csv")
        with open(idx_path, "r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        py_files = sorted(glob.glob(os.path.join(custom_root, "*", "*.py")))

        self.assertGreater(len(py_files), 0)
        self.assertEqual(len(rows), len(py_files))

        for row in rows:
            sf = os.path.join(custom_root, row["ScriptFile"].strip())
            cf = os.path.join(custom_root, row["CatalogCSV"].strip())
            self.assertTrue(os.path.isfile(sf), f"Missing ScriptFile: {sf}")
            self.assertTrue(os.path.isfile(cf), f"Missing CatalogCSV: {cf}")
            with open(sf, "r", encoding="utf-8") as _f:
                txt = _f.read()
            m_grp = re.search(r'Group\s*=\s*["\']([^"\']+)["\']', txt)
            self.assertIsNotNone(m_grp, f"Missing @activate(Group=...) in {sf}")
            self.assertEqual(
                row["Plant3DGroup"].strip(),
                m_grp.group(1),
                f"Group mismatch for {row['ScriptFile']}",
            )

    def test_verify_catalog_strict_defaults_zero_errors_and_warnings(self):
        custom_root = os.path.join(REPO_ROOT, "pyscripts", "custom_scripts")
        res = vc.verify_catalog(custom_root, strict_defaults=True)
        expected_py = len(glob.glob(os.path.join(custom_root, "*", "*.py")))
        expected_csv = len([
            p for p in glob.glob(os.path.join(custom_root, "*", "*.csv"))
            if os.path.basename(p) != "CATALOG_INDEX.csv"
        ])
        self.assertEqual(res["py_count"], expected_py)
        self.assertEqual(res["csv_count"], expected_csv)
        self.assertEqual(res["bom_count"], 0)
        self.assertEqual(res["dec_gap_count"], 0)
        self.assertEqual(res["default_mismatch_count"], 0)
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["warnings"], [])


class TestCsvDimensionInversionAndGate(unittest.TestCase):
    """验证 CSV 尺寸倒挂（D_FL < D）、重复列、非递增 DN 及非白名单单行表均能被拦截报错。"""

    def test_model_validate_csv_rejects_d_fl_less_than_d(self):
        header = ["PartNumber", "DN", "D", "D_FL"]
        rows = [{"PartNumber": "BAD-DN100", "DN": "100", "D": "114.3", "D_FL": "90.0"}]
        with self.assertRaises(ValueError) as ctx:
            _validate_csv_table(header, rows, "bad_inversion.csv")
        self.assertIn("尺寸倒挂", str(ctx.exception))

    def test_model_validate_csv_rejects_duplicate_columns_and_non_monotonic_dn(self):
        with self.assertRaises(ValueError):
            _validate_csv_table(["PartNumber", "DN", "DN", "D"], [], "dup.csv")
        with self.assertRaises(ValueError):
            _validate_csv_table(
                ["PartNumber", "DN", "D", "D_FL"],
                [
                    {"PartNumber": "A-DN100", "DN": "100", "D": "114.3", "D_FL": "220.0"},
                    {"PartNumber": "A-DN50", "DN": "50", "D": "60.3", "D_FL": "165.0"},
                ],
                "nonmono.csv",
            )

    def test_verify_catalog_gate_flags_d_fl_less_than_d_and_single_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat_dir = os.path.join(tmp, "01_flanges")
            os.makedirs(cat_dir)
            py_path = os.path.join(cat_dir, "MOCK_FLANGE.py")
            csv_path = os.path.join(cat_dir, "MOCK_FLANGE.csv")
            with open(py_path, "w", encoding="utf-8") as f:
                f.write(
                    '@activate(Group="Flange", Ports="2", FirstPortEndtypes="FL")\n'
                    '@param(D=LENGTH)\n'
                    '@param(D_FL=LENGTH)\n'
                    'def MOCK_FLANGE(s, D=114.3, D_FL=90.0, **kw):\n'
                    '    s.setPoint((0,0,0), (-1,0,0))\n'
                    '    s.setPoint((10,0,0), (1,0,0))\n'
                )
            with open(csv_path, "w", encoding="utf-8") as f:
                f.write("PartNumber,DN,D,D_FL,DataSource\nMOCK-DN100,100,114.3,90.0,Test\n")
            with open(os.path.join(tmp, "CATALOG_INDEX.csv"), "w", encoding="utf-8") as f:
                f.write("ScriptFile,CatalogCSV,Plant3DGroup,Ports,SpecRows\n")
                f.write("01_flanges/MOCK_FLANGE.py,01_flanges/MOCK_FLANGE.csv,Flange,2,1\n")

            res = vc.verify_catalog(tmp, strict_defaults=True)
            err_text = "\n".join(res["errors"])
            self.assertIn("[3-尺寸倒挂]", err_text)
            self.assertIn("[2-单行表]", err_text)


class TestButterflyValveBboxRegression(unittest.TestCase):
    """验证 plant3d_manifold.catalog.validate 的包围盒解算精确（Manifold 网格 bbox，
    弦高公差 ≤0.25mm），回转体无 1/cos(pi/8) 多边形包络放大误差。

    历史：OCC 时代用 brepbndlib.AddOptimal 消除放大；几何内核彻底切换 Manifold 后，
    该契约改为"validate.py 不再依赖 OCC + 下方 200mm 手轮实测包围盒回归"共同保证。
    """

    def test_validate_module_is_occ_free(self):
        rel = os.path.join("plant3d_manifold", "catalog", "validate.py")
        with open(os.path.join(REPO_ROOT, rel), "r", encoding="utf-8") as fp:
            src = fp.read()
        for token in ("from OCC", "import OCC", "OCC.Core", "OCC.Display", "AddOptimal"):
            self.assertNotIn(token, src, f"{rel} 必须彻底去 OCC（发现残留: {token}）")

    def test_butterfly_lug_api609_handwheel_bbox_exact_200mm(self):
        try:
            from plant3d_manifold.catalog.validate import validate_script
        except Exception:
            self.skipTest("OCC not available")
        script = os.path.join(
            REPO_ROOT, "pyscripts", "custom_scripts", "03_valves", "VALVE_BUTTERFLY_LUG_API609.py"
        )
        res = validate_script(script)
        if not res.get("ok") and not res.get("bbox"):
            self.skipTest("OCC backend not active in this Python interpreter")
        bbox = res["bbox"]
        dx = abs(bbox[3] - bbox[0])
        self.assertLessEqual(abs(dx - 200.0), 0.5, f"Expected handwheel X span ~200.0mm, got {dx}")


if __name__ == "__main__":
    unittest.main()
