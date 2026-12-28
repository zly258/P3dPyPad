# -*- coding: utf-8 -*-
"""元件发布域策略（DOMAIN_POLICIES）、错库拦截、混批分流与 Nozzle/Actuator 入库测试。"""

import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from plant3d_manifold.catalog import destinations, model, policies, store
from plant3d_manifold.catalog.audit import audit_publish_job
from plant3d_manifold.catalog.publish import publish_scripts


PLANT_CPAK = Path(r"C:\AutoCAD Plant 3D 2026 Content\CPak Common")


def _write_script(folder: Path, stem: str, group: str, ports: str = "1",
                  extra_params: str = "", body: str = "") -> Path:
    py = folder / f"{stem}.py"
    py.write_text(
        "# -*- coding: utf-8 -*-\n"
        "from varmain.primitiv import *\n"
        "from varmain.custom import *\n"
        f'@activate(Group="{group}", TooltipShort="{stem}", LengthUnit="mm", Ports="{ports}")\n'
        '@group("MainDimensions")\n'
        '@param(D=LENGTH, TooltipShort="OD")\n'
        '@param(L=LENGTH, TooltipShort="Length")\n'
        f"{extra_params}"
        f"def {stem}(s, D=100.0, L=120.0, **kw):\n"
        "    CYLINDER(s, R=float(D)*0.5, H=float(L), O=0.0)\n"
        "    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))\n"
        f"{body}\n",
        encoding="utf-8",
    )
    csv_path = folder / f"{stem}.csv"
    csv_path.write_text(
        "PartNumber,ShortDescription,D,L,DataSource\n"
        f"{stem}_100,{stem} DN100,100,120,Test\n",
        encoding="utf-8",
    )
    return py


