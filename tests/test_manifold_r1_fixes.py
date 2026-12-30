# -*- coding: utf-8 -*-
"""Regression tests for Manifold-vs-Plant3D alignment, PYPAD DEV_PROXY, and GUI workbench."""

import ast
import os
import sys
from pathlib import Path
from unittest import mock

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

_ACTIVATE_HDR = (
    "from aqa.math import *\n"
    "from varmain.primitiv import *\n"
    "from varmain.custom import *\n"
    '@activate(Group="Cap", TooltipShort="Test", TooltipLong="Test", LengthUnit="mm", Ports="1")\n'
    '@group("MainDimensions")\n'
)


def test_sandbox_primitiv_vs_var_basic_split(tmp_path):
    """varmain.primitiv exports only the 15 official native primitives; SPHERE requires var_basic."""
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    script_primitiv_only = tmp_path / "TEST_SPHERE_FAIL.py"
    script_primitiv_only.write_text(
        "from varmain.primitiv import *\n"
        "def TEST_SPHERE_FAIL(s, **kw):\n"
        "    SPHERE(s, R=10.0)\n",
        encoding="utf-8",
    )
    with pytest.raises(NameError, match="SPHERE"):
        run_script_in_sandbox(str(script_primitiv_only))

    script_with_var_basic = tmp_path / "TEST_SPHERE_OK.py"
    script_with_var_basic.write_text(
        "from varmain.primitiv import *\n"
        "from varmain.var_basic import *\n"
        "def TEST_SPHERE_OK(s, **kw):\n"
        "    SPHERE(s, R=10.0)\n",
        encoding="utf-8",
    )
    _session, _entry, shapes = run_script_in_sandbox(str(script_with_var_basic))
    assert len(shapes) == 1


def test_validate_catches_acis_risks_and_non_iterable_point3d(tmp_path):
    """validate_script catches invalid CYLINDER radii, warns on thin hollow CYLINDER, and flags tuple(pointAt)."""
    from plant3d_manifold.catalog.validate import validate_script

    bad_neg = tmp_path / "BAD_NEG_R.py"
    bad_neg.write_text(
        _ACTIVATE_HDR
        + "def BAD_NEG_R(s, **kw):\n"
        + "    CYLINDER(s, R=-1.0, H=10.0, O=0.0)\n"
        + "    s.setPoint((0, 0, 0), (0, 0, -1))\n",
        encoding="utf-8",
    )
    rep_neg = validate_script(str(bad_neg))
    assert not rep_neg["ok"]
    assert any("R<=0" in i or "H<=0" in i or "CYLINDER" in i for i in rep_neg["issues"])

    bad_bore = tmp_path / "BAD_BORE.py"
    bad_bore.write_text(
        _ACTIVATE_HDR
        + "def BAD_BORE(s, **kw):\n"
        + "    CYLINDER(s, R=10.0, H=10.0, O=10.0)\n"
        + "    s.setPoint((0, 0, 0), (0, 0, -1))\n",
        encoding="utf-8",
    )
    rep_bore = validate_script(str(bad_bore))
    assert not rep_bore["ok"]
    assert any("O>=R" in i or "内孔" in i or "CYLINDER" in i for i in rep_bore["issues"])

    thin_hollow = tmp_path / "THIN_HOLLOW.py"
    thin_hollow.write_text(
        _ACTIVATE_HDR
        + "def THIN_HOLLOW(s, **kw):\n"
        + "    CYLINDER(s, R=20.0, H=2.5, O=10.0)\n"
        + "    s.setPoint((0, 0, 0), (0, 0, -1))\n",
        encoding="utf-8",
    )
    rep_thin = validate_script(str(thin_hollow))
    assert any("极薄空心" in w or "subtractFrom" in w for w in rep_thin["warnings"])

    bad_tuple = tmp_path / "BAD_TUPLE_PT.py"
    bad_tuple.write_text(
        _ACTIVATE_HDR
        + "def BAD_TUPLE_PT(s, **kw):\n"
        + "    o = ARC3D(s, D=20.0, R=50.0, A=90.0)\n"
        + "    p0 = tuple(o.pointAt(0))\n"
        + "    s.setPoint(p0, (-1, 0, 0))\n",
        encoding="utf-8",
    )
    rep_tuple = validate_script(str(bad_tuple))
    assert not rep_tuple["ok"]
    assert any("pointAt" in i or "Point3d" in i for i in rep_tuple["issues"])


