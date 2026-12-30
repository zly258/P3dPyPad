# -*- coding: utf-8 -*-
"""发布前校验与设备打包的测试。

校验部分只用 OCC 沙箱，不需要 AutoCAD；设备打包是纯 zip/XML，可离线断言。
"""

import io
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

_tests_dir = os.path.dirname(os.path.abspath(__file__))
if _tests_dir not in sys.path:
    sys.path.insert(0, _tests_dir)

import test_catalog_publish as helper
from plant3d_manifold.catalog import equipment, validate
from plant3d_manifold.catalog.model import inspect_script
from plant3d_manifold.catalog.publish import publish_scripts

SCRIPTS_CUSTOM = os.path.join(pkg_root, "pyscripts", "custom_scripts")
SCRIPTS = SCRIPTS_CUSTOM if os.path.isdir(SCRIPTS_CUSTOM) else os.path.join(pkg_root, "pyscripts")
# v1.1.0 起构件库改用标准细分名（原 SUPPORT_BEAM_BOLTED_HANGER /
# SUPPORT_PIPE_CLAMP / VALVE_GATE 已分别并入下列脚本）。
GATE = os.path.join(SCRIPTS, "05_supports", "HANGER_RIGID_ROD.py")
LB = os.path.join(SCRIPTS, "05_supports", "SHOE_CLAMP_HGT21629.py")
VALVE = os.path.join(SCRIPTS, "03_valves", "VALVE_GATE_GBT12221.py")
VESSEL = os.path.join(SCRIPTS, "06_equipment", "EQUIPMENT_VERTICAL_VESSEL.py")

# 两块互不相连的方块：用来验证"多实体"能被抓出来
SPLIT_SCRIPT = '''# -*- coding: utf-8 -*-
from varmain.primitiv import *
from varmain.custom import *

@activate(Group="Support", TooltipShort="断开测试", LengthUnit="mm", Ports="1")
@param(D=LENGTH, TooltipShort="外径")
def SPLIT_BODY(s, D=100.0, **kw):
    a = BOX(s, L=50.0, W=50.0, H=50.0).translate((0.0, 0.0, -500.0))
    b = BOX(s, L=50.0, W=50.0, H=50.0).translate((0.0, 0.0, 500.0))
    a.uniteWith(b)
    b.erase()
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
'''

# 端口写到了模型外面（典型的"把截面中心当基准"错法）
PORT_FAR_SCRIPT = '''# -*- coding: utf-8 -*-
from varmain.primitiv import *
from varmain.custom import *

@activate(Group="Valve", TooltipShort="端口跑偏测试", LengthUnit="mm", Ports="2")
@param(D=LENGTH, TooltipShort="外径")
def PORT_FAR(s, D=100.0, **kw):
    b = CYLINDER(s, R=D / 2.0, H=200.0, O=0.0).rotateY(90.0)
    s.setPoint((0, 0, 0), (-1, 0, 0))
    s.setPoint((5000.0, 0, 0), (1, 0, 0))
'''


def write_script(folder, name, source, csv_text=None):
    """写一份测试脚本 + 同名预设表（进元件库要求两者齐全）。"""
    script = os.path.join(folder, name + ".py")
    io.open(script, "w", encoding="utf-8").write(source)
    if csv_text is None:
        csv_text = u"PartNumber,DN,D,DataSource\nrow1,80,100.0,UnitTest\n"
    io.open(os.path.join(folder, name + ".csv"), "w", encoding="utf-8").write(csv_text)
    return script