class TestCatalogDomainPolicies(unittest.TestCase):
    def test_groups_and_store_domains_complete(self):
        group_domains = {spec["domain"] for spec in model._GROUPS.values()}
        for dom in group_domains:
            self.assertIn(dom, store._DOMAINS, f"store._DOMAINS 缺少域: {dom}")
            self.assertIn(dom, policies.DOMAIN_POLICIES, f"DOMAIN_POLICIES 缺少域: {dom}")

        for locked_file, dom in policies.LOCKED_DOMAIN_BY_FILE.items():
            self.assertIn(dom, policies.DOMAIN_POLICIES)
            if dom != "structure":
                self.assertIn(locked_file, destinations.LOCKED_CATALOG_FILES)

    def test_catalog_compatibility_guards(self):
        ok, _, rec = policies.check_catalog_compatibility("nozzle", "CustomParts Metric Catalog.pcat")
        self.assertFalse(ok)
        self.assertEqual(rec, "NOZZLE Catalog.acat")

        ok, _, _ = policies.check_catalog_compatibility("nozzle", "SUPPORTS Catalog metric.acat")
        self.assertFalse(ok)

        ok, _, _ = policies.check_catalog_compatibility("nozzle", "NOZZLE Catalog.acat", "Equipment")
        self.assertTrue(ok)

        ok, _, rec = policies.check_catalog_compatibility("piping", "NOZZLE Catalog.acat")
        self.assertFalse(ok)
        self.assertEqual(rec, "CustomParts Metric Catalog.pcat")

        ok, _, _ = policies.check_catalog_compatibility("piping", "Actuator Catalog.acat")
        self.assertFalse(ok)

        ok, _, rec = policies.check_catalog_compatibility("actuator", "MyValves.pcat")
        self.assertFalse(ok)
        self.assertEqual(rec, "Actuator Catalog.acat")

        ok, _, _ = policies.check_catalog_compatibility("actuator", "Actuator Catalog.acat", "Valve Actuators")
        self.assertTrue(ok)

        ok, _, _ = policies.check_catalog_compatibility("support", "MyPipes.pcat")
        self.assertTrue(ok)

        ok, _, rec = policies.check_catalog_compatibility("support", "NOZZLE Catalog.acat")
        self.assertFalse(ok)
        self.assertEqual(rec, "SUPPORTS Catalog metric.acat")

        ok, _, rec = policies.check_catalog_compatibility("support", "MySupports.zip")
        self.assertFalse(ok)
        self.assertEqual(rec, "SUPPORTS Catalog metric.acat")

        ok, msg, _ = policies.check_catalog_compatibility("equipment", "MyPipes.pcat")
        self.assertFalse(ok)
        self.assertIn("发布设备", msg)

        ok, msg, _ = policies.check_catalog_compatibility("structure", "MyPipes.pcat")
        self.assertFalse(ok)
        self.assertIn("结构钢", msg)

    def test_bucket_jobs_by_target_mixed_batch(self):
        jobs = [
            {"stem": "V1", "domain": "piping", "pnp_class": "Valve"},
            {"stem": "G1", "domain": "piping", "pnp_class": "Gasket"},
            {"stem": "N1", "domain": "nozzle", "pnp_class": "Nozzle"},
            {"stem": "A1", "domain": "actuator", "pnp_class": "ValveActuator"},
            {"stem": "S1", "domain": "support", "pnp_class": "Support"},
            {"stem": "E1", "domain": "equipment", "pnp_class": "Equipment"},
        ]
        plan = policies.bucket_jobs_by_target(jobs, requested_catalog_file="MyPipes.pcat")
        by_file = {b["catalog_file"]: [j["stem"] for j in b["jobs"]] for b in plan["buckets"]}
        self.assertEqual(sorted(by_file["MyPipes.pcat"]), ["G1", "S1", "V1"])
        self.assertEqual(by_file["NOZZLE Catalog.acat"], ["N1"])
        self.assertEqual(by_file["Actuator Catalog.acat"], ["A1"])
        self.assertEqual(len(plan["blocked"]), 1)
        self.assertEqual(plan["blocked"][0]["job"]["stem"], "E1")

    def test_audit_policies_for_nozzle_fasteners_actuator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            nz_py = _write_script(root, "NZ_TEST", "Nozzle")
            nz_res = audit_publish_job(model.inspect_script(str(nz_py), auto_generate_sizes=True))
            req_keys = {m["key"] for m in nz_res["missing"] if m["severity"] == "required"}
            self.assertNotIn("iso", req_keys)

            gk_py = _write_script(root, "GK_TEST", "Gasket", ports="2")
            gk_res = audit_publish_job(model.inspect_script(str(gk_py), auto_generate_sizes=True))
            rec_keys = {m["key"] for m in gk_res["missing"] if m["severity"] == "recommended"}
            self.assertEqual(rec_keys, set())

            act_py = _write_script(root, "ACT_TEST", "Actuator")
            act_res = audit_publish_job(model.inspect_script(str(act_py), auto_generate_sizes=True))
            act_req = {m["key"] for m in act_res["missing"] if m["severity"] == "required"}
            self.assertNotIn("iso", act_req)
            self.assertNotIn("dn_od", act_req)

    def test_store_rejects_incompatible_override(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(store.PublishError):
                store.LibrarySession(
                    td, str(PLANT_CPAK.parent), "nozzle",
                    catalog_file_override="Wrong.pcat",
                )

    @unittest.skipUnless((PLANT_CPAK / "NOZZLE Catalog.acat").is_file() and (PLANT_CPAK / "Actuator Catalog.acat").is_file(),
                         "需要本机 Plant 3D 2026 原厂 NOZZLE/Actuator 模板库")
    def test_end_to_end_nozzle_and_actuator_publish(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            content = tmp / "CPak Common"
            scripts_src = tmp / "scripts"
            content.mkdir()
            scripts_src.mkdir()

            shutil.copy2(PLANT_CPAK / "NOZZLE Catalog.acat", content / "NOZZLE Catalog.acat")
            shutil.copy2(PLANT_CPAK / "Actuator Catalog.acat", content / "Actuator Catalog.acat")
            shutil.copy2(PLANT_CPAK / "CustomParts Metric Catalog.pcat", content / "CustomParts Metric Catalog.pcat")

            nz_py = _write_script(scripts_src, "NZ_MANHOLE_TEST", "Nozzle")
            act_py = _write_script(scripts_src, "ACT_UNIT_TEST", "Actuator")

            # 1) 显式错指 .pcat 且不开启自动分流 -> 必须跳过
            res_skip = publish_scripts(
                [str(nz_py)], content_dir=str(content), plant_root=str(PLANT_CPAK.parent),
                write_preview=False, validate=False, catalog_file="CustomParts Metric Catalog.pcat",
                auto_route_locked=False,
            )
            self.assertEqual(res_skip[0].status, "skipped")
            self.assertIn("NOZZLE Catalog.acat", res_skip[0].message)

            # 2) 开启自动分流 -> Nozzle 写入 NOZZLE Catalog.acat，Actuator 写入 Actuator Catalog.acat
            res_ok = publish_scripts(
                [str(nz_py), str(act_py)],
                content_dir=str(content),
                plant_root=str(PLANT_CPAK.parent),
                write_preview=False,
                validate=False,
                catalog_file="CustomParts Metric Catalog.pcat",
                auto_route_locked=True,
            )
            self.assertEqual([r.status for r in res_ok], ["published", "published"])

            # 校验 NOZZLE Catalog.acat
            con = sqlite3.connect(str(content / "NOZZLE Catalog.acat"))
            try:
                self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                ct = con.execute("SELECT ContentType FROM RepositoryDescriptor").fetchone()[0]
                self.assertEqual(ct, "Equipment")
                row = con.execute(
                    "SELECT PartCategory, ContentIsoSymbolDefinition FROM EngineeringItems WHERE ContentGeometryTemplate=?",
                    ("NZ_MANHOLE_TEST",),
                ).fetchone()
                self.assertIsNotNone(row)
                self.assertIsNone(row[0])
                self.assertIsNone(row[1])
                views = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view'")}
                self.assertIn("Nozzle_PNP", views)
            finally:
                con.close()

            # 校验 Actuator Catalog.acat
            con2 = sqlite3.connect(str(content / "Actuator Catalog.acat"))
            try:
                self.assertEqual(con2.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                ct2 = con2.execute("SELECT ContentType FROM RepositoryDescriptor").fetchone()[0]
                self.assertEqual(ct2, "Valve Actuators")
                cnt = con2.execute(
                    "SELECT COUNT(*) FROM EngineeringItems WHERE ContentGeometryTemplate=?",
                    ("ACT_UNIT_TEST",),
                ).fetchone()[0]
                self.assertEqual(cnt, 1)
                views2 = {r[0] for r in con2.execute("SELECT name FROM sqlite_master WHERE type='view'")}
                self.assertIn("ValveActuator_PNP", views2)
            finally:
                con2.close()

    @unittest.skipUnless((PLANT_CPAK / "CustomScripts" / "p3d_nozzles").is_dir() and (PLANT_CPAK / "NOZZLE Catalog.acat").is_file(),
                         "需要本机 21 个 p3d_nozzles 脚本与原厂 NOZZLE Catalog.acat")
    def test_real_21_nozzles_publish_to_temp_copy(self):
        nz_dir = PLANT_CPAK / "CustomScripts" / "p3d_nozzles"
        nz_paths = sorted(str(p) for p in nz_dir.glob("*.py") if not p.name.startswith("_"))
        self.assertEqual(len(nz_paths), 21)

        with tempfile.TemporaryDirectory() as td:
            content = Path(td) / "CPak Common"
            content.mkdir()
            shutil.copy2(PLANT_CPAK / "NOZZLE Catalog.acat", content / "NOZZLE Catalog.acat")

            results = publish_scripts(
                nz_paths,
                content_dir=str(content),
                plant_root=str(PLANT_CPAK.parent),
                write_preview=False,
                validate=False,
                auto_generate_sizes=True,
                catalog_file="NOZZLE Catalog.acat",
                catalog_name="NOZZLE Catalog",
            )
            statuses = [r.status for r in results]
            failed = [(os.path.basename(r.script), r.status, r.message) for r in results if r.status != "published"]
            self.assertEqual(failed, [], f"部分管嘴发布未成功: {failed}")
            self.assertEqual(len(statuses), 21)
