# -*- coding: utf-8 -*-
"""增强库既能被构件导入，也能作为独立脚本参与批测，并覆盖全部扩展原语。"""

import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from plant3d_manifold.runner.sandbox import ManifoldSession, execute_script_source, run_script_in_sandbox


REPO_ROOT = Path(__file__).resolve().parents[1]
LIB = REPO_ROOT / "pyscripts" / "custom_scripts" / "p3d_cad_ext"
PROXY_PY = REPO_ROOT / "src" / "P3dPyPad" / "Resources" / "DEV_PROXY.py"
SHOWCASE_PY = REPO_ROOT / "pyscripts" / "test_scripts" / "P3D_EXT_SHOWCASE.py"

MODULE_NAMES = (
    "csg_core",
    "primitives_ext",
    "advanced_shapes",
    "ports_ext",
    "sections_ext",
    "valve_ext",
    "vessel_ext",
)


def _run_ext_snippet(snippet, ignore_wall=False):
    """在沙箱中执行一段调用 p3d_cad_ext API 的 Python 代码，返回 (session, shapes)。"""
    code = (
        "from varmain.primitiv import *\n"
        "from varmain.var_basic import *\n"
        "from p3d_cad_ext import *\n"
        "def DEMO(s):\n"
    )
    for line in snippet.strip("\n").splitlines():
        code += "    " + line + "\n"
    with patch.object(sys, "PnP3dACPAdapterIgnoreWallThickness", ignore_wall, create=True):
        ns, entry = execute_script_source(code, filename_hint="DEMO", origin="<p3d_cad_ext_test>")
        s = ManifoldSession()
        ns[entry](s)
        return s, s.get_final_shapes()


