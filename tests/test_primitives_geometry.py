# -*- coding: utf-8 -*-
"""体素几何回归：CYLINDER 椭圆重载必须与 Plant 3D 语义一致。

背景：旧实现用 gp_GTrsf 对单位圆柱做非等比缩放构建"椭圆圆柱"，
在 pythonocc 下矩阵语义不一致，把 X/Y 两个方向同时放大（法兰 220 变成 381），
导致 OCC 预览与真机尺寸对不上。此用例锁定 X 半轴=R1、Y 半轴=R2、高=H。
"""

import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

def _bbox(shape):
    from plant3d_occ.core.geometry_backend import is_manifold_shape
    if is_manifold_shape(shape):
        return [round(float(v), 4) for v in shape.bounding_box()]
    from OCC.Core.Bnd import Bnd_Box
    from OCC.Core.BRepBndLib import brepbndlib
    box = Bnd_Box()
    box.SetGap(0.0)
    brepbndlib.Add(shape, box)
    return [round(v, 4) for v in box.Get()]


class TestEllipticalCylinder(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from plant3d_occ.runner.sandbox import build_mock_environment

        build_mock_environment()

    def _build(self, **kwargs):
        from plant3d_occ.core.session import OccSession
        from plant3d_occ.primitives.native import CYLINDER

        session = OccSession()
        body = CYLINDER(session, **kwargs)
        return body.shape

    def test_ellipse_axes_follow_r1_r2(self):
        shape = self._build(R1=60.0, R2=110.0, H=22.0)
        box = _bbox(shape)
        self.assertAlmostEqual(box[0], -60.0, places=2)
        self.assertAlmostEqual(box[3], 60.0, places=2)
        self.assertAlmostEqual(box[1], -110.0, places=2)
        self.assertAlmostEqual(box[4], 110.0, places=2)
        self.assertAlmostEqual(box[2], 0.0, places=2)
        self.assertAlmostEqual(box[5], 22.0, places=2)

    def test_ellipse_axes_swap_when_r1_smaller(self):
        shape = self._build(R1=40.0, R2=90.0, H=10.0)
        box = _bbox(shape)
        self.assertAlmostEqual(box[3] - box[0], 80.0, places=2)
        self.assertAlmostEqual(box[4] - box[1], 180.0, places=2)
        self.assertAlmostEqual(box[5] - box[2], 10.0, places=2)

    def test_circular_cylinder_unchanged(self):
        shape = self._build(R=50.0, H=30.0)
        box = _bbox(shape)
        self.assertAlmostEqual(box[3] - box[0], 100.0, places=2)
        self.assertAlmostEqual(box[4] - box[1], 100.0, places=2)
        self.assertAlmostEqual(box[5] - box[2], 30.0, places=2)


if __name__ == "__main__":
    unittest.main()
