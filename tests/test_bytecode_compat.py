# -*- coding: utf-8 -*-
"""P0/P1/P2 双版本字节码兼容性测试。

覆盖：
  P0 – 版本探测 (pyc_version) 与双引擎 decompile_pyc_bytes
  P0 – sandbox._find_variants_zip 返回可反编译路径
  P1 – golden AST 对比：同一构件 2019/2026 两版 zip 解出的签名一致
  P2 – get_variants_zip_info 返回结构与版本信息
"""

import os
import sys
import types
import unittest
import zipfile

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

from plant3d_manifold.pyc_version import (
    detect_pyc_version,
    pyc_header_size,
    is_supported_pyc_version,
    detect_zip_pyc_version,
    describe_variants_zip,
)
from plant3d_manifold.decompiler import decompile_pyc_bytes

ZIP_2019 = r"C:\AutoCAD Plant 3D 2019 Content\CPak Common\variants.zip"
ZIP_2026 = r"C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip"


def _have(path):
    return os.path.isfile(path)


SAMPLES = [
    "varmain/arcsub/cpbsub/cpb.pyc",
    "varmain/primitiv.pyc",
    "varmain/var_basic.pyc",
    "aqa/math/__init__.pyc",
]


class TestPycVersionDetect(unittest.TestCase):

    def test_magic_27(self):
        magic = b"\x03\xf3\r\n\x00\x00\x00\x00extra"
        self.assertEqual(detect_pyc_version(magic), "2.7")
        self.assertEqual(pyc_header_size(magic), 8)
        self.assertTrue(is_supported_pyc_version("2.7"))

    def test_magic_311(self):
        magic = b"\xa7\r\r\n" + b"\x00" * 12
        self.assertEqual(detect_pyc_version(magic), "3.11")
        self.assertEqual(pyc_header_size(magic), 16)
        self.assertTrue(is_supported_pyc_version("3.11"))

    def test_unknown_header_size(self):
        self.assertEqual(pyc_header_size(b"\x00\x00\x00\x00"), 8)

    def test_zip_version_2019(self):
        if not _have(ZIP_2019):
            self.skipTest("2019 zip not present")
        v = detect_zip_pyc_version(ZIP_2019)
        self.assertEqual(v, "2.7")

    def test_zip_version_2026(self):
        if not _have(ZIP_2026):
            self.skipTest("2026 zip not present")
        v = detect_zip_pyc_version(ZIP_2026)
        self.assertEqual(v, "3.11")

    def test_describe_variants_zip(self):
        if not _have(ZIP_2019):
            self.skipTest("2019 zip not present")
        label = describe_variants_zip(ZIP_2019)
        self.assertIn("Py2.7", label)
        self.assertIn("ok", label)


class TestDecompilePy27(unittest.TestCase):
    """Engine A: Python 2.7 pyc -> Python 3 source."""

    @classmethod
    def setUpClass(cls):
        if not _have(ZIP_2019):
            raise unittest.SkipTest("2019 zip not present")
        cls.zf = zipfile.ZipFile(ZIP_2019)

    @classmethod
    def tearDownClass(cls):
        cls.zf.close()

    def _decompile(self, name):
        raw = self.zf.read(name)
        self.assertEqual(detect_pyc_version(raw), "2.7")
        src = decompile_pyc_bytes(raw, use_p2_cmp=True)
        return src

    def test_cpb_has_def_and_activate(self):
        src = self._decompile("varmain/arcsub/cpbsub/cpb.pyc")
        self.assertIn("def CPB(", src)
        self.assertIn("@activate(", src)

    def test_primitiv_has_pipe(self):
        src = self._decompile("varmain/primitiv.pyc")
        self.assertIn("def PIPE(", src)

    def test_var_basic_has_cornerbox(self):
        src = self._decompile("varmain/var_basic.pyc")
        self.assertIn("def CORNERBOX(", src)

    def test_aqa_math_has_asDegrees(self):
        src = self._decompile("aqa/math/__init__.pyc")
        self.assertIn("def asDegrees(", src)


