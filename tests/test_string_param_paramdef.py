# -*- coding: utf-8 -*-
"""回归测试：@param(ID=STRING) 不得写进 ContentGeometryParamDefinition。

背景（v1.6.5 用户反馈）：7 个自建阀门脚本中 6 个带 @param(ID=STRING)，发布时
_build_size 把它写成了未加引号的 `ID=BUTTERFLY_VALVE_HANDLE`。Plant 3D 的
ContentGeometryParamDefinition 只接受数值/布尔/枚举（原厂 76,540 条全为数值，
带 STRING 参数的 CPBD 脚本也不把 ID 写进去），Spec Editor 读到这种串就会
“零件特性/尺寸特性全空 + 点击该族崩溃”。只有没写 ID 参数的气动隔膜阀正常。
"""

import os
import tempfile
import unittest

from plant3d_manifold.catalog.model import inspect_script

_SCRIPT = '''# -*- coding: utf-8 -*-
from varmain.primitiv import *
from varmain.custom import *


@activate(Group="Valve", FirstPortEndtypes="FL", Ports="2", LengthUnit="mm",
          TooltipShort=u"测试阀", TooltipLong=u"测试阀")
@group("MainDimensions", TooltipLong=u"主尺寸")
@param(DN=INT, TooltipShort=u"公称通径", TooltipLong=u"公称通径", Ask4Dist=False)
@param(L=LENGTH, TooltipShort=u"结构长度", TooltipLong=u"结构长度", Ask4Dist=True)
@param(ID=STRING, TooltipShort=u"部件编号", TooltipLong=u"部件编号")
def TEST_VALVE(s, DN=50, L=100.0, ID=u"TEST_VALVE", **kw):
    return None
'''

_CSV = "预设名,DN,L,ID\nT1,50,100,TEST_VALVE\nT2,80,120,TEST_VALVE\n"


class TestStringParamNotInParamDefinition(unittest.TestCase):

    def _inspect(self):
        tmp = tempfile.mkdtemp(prefix="p3d_string_param_")
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        py = os.path.join(tmp, "TEST_VALVE.py")
        with open(py, "w", encoding="utf-8") as fh:
            fh.write(_SCRIPT)
        with open(os.path.join(tmp, "TEST_VALVE.csv"), "w", encoding="utf-8") as fh:
            fh.write(_CSV)
        return inspect_script(py)

    def test_string_param_kept_out_of_content_geometry_param_definition(self):
        job = self._inspect()
        self.assertIsNone(job["skip_reason"])
        self.assertEqual(len(job["sizes"]), 2)
        for size in job["sizes"]:
            self.assertNotIn("ID=", size["param_def"])
            self.assertNotIn("TEST_VALVE", size["param_def"])
            self.assertIn("DN=", size["param_def"])
            self.assertIn("L=", size["param_def"])
        # 其它数值参数照常写入
        self.assertEqual(job["sizes"][0]["param_def"], "DN=50,L=100")

    def test_string_param_still_available_in_call_values(self):
        """脚本仍按默认 ID 调用；只是不进入 Plant 3D 的参数串。"""
        job = self._inspect()
        self.assertEqual(job["sizes"][0]["call"]["ID"], "TEST_VALVE")
        self.assertEqual(job["sizes"][0]["call"]["L"], 100.0)


if __name__ == "__main__":
    unittest.main()