class TestCadExtEntries(unittest.TestCase):
    def check_model(self, name, bounds=None, volume=None, ports=1, ignore_wall=False):
        script_path = LIB / (name + ".py")
        with patch.object(sys, "PnP3dACPAdapterIgnoreWallThickness", ignore_wall, create=True):
            session, entry, shapes = run_script_in_sandbox(str(script_path))
        self.assertEqual(entry, name)
        # 确认无路径解析时仍选中同名入口（保证入口函数位于首个 def）。
        _, no_path_entry = execute_script_source(
            script_path.read_text(encoding="utf-8"), filename_hint=None, origin=str(script_path)
        )
        self.assertEqual(no_path_entry, name)
        self.assertEqual(len(session.ports), ports)
        self.assertEqual(len(shapes), 1)
        shape = shapes[0]
        self.assertEqual(shape.shell_count(), 1)
        if bounds is not None:
            for actual, expected in zip(shape.bounding_box(), bounds):
                self.assertAlmostEqual(actual, expected, delta=0.5)
        if volume is not None:
            # 圆弧离散化会略微减小体积。
            self.assertAlmostEqual(shape.volume(), volume, delta=volume * 0.03)
        return session, shape

    def test_csg_core(self):
        bounds = (-50, -50, 0, 50, 50, 40)
        solid = math.pi * (50**2 * 12 + 30**2 * 28)
        self.check_model("csg_core", bounds, solid - math.pi * 18**2 * 40)
        self.check_model("csg_core", bounds, solid, ignore_wall=True)

    def test_primitives_ext(self):
        plate = 160 * 80 - (4 - math.pi) * 12**2
        slot = (100 - 24) * 24 + math.pi * 12**2
        self.check_model("primitives_ext", (-80, -40, 0, 80, 40, 12), (plate - slot) * 12)

    def test_advanced_shapes(self):
        bounds = (0, -16, -16, 176, 156, 120)
        # 两个 90 度弯头各替换两段长度等于弯曲半径的直管。
        length = 160 + 140 + 120 - 4 * 48 + math.pi * 48
        self.check_model("advanced_shapes", bounds, math.pi * (16**2 - 12**2) * length, ports=2)
        self.check_model("advanced_shapes", bounds, math.pi * 16**2 * length, ports=2, ignore_wall=True)

    def test_new_module_entries(self):
        self.check_model("ports_ext", (-60, -20, -20, 60, 55, 20), ports=3)
        self.check_model("sections_ext", (-60, -40, 0, 60, 40, 200), ports=1)
        self.check_model("valve_ext", (-70, -70, 0, 70, 70, 70), ports=1)
        self.check_model("vessel_ext", (-60, -60, 0, 60, 60, 122), ports=1)

    def test_static_rules_and_export_isolation(self):
        for name in MODULE_NAMES:
            text = (LIB / (name + ".py")).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"^\s*from\s+\.", text, re.M), [], name)
            self.assertEqual(re.findall(r"@activate\b", text), [], name)
            self.assertEqual(re.findall(r"Tooltip\s*=", text), [], name)

        cs_dir = str(LIB.parent)
        code = (
            "import sys, types\n"
            f"sys.path.insert(0, {cs_dir!r})\n"
            "import p3d_cad_ext\n"
            f"for name in {MODULE_NAMES!r}:\n"
            "    assert name not in p3d_cad_ext.__all__, name\n"
            "    assert isinstance(getattr(p3d_cad_ext, name), types.ModuleType), name\n"
        )
        res = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)

    def test_late_varmain_injection(self):
        """在 varmain 尚未加载前导入 p3d_cad_ext，后续注入宿主后仍可正常建模。"""
        cs_dir = str(LIB.parent)
        showcase = str(SHOWCASE_PY)
        lib_dir = str(LIB)
        code = (
            "import sys\n"
            f"sys.path.insert(0, {cs_dir!r})\n"
            "import p3d_cad_ext\n"
            "import p3d_cad_ext.csg_core as cc\n"
            "import p3d_cad_ext.primitives_ext as pe\n"
            "import p3d_cad_ext.advanced_shapes as adv\n"
            "assert cc.CYLINDER is None and pe.BOX is None and adv.ARC3D is None\n"
            "from plant3d_manifold.runner.sandbox import run_script_in_sandbox\n"
            f"_, _, sh_show = run_script_in_sandbox({showcase!r})\n"
            "assert len(sh_show) == 12, len(sh_show)\n"
            f"for name in {MODULE_NAMES!r}:\n"
            f"    _, entry, sh = run_script_in_sandbox({lib_dir!r} + '/' + name + '.py')\n"
            "    assert entry == name and len(sh) == 1 and sh[0].shell_count() == 1\n"
        )
        res = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)

    def test_dev_proxy_ports_string_and_execution(self):
        proxy_src = PROXY_PY.read_text(encoding="utf-8")
        self.assertRegex(proxy_src, r'@activate\([^)]*Ports\s*=\s*"2"')
        self.assertIsNone(re.search(r'@activate\([^)]*Ports\s*=\s*2\b', proxy_src))

        tmp = Path(tempfile.mkdtemp(prefix="p3d_ext_proxy_"))
        try:
            proxy_copy = tmp / "DEV_PROXY.py"
            proxy_copy.write_text(proxy_src, encoding="utf-8")
            core_path = tmp / "dev_core.pyinc"
            log_path = tmp / "dev_reload.log"
            expected_ports = {
                "csg_core": 1,
                "primitives_ext": 1,
                "advanced_shapes": 2,
                "ports_ext": 3,
                "sections_ext": 1,
                "valve_ext": 1,
                "vessel_ext": 1,
            }
            for name in MODULE_NAMES:
                body = (LIB / (name + ".py")).read_text(encoding="utf-8")
                wrapped = (
                    f"{body}\n\n"
                    f"def ACP_DEV_BUILD(s, *args, **ignored):\n"
                    f"    return {name}(s)\n"
                )
                core_path.write_text(wrapped, encoding="utf-8")
                if log_path.exists():
                    log_path.unlink()
                ns, entry = execute_script_source(
                    proxy_src, filename_hint="DEV_PROXY", origin=str(proxy_copy)
                )
                ns["__file__"] = str(proxy_copy)
                session = ManifoldSession()
                ns[entry](session, REV=100001.0)
                shapes = session.get_final_shapes()
                self.assertEqual(len(session.ports), expected_ports[name], name)
                self.assertEqual(len(shapes), 1, name)
                self.assertEqual(shapes[0].shell_count(), 1, name)
                self.assertTrue(log_path.read_text(encoding="utf-8").startswith("OK "), name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_csg_core_enhancements(self):
        _, shapes = _run_ext_snippet("""
            b1 = unite_all([box_xyz(s, 10, 10, 10, anchor="min") for _ in range(5)], pairwise=True)
            b2 = grid_array(s, lambda h: CYLINDER(h, R=4.0, H=10.0, O=0.0), 3, 2, 20.0, 20.0)
            b2.translate((100.0, 0.0, 0.0))
            b3 = hex_grid_array(s, lambda h: CYLINDER(h, R=3.0, H=10.0, O=0.0), 3, 3, 18.0)
            b3.translate((200.0, 0.0, 0.0))
            bar = box_xyz(s, 40.0, 10.0, 80.0, anchor="bottom")
            orient_frame(bar, (0.0, 1.0, 0.0), x_hint=(0.0, 0.0, 1.0))
            bar.translate((300.0, 0.0, 0.0))
            copy_symmetry(s, lambda h: box_xyz(h, 10.0, 10.0, 10.0, anchor="min"), axis="X", offset=20.0)
        """)
        # pairwise unite_all 1 + grid_array 6 + hex_grid_array 9 + orient_frame 1 + copy_symmetry 2
        self.assertEqual(len(shapes), 5)
        self.assertEqual(shapes[0].shell_count(), 1)
        self.assertEqual(shapes[1].shell_count(), 6)
        self.assertEqual(shapes[2].shell_count(), 9)
        self.assertAlmostEqual(shapes[3].bounding_box()[3] - shapes[3].bounding_box()[0], 10.0, delta=0.2)
        self.assertAlmostEqual(shapes[3].bounding_box()[4] - shapes[3].bounding_box()[1], 80.0, delta=0.2)
        self.assertAlmostEqual(shapes[3].bounding_box()[5] - shapes[3].bounding_box()[2], 40.0, delta=0.2)
        self.assertEqual(shapes[4].shell_count(), 2)

    def test_primitives_ext_enhancements(self):
        _, shapes = _run_ext_snippet("""
            flange_ring(s, od=180, id=80, t=22, pcd=140, bolt_d=14, bolt_n=8,
                        rf_od=120, rf_h=4, chamfer=2, face_type="T",
                        hub_od=110, hub_od_top=92, hub_h=24, skip_angles=[45.0], anchor="center")
            flange_ring(s, od=180, id=80, t=22, pcd=140, bolt_d=14, bolt_n=4,
                        face_od=120, face_h=4, face_type="G")
            flange_ring(s, od=180, id=80, t=22, face_od=120, face_h=3, face_type="FM")
            rib_plate(s, 60, 50, 8, anchor="center")
            washer_ring(s, od=30, id=16, t=3, chamfer=0.5, anchor="center")
            hex_bolt(s, d=16, length=60, anchor="under_head")
            stud_bolt(s, d=16, length=100, with_nuts=True, anchor="center")
            u_bolt(s, pipe_od=60, rod_d=10, leg_extra=35, anchor="center")
        """)
        self.assertEqual(len(shapes), 8)
        for sh in shapes:
            self.assertEqual(sh.shell_count(), 1)
            self.assertGreater(sh.volume(), 100.0)
        # flange_ring anchor="center" 时 Z 对称
        f0 = shapes[0].bounding_box()
        self.assertAlmostEqual(f0[2] + f0[5], 0.0, delta=0.2)
        self.assertAlmostEqual(f0[5] - f0[2], 50.0, delta=0.2)
        # u_bolt: pipe_od=60, rod_d=10, leg_extra=35 -> r_arc=35, leg=65, 总高=65+40=105
        ub = shapes[7].bounding_box()
        self.assertAlmostEqual(ub[0], -40.0, delta=0.3)
        self.assertAlmostEqual(ub[3], 40.0, delta=0.3)
        self.assertAlmostEqual(ub[5] - ub[2], 105.0, delta=0.5)
        expected_ub_vol = math.pi * 5**2 * (2 * 65 + math.pi * 35)
        self.assertAlmostEqual(shapes[7].volume(), expected_ub_vol, delta=expected_ub_vol * 0.02)

    def test_advanced_shapes_enhancements(self):
        _, shapes = _run_ext_snippet("""
            poly = [(0, 0), (50, 0), (100, 0), (100, 0), (100, 60), (40, 60), (40, 30), (0, 30)]
            poly_extrude(s, poly, height=15, anchor="bottom")
            helical_sweep_approx(s, major_r=40, pitch=26, turns=1.5, tube_d=12, segs_per_turn=20, id=8, max_segs=36)
        """)
        self.assertEqual(len(shapes), 2)
        self.assertEqual(shapes[0].shell_count(), 1)
        # 多边形面积: 100*60 - 40*30 = 4800, 拉伸 15 -> 72000
        self.assertAlmostEqual(shapes[0].volume(), 72000.0, delta=500.0)
        self.assertEqual(shapes[1].shell_count(), 1)
        self.assertGreater(shapes[1].volume(), 1000.0)

    def test_ports_ext_helpers(self):
        s1, _ = _run_ext_snippet('set_two_ports_x(s, 200.0, centered=True)')
        self.assertEqual(len(s1.ports), 2)
        self.assertEqual(s1.ports[0]["point"], (-100.0, 0.0, 0.0))
        self.assertEqual(s1.ports[1]["dir"], (1.0, 0.0, 0.0))

        s2, _ = _run_ext_snippet('set_two_ports_axis(s, (0, 0, 0), (0, 0, 100))')
        self.assertEqual(s2.ports[0]["dir"], (0.0, 0.0, -1.0))
        self.assertEqual(s2.ports[1]["dir"], (0.0, 0.0, 1.0))

        s3, _ = _run_ext_snippet('set_elbow_ports(s, (0, 0, 0), (-1, 0, 0), (0, 1, 0), 80.0)')
        self.assertEqual(s3.ports[0]["point"], (-80.0, 0.0, 0.0))
        self.assertEqual(s3.ports[1]["point"], (0.0, 80.0, 0.0))

        s4, _ = _run_ext_snippet('set_cross_ports(s, 200.0, 160.0, branch_axis="Z")')
        self.assertEqual(len(s4.ports), 4)
        self.assertEqual(s4.ports[3]["point"], (0.0, 0.0, 80.0))

    def test_sections_ext_shapes(self):
        _, shapes = _run_ext_snippet("""
            i_beam(s, height=150, width=100, web_t=8, flange_t=12, length=300, anchor="bottom")
            channel_steel(s, height=120, width=60, web_t=7, flange_t=10, length=250, anchor="center")
            angle_steel(s, leg_a=80, leg_b=60, thickness=8, length=200, anchor="bottom")
            t_beam(s, height=100, width=80, web_t=8, flange_t=10, length=180, anchor="bottom")
            rect_tube(s, dx=100, dy=60, wall_t=6, length=220, corner_r=8, anchor="bottom")
        """)
        self.assertEqual(len(shapes), 5)
        for sh in shapes:
            self.assertEqual(sh.shell_count(), 1)
        # i_beam 体积 = (2*100*12 + (150-24)*8) * 300 = 1022400
        self.assertAlmostEqual(shapes[0].volume(), 1022400.0, delta=500.0)
        # rect_tube 空心体积明显小于实心
        self.assertLess(shapes[4].volume(), 100 * 60 * 220 * 0.5)

    def test_valve_ext_shapes(self):
        _, shapes = _run_ext_snippet("""
            iso5211_pad(s, od=70, height=12, pcd=50, bolt_d=7, bolt_n=4, bore_d=14, square=True)
            handwheel(s, wheel_d=180, rim_d=18, hub_d=34, hub_h=24, spoke_n=4, bore_d=14)
            lever_handle(s, length=200, width=24, thickness=8, hub_d=30, hub_h=20, offset_z=12, grip_l=80, grip_d=22)
            bonnet_flange(s, od=130, t=18, neck_od=72, neck_h=40, pcd=100, bolt_d=12, bolt_n=6, bore_d=40)
            stuffing_box(s, od=56, id=24, height=45)
            bellows_sleeve(s, od=60, id=34, length=72, waves=6)
        """)
        self.assertEqual(len(shapes), 6)
        for sh in shapes:
            self.assertEqual(sh.shell_count(), 1)
            self.assertGreater(sh.volume(), 500.0)

    def test_vessel_ext_shapes(self):
        _, shapes = _run_ext_snippet("""
            ellipsoidal_head(s, od=200, wall_t=8, ratio=0.25, straight_h=20, orientation="top", segments=12)
            hemispherical_head(s, od=180, wall_t=6, straight_h=10, orientation="bottom", segments=10)
            torispherical_head(s, od=200, wall_t=6, straight_h=15, orientation="top", segments=12)
            saddle_support(s, vessel_od=200, saddle_w=180, saddle_h=80, saddle_t=16, base_l=200, base_w=60, base_t=12)
            lifting_lug(s, width=80, height=110, thickness=12, hole_d=32)
            support_lug(s, width=90, depth=70, height=85, thickness=12)
            skirt_support(s, od=200, height=160, wall_t=10, base_od=240, base_t=14)
        """)
        self.assertEqual(len(shapes), 7)
        for sh in shapes:
            self.assertEqual(sh.shell_count(), 1)
            self.assertGreater(sh.volume(), 1000.0)
        # bottom 朝向的半球封头应位于 Z <= 0
        self.assertLessEqual(shapes[1].bounding_box()[5], 0.5)
        self.assertAlmostEqual(shapes[1].bounding_box()[2], -100.0, delta=1.0)