class TestValidation(unittest.TestCase):

    def test_real_scripts_pass(self):
        for path in (GATE, LB, VALVE, VESSEL):
            result = validate.validate_script(path)
            self.assertTrue(result["ok"], os.path.basename(path) + " 应通过：" + str(result["issues"]))
            self.assertEqual(result["solids"], 1)
            self.assertGreaterEqual(result["ports"], 1)

    def test_disconnected_bodies_are_allowed_with_warning(self):
        # 96d5eb1 起，分体式/简化建模构件（如 CSGC004 上下两片抱箍）允许发布，
        # 由"不相连即拒绝"改为"给出独立分离实体警告"。此用例锁定该口径。
        tmp = tempfile.mkdtemp(prefix="val_")
        try:
            path = write_script(tmp, "SPLIT_BODY", SPLIT_SCRIPT)
            result = validate.validate_script(path)
            self.assertTrue(result["ok"], str(result["issues"]))
            self.assertEqual(result["solids"], 2)
            self.assertTrue(any("分离实体" in w for w in result["warnings"]),
                        result["warnings"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_port_outside_model_is_rejected(self):
        tmp = tempfile.mkdtemp(prefix="val_")
        try:
            path = write_script(tmp, "PORT_FAR", PORT_FAR_SCRIPT)
            result = validate.validate_script(path)
            self.assertFalse(result["ok"])
            self.assertTrue(any("之外" in issue for issue in result["issues"]), result["issues"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_support_ports_are_not_required_to_be_inside_steel(self):
        """支吊架端口在管道中心线上，本来就落在型钢外面，不能算错。"""
        result = validate.validate_script(LB)
        self.assertTrue(result["ok"])
        self.assertFalse(any("之外" in issue for issue in result["issues"]))

    def test_unpublishable_group_is_reported(self):
        """P3D_ 前缀的基准脚本不进元件库，发布时必须报"不可发布"。"""
        tmp = tempfile.mkdtemp(prefix="bench_")
        try:
            bench = os.path.join(tmp, "P3D_BENCH.py")
            io.open(bench, "w", encoding="utf-8").write(
                u"# -*- coding: utf-8 -*-\n"
                u"from varmain.primitiv import *\n"
                u"from varmain.custom import *\n\n"
                u"@activate(Group=\"Support\", TooltipShort=\"bench\", LengthUnit=\"mm\", Ports=\"1\")\n"
                u"def P3D_BENCH(s, **kw):\n"
                u"    BOX(s, L=100.0, W=100.0, H=100.0)\n"
                u"    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n")
            result = validate.validate_script(bench)
            self.assertFalse(result["ok"])
            self.assertTrue(any("不可发布" in issue for issue in result["issues"]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_clone_call_is_rejected(self):
        """真实 Plant 3D pyvariant.p3dprimitive 没有 .clone()，校验必须拦住。"""
        tmp = tempfile.mkdtemp(prefix="clone_")
        try:
            src = (
                u"# -*- coding: utf-8 -*-\n"
                u"from varmain.primitiv import *\n"
                u"from varmain.custom import *\n\n"
                u"@activate(Group=\"Support\", TooltipShort=\"clone测试\", LengthUnit=\"mm\", Ports=\"1\")\n"
                u"@param(D=LENGTH, TooltipShort=\"外径\")\n"
                u"def CLONE_PART(s, D=100.0, **kw):\n"
                u"    a = BOX(s, L=50.0, W=50.0, H=50.0)\n"
                u"    b = a.clone().rotateZ(60.0)\n"
                u"    a.uniteWith(b)\n"
                u"    b.erase()\n"
                u"    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n"
            )
            path = write_script(tmp, "CLONE_PART", src)
            result = validate.validate_script(path)
            self.assertFalse(result["ok"])
            self.assertTrue(any(".clone()" in issue for issue in result["issues"]), result["issues"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_four_contract_gates_negative_and_positive(self):
        """覆盖四类高频缺陷门禁的正反例：PIPE_REDUNDANT_SCRIPT / INVALID_GROUP_PORT_CONTRACT / PORT_COUNT_MISMATCH / MISSING_OR_INVALID_DN。"""
        tmp = tempfile.mkdtemp(prefix="gates4_")
        try:
            # 1. PIPE_REDUNDANT_SCRIPT：拦截常规圆管脚本，放行 CT_STRAIGHT* 桥架直段
            pipe_src = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Pipe", TooltipShort="圆管", LengthUnit="mm", Ports="2")\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def MY_ROUND_PIPE(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=100.0, O=0.0).rotateY(90.0)\n"
                u"    s.setPoint((0,0,0),(-1,0,0))\n    s.setPoint((100,0,0),(1,0,0))\n"
            )
            res = validate.validate_script(write_script(tmp, "MY_ROUND_PIPE", pipe_src))
            self.assertFalse(res["ok"])
            self.assertTrue(any("PIPE_REDUNDANT_SCRIPT" in i for i in res["issues"]), res["issues"])

            ct_src = pipe_src.replace("def MY_ROUND_PIPE", "def CT_STRAIGHT_DEMO")
            res_ct = validate.validate_script(write_script(tmp, "CT_STRAIGHT_DEMO", ct_src))
            self.assertTrue(res_ct["ok"], res_ct["issues"])

            # 2. INVALID_GROUP_PORT_CONTRACT：拦截单口 Valve / 双口 Support / 双口 Cap / 非 Olet 双口 Tee / 三口 Cross
            bad_cases = [
                ("ONE_PORT_VALVE", "Valve", "1"),
                ("TWO_PORT_SUPPORT", "Support", "2"),
                ("TWO_PORT_CAP", "Cap", "2"),
                ("TWO_PORT_TEE", "Tee", "2"),
                ("THREE_PORT_CROSS", "Cross", "3"),
            ]
            for name, grp, prt in bad_cases:
                sp_lines = "".join(
                    "    s.setPoint((0,0,0),(-1,0,0))\n" for _ in range(int(prt))
                )
                src = (
                    u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                    u'@activate(Group="%s", TooltipShort="t", LengthUnit="mm", Ports="%s")\n'
                    u'@param(D=LENGTH, TooltipShort="D")\n'
                    u"def %s(s, D=60.3, **kw):\n"
                    u"    BOX(s, L=100, W=100, H=100)\n%s" % (grp, prt, name, sp_lines)
                )
                r = validate.validate_script(write_script(tmp, name, src))
                self.assertFalse(r["ok"], name)
                self.assertTrue(any("INVALID_GROUP_PORT_CONTRACT" in i for i in r["issues"]), (name, r["issues"]))

            # 正例：1 口 Cap 与 2 口 BLIND_FIGURE8_DEMO 放行
            ok_cap = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Cap", TooltipShort="cap", LengthUnit="mm", Ports="1")\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def OK_ONE_CAP(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=50.0, O=0.0)\n"
                u"    s.setPoint((0,0,0),(0,0,-1))\n"
            )
            self.assertTrue(validate.validate_script(write_script(tmp, "OK_ONE_CAP", ok_cap))["ok"])

            # 3. PORT_COUNT_MISMATCH：拦截整型 Ports / 数量不符 / 零方向向量
            int_ports = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Valve", TooltipShort="v", LengthUnit="mm", Ports=2)\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def INT_PORT_VALVE(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=100.0, O=0.0).rotateY(90.0)\n"
                u"    s.setPoint((0,0,0),(-1,0,0))\n    s.setPoint((100,0,0),(1,0,0))\n"
            )
            r_int = validate.validate_script(write_script(tmp, "INT_PORT_VALVE", int_ports))
            self.assertFalse(r_int["ok"])
            self.assertTrue(any("PORT_COUNT_MISMATCH" in i for i in r_int["issues"]), r_int["issues"])

            bad_cnt = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Valve", TooltipShort="v", LengthUnit="mm", Ports="2")\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def CNT_MISMATCH_VALVE(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=100.0, O=0.0).rotateY(90.0)\n"
                u"    s.setPoint((0,0,0),(-1,0,0))\n"
            )
            r_cnt = validate.validate_script(write_script(tmp, "CNT_MISMATCH_VALVE", bad_cnt))
            self.assertFalse(r_cnt["ok"])
            self.assertTrue(any("PORT_COUNT_MISMATCH" in i for i in r_cnt["issues"]), r_cnt["issues"])

            zero_dir = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Valve", TooltipShort="v", LengthUnit="mm", Ports="2")\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def ZERO_DIR_VALVE(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=100.0, O=0.0).rotateY(90.0)\n"
                u"    s.setPoint((0,0,0),(0,0,0))\n    s.setPoint((100,0,0),(1,0,0))\n"
            )
            r_zd = validate.validate_script(write_script(tmp, "ZERO_DIR_VALVE", zero_dir))
            self.assertFalse(r_zd["ok"])
            self.assertTrue(any("PORT_COUNT_MISMATCH" in i for i in r_zd["issues"]), r_zd["issues"])

            # 4. MISSING_OR_INVALID_DN：拦截缺 DN 列、DN<=0、金属 DN==MatchingPipeOd；放行有效金属件与 OD 系列标注
            valid_valve_src = (
                u"from varmain.primitiv import *\nfrom varmain.custom import *\n"
                u'@activate(Group="Valve", TooltipShort="v", LengthUnit="mm", Ports="2")\n'
                u'@param(D=LENGTH, TooltipShort="D")\n'
                u"def DN_TEST_VALVE(s, D=60.3, **kw):\n"
                u"    CYLINDER(s, R=D/2.0, H=100.0, O=0.0).rotateY(90.0)\n"
                u"    s.setPoint((0,0,0),(-1,0,0))\n    s.setPoint((100,0,0),(1,0,0))\n"
            )
            r_nodn = validate.validate_script(
                write_script(tmp, "DN_TEST_VALVE", valid_valve_src, u"PartNumber,D,DataSource\nV1,60.3,Test\n")
            )
            self.assertFalse(r_nodn["ok"])
            self.assertTrue(any("MISSING_OR_INVALID_DN" in i for i in r_nodn["issues"]), r_nodn["issues"])

            r_eqod = validate.validate_script(
                write_script(tmp, "DN_TEST_VALVE", valid_valve_src, u"PartNumber,DN,MatchingPipeOd,D,DataSource\nV1,50,50,50,GB\n")
            )
            self.assertFalse(r_eqod["ok"])
            self.assertTrue(any("DN/OD" in i for i in r_eqod["issues"]), r_eqod["issues"])

            r_ok_metal = validate.validate_script(
                write_script(tmp, "DN_TEST_VALVE", valid_valve_src, u"PartNumber,DN,MatchingPipeOd,D,DataSource\nV1,50,60.3,60.3,GB\n")
            )
            self.assertTrue(r_ok_metal["ok"], r_ok_metal["issues"])

            r_ok_od = validate.validate_script(
                write_script(tmp, "DN_TEST_VALVE", valid_valve_src, u"PartNumber,DN,MatchingPipeOd,D,DataSource\nV1,50,50,50,OD系列塑料管\n")
            )
            self.assertTrue(r_ok_od["ok"], r_ok_od["issues"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestEquipmentPackaging(unittest.TestCase):

    def test_parse_script_reads_groups_and_params(self):
        info = equipment.parse_script(VESSEL)
        self.assertEqual(info["name"], "EQUIPMENT_VERTICAL_VESSEL")
        self.assertEqual(info["group"], "Equipment")
        self.assertEqual(info["ports"], 3)
        self.assertEqual(info["length_unit"], "mm")
        self.assertTrue(info["tooltip"])

        main = info["groups"][0]
        names = [item[0] for item in main[1]]
        self.assertIn("D_BODY", names)
        # 默认值要从 def 签名里取到，而不是写死的 0
        defaults = dict((n, d) for n, _t, d, _tip in main[1])
        self.assertEqual(defaults["D_BODY"], "800")

    def test_build_peqx_produces_valid_package(self):
        tmp = tempfile.mkdtemp(prefix="peqx_")
        try:
            path = os.path.join(tmp, "VESSEL.peqx")
            built = equipment.build_peqx(VESSEL, path)
            self.assertTrue(os.path.isfile(path))

            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
                self.assertIn("[Content_Types].xml", names)
                self.assertIn("content/EquipmentType.xml", names)
                self.assertIn("_rels/.rels", names)

                xml = archive.read("content/EquipmentType.xml").decode("utf-8")
                self.assertIn('Name="%s"' % built["name"], xml)
                self.assertIn('Type="C"', xml)
                self.assertIn('SubType="V"', xml)
                self.assertIn("PartType=", xml)
                self.assertIn("GUID=\"{", xml)
                self.assertIn("<Nozzles>", xml)
                self.assertIn(built["info"]["tooltip"], xml)
                # 参数类型映射：LENGTH→d、LENGTH0→d0
                self.assertIn('Name="D_BODY" DefaultValue="800" Type="d"', xml)
                # STRING 参数在 peqx 里没有对应类型，应被跳过
                self.assertNotIn('Name="ID"', xml)

                rels = archive.read("_rels/.rels").decode("utf-8")
                self.assertIn("Plant/Equipment/EquipmentType", rels)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_guid_is_stable_per_script(self):
        info = equipment.parse_script(VESSEL)
        first = equipment.build_equipment_xml(info)
        second = equipment.build_equipment_xml(info)
        self.assertEqual(first, second, "同一脚本每次打包的 GUID 必须一致")
        other = dict(info, name="SOMETHING_ELSE")
        self.assertNotEqual(equipment.build_equipment_xml(other), first)

    def test_equipment_group_is_routed_to_peqx_not_catalog(self):
        job = inspect_script(VESSEL)
        self.assertIsNone(job["skip_reason"])
        self.assertEqual(job["domain"], "equipment")
        self.assertTrue(job["params"])
        self.assertEqual(job["sizes"], [], "设备不靠预设表")


class TestPublishWithValidation(unittest.TestCase):

    def setUp(self):
        if not helper.plant_content_available():
            self.skipTest("本机没有可读的 Plant 3D 内容库，跳过发布测试")
        self.tmp = tempfile.mkdtemp(prefix="pub_")
        self.plant_root, self.content = helper.build_isolated_library(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_equipment_publish_writes_peqx_and_script(self):
        results = publish_scripts([VESSEL], content_dir=self.content, plant_root=self.plant_root,
                                  write_preview=False)
        self.assertEqual(results[0].status, "published", results[0].message)

        peqx = os.path.join(self.content, "equipment", "EQUIPMENT_VERTICAL_VESSEL.peqx")
        self.assertTrue(os.path.isfile(peqx), "设备必须生成 .peqx")
        from plant3d_manifold.catalog.store import category_folder_for_script, script_target_dir
        cs_root = os.path.join(self.content, "CustomScripts")
        copied = os.path.join(script_target_dir(cs_root, VESSEL), "EQUIPMENT_VERTICAL_VESSEL.py")
        self.assertTrue(os.path.isfile(copied), "脚本要复制到 CustomScripts 对应分类目录")
        if category_folder_for_script(VESSEL):
            self.assertFalse(os.path.exists(os.path.join(cs_root, "EQUIPMENT_VERTICAL_VESSEL.py")))

    def test_broken_script_is_not_published(self):
        broken = write_script(self.tmp, "SPLIT_BODY", SPLIT_SCRIPT)
        results = publish_scripts([broken], content_dir=self.content, plant_root=self.plant_root,
                                  write_preview=False)
        self.assertEqual(results[0].status, "failed")
        self.assertIn("校验不通过", results[0].message)
        self.assertFalse(os.path.isfile(os.path.join(self.content, "CustomScripts", "SPLIT_BODY.py")),
                         "校验没过就不该往库里写任何东西")

    def test_validation_can_be_skipped_explicitly(self):
        broken = write_script(self.tmp, "SPLIT_BODY", SPLIT_SCRIPT)
        results = publish_scripts([broken], content_dir=self.content, plant_root=self.plant_root,
                                  write_preview=False, validate=False)
        self.assertEqual(results[0].status, "published",
                         "显式关掉校验时应照旧发布（并自行承担风险）")


class TestDualCatalogAndDevloop(unittest.TestCase):
    """支吊架要同时写公制与英制两个 .acat；devloop 一轮 = 校验 + 发布。"""

    def setUp(self):
        if not helper.plant_content_available():
            self.skipTest("本机没有可读的 Plant 3D 内容库")
        self.tmp = tempfile.mkdtemp(prefix="dual_")
        self.plant_root, self.content = helper.build_isolated_library(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def _rows(path, stem):
        import sqlite3
        if not os.path.isfile(path):
            return 0
        con = sqlite3.connect(path)
        try:
            return con.execute(
                "SELECT COUNT(*) FROM EngineeringItems WHERE ContentGeometryTemplate LIKE ?",
                ("%" + stem + "%",)).fetchone()[0]
        finally:
            con.close()

    def test_support_goes_into_both_catalogs(self):
        results = publish_scripts([GATE], content_dir=self.content, plant_root=self.plant_root,
                                  write_preview=False)
        self.assertEqual(results[0].status, "published", results[0].message)

        # 构件名取自脚本本身，避免脚本改名后断言还在查旧名（历史上真的发生过）。
        stem = os.path.splitext(os.path.basename(GATE))[0]
        metric = os.path.join(self.content, "SUPPORTS Catalog metric.acat")
        imperial = os.path.join(self.content, "SUPPORTS Catalog.acat")
        self.assertEqual(self._rows(metric, stem), 5)
        self.assertEqual(self._rows(imperial, stem), 5,
                         "英制/通用支吊架库也要写一份")

    def test_equipment_peqx_carries_a_preview_image(self):
        results = publish_scripts([VESSEL], content_dir=self.content, plant_root=self.plant_root,
                                  write_preview=True)
        self.assertEqual(results[0].status, "published", results[0].message)

        peqx = os.path.join(self.content, "equipment", "EQUIPMENT_VERTICAL_VESSEL.peqx")
        with zipfile.ZipFile(peqx) as archive:
            previews = [n for n in archive.namelist() if n.startswith("preview/")]
            self.assertTrue(previews, "应带一张 200×200 预览图")
            rels = archive.read("_rels/.rels").decode("utf-8")
            self.assertIn("Plant/Equipment/Preview", rels)
            self.assertIn(previews[0], rels)

    def test_devloop_run_once_validates_then_publishes(self):
        from plant3d_manifold import devloop

        ok, summary = devloop.run_once(GATE, content=self.content, plant_root=self.plant_root,
                                       validate=True)
        self.assertTrue(ok, summary)
        self.assertIn("published", summary)

    def test_devloop_dry_run_writes_nothing(self):
        from plant3d_manifold import devloop

        before = os.path.isdir(os.path.join(self.content, "SUPPORTS Catalog", "200"))
        ok, summary = devloop.run_once(GATE, content=self.content, plant_root=self.plant_root,
                                       validate=True, dry_run=True)
        self.assertTrue(ok, summary)
        self.assertIn("干跑", summary)
        self.assertEqual(before, os.path.isdir(os.path.join(self.content, "SUPPORTS Catalog", "200")))

    def test_devloop_refuses_broken_script(self):
        from plant3d_manifold import devloop

        broken = write_script(self.tmp, "SPLIT_BODY", SPLIT_SCRIPT)
        ok, summary = devloop.run_once(broken, content=self.content, plant_root=self.plant_root,
                                       validate=True)
        self.assertFalse(ok)
        self.assertIn("校验不通过", summary)


if __name__ == "__main__":
    unittest.main()
