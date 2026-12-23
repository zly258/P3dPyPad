# -*- coding: utf-8 -*-
"""轴测标注门控：脚本只要注册了线性尺寸，就必须出标注图。"""

import os
import sys
import unittest

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

from plant3d_manifold.catalog.model import _script_declares_dimensions, needs_dimension_annotation


class TestScriptDeclaresDimensions(unittest.TestCase):

    def test_detects_set_linear_dimension(self):
        code = "def build(s):\n    s.setLinearDimension('H_TOTAL', 0, 0, 0, 10)\n"
        self.assertTrue(_script_declares_dimensions(code))

    def test_ignores_commented_out_call(self):
        code = "def build(s):\n    # s.setLinearDimension('H_TOTAL', 0, 0, 0, 10)\n"
        self.assertFalse(_script_declares_dimensions(code))

    def test_ignores_trailing_comment_mention(self):
        code = "def build(s):\n    h = 10  # 不用 setLinearDimension\n"
        self.assertFalse(_script_declares_dimensions(code))

    def test_empty_source(self):
        self.assertFalse(_script_declares_dimensions(""))
        self.assertFalse(_script_declares_dimensions(None))


class TestNeedsDimensionAnnotation(unittest.TestCase):

    def test_valve_with_dimensions_is_annotated(self):
        """阀门/法兰/仪表不在 support/equipment 域，但脚本自己写了尺寸就必须标注。"""
        job = {"has_dimensions": True, "domain": "piping", "group": "Valve"}
        self.assertTrue(needs_dimension_annotation(job))

    def test_valve_without_dimensions_is_not_annotated(self):
        job = {"has_dimensions": False, "domain": "piping", "group": "Valve"}
        self.assertFalse(needs_dimension_annotation(job))

    def test_support_domain_still_falls_back(self):
        job = {"has_dimensions": False, "domain": "support", "group": "Support"}
        self.assertTrue(needs_dimension_annotation(job))

    def test_equipment_group_still_falls_back(self):
        job = {"has_dimensions": False, "domain": "", "group": "Equipment"}
        self.assertTrue(needs_dimension_annotation(job))

    def test_empty_job(self):
        self.assertFalse(needs_dimension_annotation({}))
        self.assertFalse(needs_dimension_annotation(None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