@pytest.mark.parametrize(
    "rel_path,expected_dims",
    [
        ("pyscripts/custom_scripts/03_valves/YOULI_VALVE_BALL_Q61F_16S.py", None),
        ("pyscripts/custom_scripts/13_GF_Hershey/GF_StubEnd_BackingFlange.py", None),
        ("pyscripts/custom_scripts/02_pipe_fittings/ELBOW_REDUCING_GBT12459.py", (100.19, 106.15, 60.3)),
        ("pyscripts/supports/hgt_21629/f_trunnions/HG_F19.py", (232.43, 138.38, 266.09)),
        ("pyscripts/custom_scripts/04_instruments/INST_FLAME_DETECTOR.py", (182.0, 280.61, 216.95)),
        ("pyscripts/custom_scripts/02_pipe_fittings/YOULI_ELBOW_45_SW_GB.py", (48.46, 52.42, 26.0)),
        ("pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.py", (170.5, 112.11, 94.04)),
    ],
)
def test_fixed_scripts_validate_and_match_dimensions(rel_path, expected_dims):
    """All 7 fixed scripts validate cleanly and preserve exact physical dimensions."""
    from plant3d_manifold.catalog.validate import validate_script

    script_path = REPO_ROOT / rel_path
    if not script_path.exists():
        pytest.skip(f"Script not present in checkout: {rel_path}")

    rep = validate_script(str(script_path))
    assert rep["ok"], f"{rel_path} validation failed: {rep['issues']}"
    assert rep["solids"] >= 1
    assert rep["ports"] >= 1

    if expected_dims is not None:
        bbox = rep["bbox"]
        assert bbox is not None
        dims = (bbox[3] - bbox[0], bbox[4] - bbox[1], bbox[5] - bbox[2])
        for got, want in zip(dims, expected_dims):
            assert abs(got - want) <= 1.0, f"{rel_path} dims {dims} != {expected_dims}"


def test_gf_stubend_small_union_row_validates():
    """GF_StubEnd_BackingFlange handles small DN where DF == D without ACIS failure."""
    from plant3d_manifold.catalog.validate import validate_script

    script_path = REPO_ROOT / "pyscripts/custom_scripts/13_GF_Hershey/GF_StubEnd_BackingFlange.py"
    if not script_path.exists():
        pytest.skip("GF_StubEnd_BackingFlange.py not present")

    rep = validate_script(
        str(script_path),
        params={"D": 16.0, "DF": 16.0, "PCD": 12.8, "DB": 15.0},
    )
    assert rep["ok"], f"Small-row validation failed: {rep['issues']}"
    assert not any("极薄空心" in w for w in rep["warnings"])


def test_csharp_dev_proxy_deploy_registry_self_heal_and_docs():
    """Verify DEV_PROXY resource, deploy-before-register, snapshot-before-copy, self-heal, and FAQ 2.6."""
    proxy_py = REPO_ROOT / "src/P3dPyPad/Resources/DEV_PROXY.py"
    assert proxy_py.exists()
    ast.parse(proxy_py.read_text(encoding="utf-8"))

    deploy_cs = (REPO_ROOT / "src/P3dPyPad/Core/OneClickDeployService.cs").read_text(encoding="utf-8")
    assert "ScriptRunner.DeployProxyScript" in deploy_cs
    assert deploy_cs.index("ScriptRunner.DeployProxyScript") < deploy_cs.index('"PLANTREGISTERCUSTOMSCRIPTS"')

    runner_cs = (REPO_ROOT / "src/P3dPyPad/Core/ScriptRunner.cs").read_text(encoding="utf-8")
    try_deploy_block = runner_cs[runner_cs.index("TryDeployProxyScript("):]
    assert try_deploy_block.index("snapshot.PrepareFileWrite(targetProxyPath)") < try_deploy_block.index("File.Copy(c, targetProxyPath, true)")
    assert try_deploy_block.index("snapshot.PrepareOwnedFileWrite(targetProxyPath)") < try_deploy_block.index("File.Copy(c, targetProxyPath, true)")
    assert "mapState == ShellMapState.Written" in runner_cs
    assert 'doc.Editor.Command("PLANTREGISTERCUSTOMSCRIPTS")' in runner_cs

    reg_cs = (REPO_ROOT / "src/P3dPyPad/Core/CustomScriptRegistry.cs").read_text(encoding="utf-8")
    assert "DEV_PROXY_MISSING" in reg_cs
    assert "DEV_PROXY_UNREGISTERED" in reg_cs
    assert 'map["DEV_PROXY"] = "DEV_PROXY"' in reg_cs
    assert "rep.DevProxyUnregistered" in reg_cs

    manual_md = (REPO_ROOT / "docs/工程师使用手册.md").read_text(encoding="utf-8")
    assert "2.6" in manual_md
    assert "DEV_PROXY" in manual_md
    assert "PYROLLBACK" in manual_md


