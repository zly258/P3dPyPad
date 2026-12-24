# -*- coding: utf-8 -*-
"""回归单测：阀门 ActuatorHeight/ActuatorWidth/Length 推导与回填、分类子目录落盘、LDesId _L 与注册表体检。"""

import glob
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

from plant3d_manifold.catalog import custom_xml
from plant3d_manifold.catalog.model import inspect_script
from plant3d_manifold.catalog.store import (
    _VALVE_CATALOG_SQL,
    _VALVE_SQL,
    _valve_face_length,
    backfill_valve_actuator_fields,
    category_folder_for_script,
    copy_script,
    derive_valve_actuator_fields,
    parse_param_definition,
)
from tools import check_script_registry

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestValveActuatorAndLength(unittest.TestCase):
    def test_all_valve_scripts_have_positive_mm_actuator_and_length(self):
        all_py = sorted(glob.glob(os.path.join(REPO_ROOT, "pyscripts", "custom_scripts", "**", "*.py"), recursive=True))
        checked = 0
        for p in all_py:
            job = inspect_script(p)
            if job.get("pnp_class") != "Valve" and "Valve" not in (job.get("chain") or []):
                continue
            stem = job["stem"]
            for sz in job.get("sizes") or []:
                call = sz.get("call") or {}
                meta = derive_valve_actuator_fields(stem, call, subtype=sz.get("subtype"))
                vlen = _valve_face_length(call)
                self.assertIsNotNone(vlen, f"{stem} missing Length")
                self.assertGreater(vlen, 0.0, f"{stem} Length <= 0")
                self.assertGreater(meta["ActuatorHeight"], 0.0, f"{stem} ActuatorHeight <= 0")
                self.assertGreater(meta["ActuatorWidth"], 0.0, f"{stem} ActuatorWidth <= 0")
                self.assertTrue(meta["ActuatorType"], f"{stem} empty ActuatorType")
                self.assertTrue(meta["OperatorType"], f"{stem} empty OperatorType")
                self.assertIn(meta["ControlValve"], (0, 1))
                self.assertIn(meta["ValveAlignment"], ("Inline", "Angle"))
                checked += 1
        self.assertGreaterEqual(checked, 400)

    def test_specific_valve_parameter_mapping(self):
        # 闸阀：H_OPEN -> ActuatorHeight, D_HW -> ActuatorWidth, Handwheel
        gate = derive_valve_actuator_fields(
            "VALVE_GATE_GBT12221",
            {"D": 114.3, "L_FACE": 229.0, "D_FL": 230.0, "C_FL": 23.9, "H_OPEN": 540.0, "D_HW": 264.0},
        )
        self.assertEqual(gate["ActuatorHeight"], 540.0)
        self.assertEqual(gate["ActuatorWidth"], 264.0)
        self.assertEqual(gate["ActuatorType"], "Handwheel")
        self.assertEqual(gate["ValveAlignment"], "Inline")

        # 球阀：H_LEVER -> ActuatorHeight, L_LEVER -> ActuatorWidth, Lever
        ball = derive_valve_actuator_fields(
            "VALVE_BALL_GBT12237",
            {"D": 114.3, "L_FACE": 229.0, "H_LEVER": 218.0, "L_LEVER": 334.0},
        )
        self.assertEqual(ball["ActuatorHeight"], 218.0)
        self.assertEqual(ball["ActuatorWidth"], 334.0)
        self.assertEqual(ball["ActuatorType"], "Lever")

        # 气动切断球阀：H_TOTAL / L_ACT, Pneumatic, ControlValve=1
        pneu = derive_valve_actuator_fields(
            "VALVE_BALL_PNEU_SDV",
            {"D": 114.3, "L_FACE": 229.0, "H_TOTAL": 460.0, "L_ACT": 380.0, "D_ACT": 143.0},
        )
        self.assertEqual(pneu["ActuatorHeight"], 460.0)
        self.assertEqual(pneu["ActuatorWidth"], 380.0)
        self.assertEqual(pneu["ActuatorType"], "Pneumatic")
        self.assertEqual(pneu["ControlValve"], 1)

        # 角式截止阀：ValveAlignment=Angle
        angle = derive_valve_actuator_fields(
            "VALVE_ANGLE_GLOBE",
            {"D": 88.9, "L_OUT": 140.0, "H_IN": 140.0, "H_TOP": 360.0, "D_HW": 240.0},
        )
        self.assertEqual(angle["ActuatorHeight"], 360.0)
        self.assertEqual(angle["ActuatorWidth"], 240.0)
        self.assertEqual(angle["ValveAlignment"], "Angle")

    def test_backfill_valve_actuator_fields_pcat_and_pspc_and_cli(self):
        tmp = tempfile.mkdtemp(prefix="p3d_test_valve_backfill_")
        try:
            for fname, valve_sql in (("test.pcat", _VALVE_CATALOG_SQL), ("test.pspc", _VALVE_SQL)):
                db_path = os.path.join(tmp, fname)
                con = sqlite3.connect(db_path)
                con.execute(
                    'CREATE TABLE "EngineeringItems" ('
                    '"PnPID" integer primary key, '
                    '"ContentGeometryTemplate" VarChar(255), '
                    '"ContentGeometryParamDefinition" VarChar(255))'
                )
                con.execute(valve_sql)
                con.execute(
                    'INSERT INTO EngineeringItems VALUES (10, ?, ?)',
                    ("VALVE_GATE_GBT12221", "D=114.3,L_FACE=229,D_FL=230,C_FL=23.9,H_OPEN=540,D_HW=264"),
                )
                con.execute('INSERT INTO Valve (PnPID, Length, ValveBodyType) VALUES (10, NULL, ?)', ("Valve",))
                con.execute(
                    'INSERT INTO EngineeringItems VALUES (11, ?, ?)',
                    ("VALVE_BALL_GBT12237", "D=114.3,L_FACE=229,H_LEVER=218,L_LEVER=334"),
                )
                con.execute('INSERT INTO Valve (PnPID, Length, ValveBodyType) VALUES (11, 229.0, ?)', ("Valve",))
                con.commit()
                con.close()

                # CLI --fix-valves
                proc = subprocess.run(
                    [sys.executable, os.path.join(REPO_ROOT, "tools", "build_custom_catalog_bundle.py"), "--fix-valves", db_path],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertIn("backfilled 2 Valve rows", proc.stdout)

                con = sqlite3.connect(db_path)
                rows = con.execute(
                    "SELECT PnPID, Length, ActuatorHeight, ActuatorWidth, ActuatorType, OperatorType, ActuatorFamilyName "
                    "FROM Valve ORDER BY PnPID"
                ).fetchall()
                con.close()
                self.assertEqual(rows[0], (10, 229.0, 540.0, 264.0, "Handwheel", "Handwheel", None))
                self.assertEqual(rows[1], (11, 229.0, 218.0, 334.0, "Lever", "Lever", None))

                # Idempotency check
                self.assertEqual(backfill_valve_actuator_fields(db_path), 0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_parse_param_definition(self):
        parsed = parse_param_definition("TYPE=VALVE,D=114.3,L_FACE=229,END=FL")
        self.assertNotIn("TYPE", parsed)
        self.assertEqual(parsed["D"], 114.3)
        self.assertEqual(parsed["L_FACE"], 229.0)
        self.assertEqual(parsed["END"], "FL")


class TestCategoryPlacementAndCustomXml(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p3d_test_cat_place_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_category_folder_and_copy_script_cleans_root_duplicate(self):
        valve_py = os.path.join(REPO_ROOT, "pyscripts", "custom_scripts", "03_valves", "VALVE_GATE_GBT12221.py")
        self.assertEqual(category_folder_for_script(valve_py), "p3d_valves")

        cs_root = os.path.join(self.tmp, "CustomScripts")
        os.makedirs(cs_root, exist_ok=True)
        # Pre-create stale root duplicate
        root_dup_py = os.path.join(cs_root, "VALVE_GATE_GBT12221.py")
        root_dup_xml = os.path.join(cs_root, "VALVE_GATE_GBT12221.xml")
        with open(root_dup_py, "w", encoding="utf-8") as fp:
            fp.write("# stale\n")
        with open(root_dup_xml, "w", encoding="utf-8") as fp:
            fp.write("<stale/>")

        dest = copy_script(self.tmp, valve_py)
        self.assertEqual(dest, os.path.join(cs_root, "p3d_valves", "VALVE_GATE_GBT12221.py"))
        self.assertTrue(os.path.isfile(dest))
        self.assertFalse(os.path.exists(root_dup_py))
        self.assertFalse(os.path.exists(root_dup_xml))

        # custom_xml writes into category subdir with LDesId="<stem>_L"
        job = inspect_script(valve_py)
        meta_out = custom_xml.write_custom_script_metadata(cs_root, job)
        xml_path = meta_out["script_xml"]
        self.assertEqual(xml_path, os.path.join(cs_root, "p3d_valves", "VALVE_GATE_GBT12221.xml"))
        self.assertTrue(os.path.isfile(xml_path))
        xml_text = open(xml_path, "r", encoding="utf-8-sig").read()
        self.assertIn('LDesId="VALVE_GATE_GBT12221_L"', xml_text)
        self.assertIn('SDesId="VALVE_GATE_GBT12221"', xml_text)

    def test_external_user_script_stays_in_root(self):
        ext_py = os.path.join(self.tmp, "MY_USER_PART.py")
        with open(ext_py, "w", encoding="utf-8") as fp:
            fp.write("# user script\n")
        self.assertEqual(category_folder_for_script(ext_py), "")
        dest = copy_script(self.tmp, ext_py)
        self.assertEqual(dest, os.path.join(self.tmp, "CustomScripts", "MY_USER_PART.py"))


class TestCheckScriptRegistry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p3d_test_reg_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_analyze_and_fix_and_non_blocking_warnings(self):
        cs = os.path.join(self.tmp, "CustomScripts")
        cat_dir = os.path.join(cs, "支吊架")
        os.makedirs(cat_dir, exist_ok=True)
        py_path = os.path.join(cat_dir, "SUP_DEMO.py")
        with open(py_path, "w", encoding="utf-8") as fp:
            fp.write('@activate(Group="Support")\ndef SUP_DEMO(s): pass\n')

        # Create fresh .pyc (should NOT trigger stale_pyc)
        pc_dir = os.path.join(cat_dir, "__pycache__")
        os.makedirs(pc_dir, exist_ok=True)
        pyc_path = os.path.join(pc_dir, "SUP_DEMO.cpython-311.pyc")
        with open(pyc_path, "wb") as fp:
            fp.write(b"0000")
        now = time.time()
        os.utime(py_path, (now - 10, now - 10))
        os.utime(pyc_path, (now, now))

        # Write ScriptGroup.xml with duplicate + dangling entry
        with open(os.path.join(cs, "ScriptGroup.xml"), "w", encoding="utf-8-sig") as fp:
            fp.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<ScriptInfo>\n'
                '\t<ScriptGroup><ScriptName>SUP_DEMO</ScriptName><Group>Support</Group><FirstPortEndtypes></FirstPortEndtypes></ScriptGroup>\n'
                '\t<ScriptGroup><ScriptName>sup_demo</ScriptName><Group>Support</Group><FirstPortEndtypes></FirstPortEndtypes></ScriptGroup>\n'
                '\t<ScriptGroup><ScriptName>GHOST_SCRIPT</ScriptName><Group>Valve</Group><FirstPortEndtypes></FirstPortEndtypes></ScriptGroup>\n'
                '</ScriptInfo>\n'
            )
        # Write variants.map with duplicate + dangling entry
        with open(os.path.join(cs, "variants.map"), "w", encoding="utf-8") as fp:
            fp.write("SUP_DEMO=支吊架\\SUP_DEMO\nsup_demo=支吊架\\SUP_DEMO\nGHOST_SCRIPT=GHOST_SCRIPT\n")
        # Write variants.xml with case-variant id
        with open(os.path.join(cs, "variants.xml"), "w", encoding="utf-8-sig") as fp:
            fp.write('<MsgList><ToolTipLongColl><Data id="SUP_DEMO_L">demo</Data></ToolTipLongColl></MsgList>\n')

        rep_before = check_script_registry.analyze(cs)
        self.assertFalse(rep_before["ok"])
        self.assertEqual(rep_before["sg_dup"], 1)
        self.assertEqual(rep_before["map_dup"], 1)
        self.assertEqual(rep_before["stale_pyc"], 0)

        # Run --fix
        fix_info = check_script_registry.fix_registries(cs)
        self.assertEqual(fix_info["sg_removed"], 2)
        self.assertEqual(fix_info["map_removed"], 2)

        rep_after = check_script_registry.analyze(cs)
        self.assertTrue(rep_after["ok"])
        self.assertEqual(rep_after["error_count"], 0)
        # Missing thumbnail is warning only (does not block ok, covering 242 supports without _200.png)
        self.assertEqual(rep_after["missing_thumbnail"], 1)
        self.assertTrue(any(i["code"] == "MISSING_THUMB" and i["severity"] == "warn" for i in rep_after["issues"]))


if __name__ == "__main__":
    unittest.main()
