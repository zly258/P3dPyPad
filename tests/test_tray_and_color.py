from pathlib import Path

import numpy as np
import pytest

from plant3d_manifold.core.backend import Viewer3d
from plant3d_manifold.core.session import ManifoldSession
from plant3d_manifold.runner.sandbox import execute_script_source, run_script_in_sandbox


def test_colored_assembly_reaches_viewport():
    program = """from varmain.primitiv import *
from varmain.custom import *
@activate(Group="Valve", Ports="2")
def DEMO(s, **kw):
    BOX(s, L=10, W=10, H=10).setColor(1)
    BOX(s, L=10, W=10, H=10).translate((10,0,0)).setColor(5)
"""
    env, name = execute_script_source(program, filename_hint="DEMO")
    session = ManifoldSession()
    env[name](session)
    display = Viewer3d()
    display.SetSize(200, 200)
    display.DisplayShape(session.get_final_shapes())
    display.FitAll()
    pixels = np.asarray(display._render_image((255,)*3, (255,)*3))
    assert ((pixels[..., 0] > 50) & (pixels[..., 2] == 0)).any()
    assert ((pixels[..., 2] > 50) & (pixels[..., 0] == 0)).any()


@pytest.mark.parametrize("suffix,side", [("", 1), ("_R", -1)])
def test_tray_turn_ports_and_open_top(suffix, side):
    path = Path(__file__).resolve().parents[1] / "pyscripts/custom_scripts/09_cable_tray" / ("CT_ELBOW_H90" + suffix + ".py")
    session, _, shapes = run_script_in_sandbox(str(path), dict(L=450, B=200, H=100, F=1.5, LJ=60, T=0))
    vertices, _ = shapes[0].to_mesh_arrays()
    for port, axis in zip(session.ports, ((1, 0, 0), (0, side, 0)), strict=True):
        normal = np.array(axis)
        np.testing.assert_allclose(port["point"], 350 * normal)
        np.testing.assert_allclose(port["dir"], normal)
        section = vertices[np.isclose(vertices @ normal, 350)]
        assert np.isclose(np.ptp(section[:, 2]), 100)
        assert np.isclose(np.ptp(section[:, 0] if axis[1] else section[:, 1]), 200)
        assert np.isclose(section[:, 2], -48.5).any()
        assert not np.isclose(section[:, 2], 48.5).any()