def test_gui_packaging_numba_cache_and_early_warmup(tmp_path, monkeypatch):
    """Verify numba/llvmlite packaging, writable NUMBA_CACHE_DIR, and early GUI warmup."""
    import importlib.util

    build_py_path = REPO_ROOT / "installer/build_pad_exe.py"
    build_py = build_py_path.read_text(encoding="utf-8")
    assert '"numba"' in build_py and '"llvmlite"' in build_py

    # Generate spec in tmp_path instead of reading gitignored installer/P3dPyPad.spec
    mod_spec = importlib.util.spec_from_file_location("build_pad_exe_test", str(build_py_path))
    build_mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(build_mod)
    tmp_spec = tmp_path / "P3dPyPad.spec"
    build_mod.generate_spec_file(str(REPO_ROOT), str(tmp_spec), "")
    spec_text = tmp_spec.read_text(encoding="utf-8")
    hidden_line = next(line for line in spec_text.splitlines() if "hiddenimports=" in line)
    excludes_line = next(line for line in spec_text.splitlines() if "excludes=" in line)
    assert "'numba'" in hidden_line and "'llvmlite'" in hidden_line
    assert "'numba'" not in excludes_line and "'llvmlite'" not in excludes_line

    main_py = (REPO_ROOT / "plant3d_manifold/main.py").read_text(encoding="utf-8")
    gui_main_block = main_py[main_py.index("def main():"):]
    assert "warmup_rasterizer_async()" in gui_main_block

    from plant3d_manifold.core.backend import _resolve_numba_cache

    monkeypatch.delenv("NUMBA_CACHE_DIR", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    with mock.patch.object(sys, "frozen", True, create=True):
        assert _resolve_numba_cache() is True
        cache_dir = os.environ.get("NUMBA_CACHE_DIR", "")
        assert "P3dPyPad" in cache_dir and "numba_cache" in cache_dir
        assert Path(cache_dir).is_dir()


def test_fallback_viewer_budget_aspect_ratio_and_xyz_triad():
    """Verify <=360px fast/warming budget, aspect-ratio preservation, and XYZ triad paint."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6 import QtGui, QtWidgets
    from plant3d_manifold.gui import fallback_viewer as fv

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    # Aspect ratio preserved on wide and tall viewports
    w1, h1 = fv.FallbackQtViewer3d._fit_render_size(1200, 600, 360, 360, dpr=1.0)
    assert max(w1, h1) <= 360
    assert abs((w1 / h1) - 2.0) < 0.02

    w2, h2 = fv.FallbackQtViewer3d._fit_render_size(600, 1200, 360, 360, dpr=1.0)
    assert max(w2, h2) <= 360
    assert abs((w2 / h2) - 0.5) < 0.02

    # Interactive fast frame while warming (state=None) or no-numba (state=False) stays <=360px even at dpr=2.0
    widget = fv.FallbackQtViewer3d()
    widget.resize(1200, 800)
    widget.InitDriver()
    assert widget._viewer is not None

    with mock.patch.object(widget, "devicePixelRatioF", return_value=2.0):
        for state in (None, False):
            with mock.patch.object(fv, "_raster_state", return_value=state):
                widget._fast_pending = True
                widget._render_now()
                assert widget.wait_for_render(3000) is True
                assert widget._fast_frame is True
                assert widget._pixmap is not None
                assert max(widget._pixmap.width(), widget._pixmap.height()) <= 360

    # Paint bottom-left XYZ triad in both iso view and foreshortened view (no exceptions, non-empty image)
    for basis in (
        ((0.7, -0.7, 0.0), (0.4, 0.4, 0.8), (0.57, 0.57, -0.57)),
        ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    ):
        with mock.patch.object(widget._viewer, "get_projection_basis", return_value=basis):
            img = QtGui.QImage(400, 300, QtGui.QImage.Format_RGB888)
            img.fill(QtGui.QColor(255, 255, 255))
            widget.resize(400, 300)
            widget.render(img)
            assert not img.isNull()

    widget.close()
    app.processEvents()
