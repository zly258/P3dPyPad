# -*- coding: utf-8 -*-
"""增强库既能被构件导入，也能作为独立脚本参与批测。"""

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


class TestCadExtEntries(unittest.TestCase):
    def check_model(self, name, bounds, volume, ports=1, ignore_wall=False):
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
        for actual, expected in zip(shape.bounding_box(), bounds):
            self.assertAlmostEqual(actual, expected, delta=0.1)
        # 圆弧离散化会略微减小体积。
        self.assertAlmostEqual(shape.volume(), volume, delta=volume * 0.02)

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

    def test_package_exports_do_not_shadow_submodules(self):
        cs_dir = str(LIB.parent)
        code = (
            "import sys, types\n"
            f"sys.path.insert(0, {cs_dir!r})\n"
            "import p3d_cad_ext\n"
            "for name in ('csg_core', 'primitives_ext', 'advanced_shapes'):\n"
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
            "for name in ('csg_core', 'primitives_ext', 'advanced_shapes'):\n"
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
            for name, ports in (("csg_core", 1), ("primitives_ext", 1), ("advanced_shapes", 2)):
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
                self.assertEqual(len(session.ports), ports)
                self.assertEqual(len(shapes), 1)
                self.assertEqual(shapes[0].shell_count(), 1)
                self.assertTrue(log_path.read_text(encoding="utf-8").startswith("OK "))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