class TestDecompilePy311(unittest.TestCase):
    """Engine B: Python 3.11 pyc -> Python 3 source."""

    @classmethod
    def setUpClass(cls):
        if not _have(ZIP_2026):
            raise unittest.SkipTest("2026 zip not present")
        cls.zf = zipfile.ZipFile(ZIP_2026)

    @classmethod
    def tearDownClass(cls):
        cls.zf.close()

    def _decompile(self, name):
        raw = self.zf.read(name)
        self.assertEqual(detect_pyc_version(raw), "3.11")
        src = decompile_pyc_bytes(raw, use_p2_cmp=True)
        return src

    def test_cpb_has_def(self):
        src = self._decompile("varmain/arcsub/cpbsub/cpb.pyc")
        self.assertIn("def CPB(", src)

    def test_primitiv_has_pipe(self):
        src = self._decompile("varmain/primitiv.pyc")
        self.assertIn("def PIPE(", src)

    def test_var_basic_has_cornerbox(self):
        src = self._decompile("varmain/var_basic.pyc")
        self.assertIn("def CORNERBOX(", src)

    def test_aqa_math_has_asDegrees(self):
        src = self._decompile("aqa/math/__init__.pyc")
        self.assertIn("def asDegrees(", src)

    def test_no_magic_error(self):
        """Key regression: no longer raises ValueError on 3.11 magic."""
        raw = self.zf.read("varmain/arcsub/cpbsub/cpb.pyc")
        try:
            decompile_pyc_bytes(raw, use_p2_cmp=True)
        except ValueError as exc:
            self.fail(f"decompile_pyc_bytes raised ValueError: {exc}")


class TestGoldenSignatureMatch(unittest.TestCase):
    """P1 – same component from 2019 and 2026 zips must produce matching signatures."""

    def _sig(self, zp, name):
        """Extract def-line signature from decompiled source."""
        import re
        with zipfile.ZipFile(zp) as zf:
            raw = zf.read(name)
        src = decompile_pyc_bytes(raw, use_p2_cmp=True)
        lines = src.splitlines()
        for ln in lines:
            if ln.strip().startswith("def ") and "(s," in ln:
                # normalise default values and spaces
                return re.sub(r"\s+", " ", ln.strip())
        return None

    def _run(self, name):
        if not _have(ZIP_2019) or not _have(ZIP_2026):
            self.skipTest("One or both zips not present")
        sig27 = self._sig(ZIP_2019, name)
        sig311 = self._sig(ZIP_2026, name)
        self.assertIsNotNone(sig27, f"No def found in 2019 for {name}")
        self.assertIsNotNone(sig311, f"No def found in 2026 for {name}")
        self.assertEqual(sig27, sig311,
                         f"Signature mismatch for {name}:\n  2019: {sig27}\n  2026: {sig311}")

    def test_cpb_signature_matches(self):
        self._run("varmain/arcsub/cpbsub/cpb.pyc")

    def test_pipe_signature_matches(self):
        self._run("varmain/primitiv.pyc")


class TestVariantsZipInfo(unittest.TestCase):
    """P2 – get_variants_zip_info returns structured, non-empty info."""

    def test_returns_triple(self):
        from plant3d_manifold.runner.sandbox import get_variants_zip_info
        result = get_variants_zip_info()
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 3)
        _zpath, version, label = result
        self.assertIsInstance(label, str)
        self.assertTrue(label.startswith("variants:") or label.startswith("variants.zip:"),
                        f"Unexpected label: {label}")

    def test_version_is_supported(self):
        from plant3d_manifold.runner.sandbox import get_variants_zip_info
        _zpath, version, _label = get_variants_zip_info()
        # Will only fail if no zip at all exists
        if _zpath:
            self.assertTrue(is_supported_pyc_version(version),
                            f"Default zip has unsupported version: {version}")

    def test_find_variants_zip_prefers_supported(self):
        """_find_variants_zip must return a path with a supported bytecode version."""
        from plant3d_manifold.runner.sandbox import _find_variants_zip
        zpath = _find_variants_zip()
        if zpath is None:
            self.skipTest("No variants.zip found on this machine")
        v = detect_zip_pyc_version(zpath)
        self.assertTrue(
            is_supported_pyc_version(v),
            f"_find_variants_zip returned an unsupported zip ({v}): {zpath}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)