# -*- coding: utf-8 -*-
"""Dual-zip smoke tests: verify pyscripts work with both Py2.7 and Py3.11 variants.zip.

Each zip version gets a representative script from three directories:
  - custom_scripts
  - supports
  - system_defaults

Tests are skipped automatically when a zip is not present on the machine.
"""

import glob
import os
import sys
import unittest

# ---------------------------------------------------------------------------
# Ensure package root is importable when running this file directly
# ---------------------------------------------------------------------------
_PKG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PKG_ROOT not in sys.path:
    sys.path.insert(0, _PKG_ROOT)

# ---------------------------------------------------------------------------
# Known variants.zip paths
# ---------------------------------------------------------------------------
ZIP_27 = r"C:\AutoCAD Plant 3D 2019 Content\CPak Common\variants.zip"
ZIP_311 = r"C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip"

_SCRIPTS_ROOT = os.path.join(_PKG_ROOT, "pyscripts")


def _first(pattern, recursive=True):
    """Return the first matching script path, or None."""
    hits = sorted(glob.glob(os.path.join(_SCRIPTS_ROOT, pattern), recursive=recursive))
    return hits[0] if hits else None


def _materialize_vendor_cache():
    """原厂构件真源是 vendor_py311.zip；磁盘缓存按需物化。"""
    try:
        from plant3d_manifold.catalog.vendor_store import ensure_materialized
        return ensure_materialized()
    except Exception:
        return None


# One representative script per category
_CUSTOM_SCRIPT = _first(os.path.join("custom_scripts", "**", "*.py"))
_SUPPORT_SCRIPT = _first(os.path.join("supports", "**", "ZD_*.py"))
_materialize_vendor_cache()
_SYSDEF_SCRIPT = _first(os.path.join("system_defaults", "**", "*.py"))


# ---------------------------------------------------------------------------
# Helper: reset the sandbox global singleton so a different zip can be used
# ---------------------------------------------------------------------------
def _reset_sandbox(zip_path: str) -> None:
    """Point the sandbox at *zip_path* and clear all cached state."""
    import plant3d_manifold.runner.sandbox as _sb

    # Remove the old importer from the import machinery
    if _sb._VARIANTS_IMPORTER is not None:
        try:
            sys.meta_path.remove(_sb._VARIANTS_IMPORTER)
        except ValueError:
            pass

    _sb._VARIANTS_IMPORTER = None
    _sb._MOCK_ENV_INITIALIZED = False

    # Purge varmain.* and aqa.* from sys.modules so they reload from new zip
    for key in list(sys.modules):
        if (
            key == "varmain"
            or key.startswith("varmain.")
            or key == "aqa"
            or key.startswith("aqa.")
        ):
            del sys.modules[key]

    os.environ["PLANT3D_VARIANTS_ZIP"] = zip_path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _run(script_path: str):
    """Run *script_path* and return (entry_name, shape_count)."""
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    _s, entry_name, shapes = run_script_in_sandbox(script_path)
    return entry_name, len(shapes)


def _skip_if_absent(zip_path: str, label: str):
    """Return a skip decorator when *zip_path* is not on disk."""
    if not os.path.isfile(zip_path):
        return unittest.skip(f"{label} zip not found: {zip_path}")
    return lambda f: f  # no-op decorator


# ---------------------------------------------------------------------------
# Test class
# ---------------------------------------------------------------------------
class TestDualZipSmoke(unittest.TestCase):
    """Smoke-test that core pyscripts produce geometry with each variants.zip."""

    # ------------------------------------------------------------------
    # Python 2.7 zip (Plant 3D 2019)
    # ------------------------------------------------------------------

    @_skip_if_absent(ZIP_27, "Py2.7")
    def test_py27_custom_script(self):
        if _CUSTOM_SCRIPT is None:
            self.skipTest("No custom_scripts found")
        _reset_sandbox(ZIP_27)
        _name, count = _run(_CUSTOM_SCRIPT)
        self.assertGreater(count, 0, f"Py2.7 zip: {_name} produced no shapes")

    @_skip_if_absent(ZIP_27, "Py2.7")
    def test_py27_support_script(self):
        if _SUPPORT_SCRIPT is None:
            self.skipTest("No supports scripts found")
        _reset_sandbox(ZIP_27)
        _name, count = _run(_SUPPORT_SCRIPT)
        self.assertGreater(count, 0, f"Py2.7 zip: {_name} produced no shapes")

    @_skip_if_absent(ZIP_27, "Py2.7")
    def test_py27_system_default_script(self):
        if _SYSDEF_SCRIPT is None:
            self.skipTest("No system_defaults scripts found")
        _reset_sandbox(ZIP_27)
        _name, count = _run(_SYSDEF_SCRIPT)
        self.assertGreater(count, 0, f"Py2.7 zip: {_name} produced no shapes")

    # ------------------------------------------------------------------
    # Python 3.11 zip (Plant 3D 2026)
    # ------------------------------------------------------------------

    @_skip_if_absent(ZIP_311, "Py3.11")
    def test_py311_custom_script(self):
        if _CUSTOM_SCRIPT is None:
            self.skipTest("No custom_scripts found")
        _reset_sandbox(ZIP_311)
        _name, count = _run(_CUSTOM_SCRIPT)
        self.assertGreater(count, 0, f"Py3.11 zip: {_name} produced no shapes")

    @_skip_if_absent(ZIP_311, "Py3.11")
    def test_py311_support_script(self):
        if _SUPPORT_SCRIPT is None:
            self.skipTest("No supports scripts found")
        _reset_sandbox(ZIP_311)
        _name, count = _run(_SUPPORT_SCRIPT)
        self.assertGreater(count, 0, f"Py3.11 zip: {_name} produced no shapes")

    @_skip_if_absent(ZIP_311, "Py3.11")
    def test_py311_system_default_script(self):
        if _SYSDEF_SCRIPT is None:
            self.skipTest("No system_defaults scripts found")
        _reset_sandbox(ZIP_311)
        _name, count = _run(_SYSDEF_SCRIPT)
        self.assertGreater(count, 0, f"Py3.11 zip: {_name} produced no shapes")

    # ------------------------------------------------------------------
    # Introspection: get_variants_zip_info reports correct version
    # ------------------------------------------------------------------

    @_skip_if_absent(ZIP_27, "Py2.7")
    def test_py27_zip_info_version(self):
        _reset_sandbox(ZIP_27)
        from plant3d_manifold.runner.sandbox import get_variants_zip_info
        _path, ver, _label = get_variants_zip_info()
        self.assertEqual(ver, "2.7", f"Expected version '2.7', got '{ver}'")

    @_skip_if_absent(ZIP_311, "Py3.11")
    def test_py311_zip_info_version(self):
        _reset_sandbox(ZIP_311)
        from plant3d_manifold.runner.sandbox import get_variants_zip_info
        _path, ver, _label = get_variants_zip_info()
        self.assertEqual(ver, "3.11", f"Expected version '3.11', got '{ver}'")


if __name__ == "__main__":
    unittest.main(verbosity=2)
