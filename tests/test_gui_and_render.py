# -*- coding: utf-8 -*-
"""Manifold 桌面窗口与渲染管线测试。

覆盖：窗口两种打开方式、视口初始化时序、发布对话框、网格化、
离线渲染、visual_check 命令行入口。
需要一个可用的桌面会话（也可使用 Qt offscreen 平台）；没有就跳过。
"""

import glob
import os
import textwrap
import sys
import tempfile
import unittest

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

try:
    from PySide6 import QtWidgets, QtCore
    HAS_PYSIDE6 = True
except ImportError:
    QtWidgets = None
    QtCore = None
    HAS_PYSIDE6 = False

_tests_dir = os.path.dirname(os.path.abspath(__file__))
if _tests_dir not in sys.path:
    sys.path.insert(0, _tests_dir)

import script_fixtures

SCRIPTS_ROOT = script_fixtures.SCRIPTS_ROOT
HG_SCRIPTS = script_fixtures.hg_scripts()
SAMPLE_SCRIPT = script_fixtures.first_renderable_script()


def _app():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication([])
    return app


def _pump(app):
    app.processEvents()
    QtCore.QCoreApplication.processEvents()


class TestAppWindow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not HAS_PYSIDE6:
            raise unittest.SkipTest("PySide6 未安装，跳过桌面窗口用例")
        cls.app = _app()

    def _window(self, default_path=None):
        from plant3d_manifold.gui.app_window import Plant3dPadAppWindow
        win = Plant3dPadAppWindow(default_path=default_path)
        self.addCleanup(self._dispose, win)
        return win

    def _dispose(self, win):
        try:
            win.close()
            win.deleteLater()
        finally:
            _pump(self.app)

    def test_construction_does_not_create_viewport(self):
        """构造阶段视口必须是 None：此时 Qt 还没布局，按占位尺寸建 GL 视口会错。

        目录模式不再自动打开任何脚本，构造阶段更不能建视口——渲染推迟到 showEvent。
        """
        win = self._window()
        self.assertIsNone(win.display, "构造阶段不应创建 OCCT 视口")
        self.assertFalse(win._viewport_synced, "未上屏不应标记为已同步")
        self.assertIsNotNone(win.viewer_widget)

    def test_show_event_initializes_viewport(self):
        win = self._window()
        win.show()
        _pump(self.app)
        self.assertTrue(win._viewport_synced, "showEvent 应把视口标记为已同步")
        self.assertGreater(win.viewer_widget.width(), 100,
                           "控件不应仍是占位宽度")

    def test_interactive_render_size_keeps_widget_aspect(self):
        """拖拽快帧/全质量帧都只能等比缩放，否则旋转时模型会被拉伸变形。"""
        from plant3d_manifold.gui.fallback_viewer import FallbackQtViewer3d

        cases = [
            (1100, 800, 900, 700, 1.0),
            (800, 1000, 900, 700, 1.0),
            (1400, 900, 1200, 1000, 1.0),
            (1100, 800, 1200, 1000, 1.5),
        ]
        for width, height, max_w, max_h, dpr in cases:
            render_w, render_h = FallbackQtViewer3d._fit_render_size(
                width, height, max_w, max_h, dpr)
            self.assertLessEqual(render_w, int(max_w * dpr) + 1)
            self.assertLessEqual(render_h, int(max_h * dpr) + 1)
            self.assertAlmostEqual(
                render_w / float(render_h), width / float(height), delta=0.02,
                msg="render buffer aspect must match the widget aspect")

    def test_switch_mode(self):
        win = self._window()
        win.show()
        _pump(self.app)
        win._switch_mode(0)
        _pump(self.app)
        self.assertEqual(win.main_tabs.currentIndex(), 0, "单个测试模式应切换到第 0 个 Tab")
        self.assertFalse(win.file_tree.isVisible(), "单个测试模式应隐藏左侧目录树")
        self.assertTrue(win.btn_mode_single.isChecked())
        win._switch_mode(1)
        _pump(self.app)
        self.assertEqual(win.main_tabs.currentIndex(), 1, "批量测试模式应切换到第 1 个 Tab")
        self.assertTrue(win.file_tree.isVisible(), "批量测试模式应显示左侧目录树")
        self.assertTrue(win.btn_mode_batch.isChecked())
        # 直接点击顶层 Tab 切换也应同步布局
        win.main_tabs.setCurrentIndex(0)
        _pump(self.app)
        self.assertFalse(win.file_tree.isVisible(), "切回单个测试 Tab 应隐藏左侧目录树")

    def test_batch_images_preserves_relative_subdirs(self):
        """批量生成四档图应按原相对路径保留子目录，并输出规范 _640/_200/_64/_32 PNG。"""
        import shutil

        src_root = tempfile.mkdtemp(prefix="p3d_batch_img_src_")
        out_root = tempfile.mkdtemp(prefix="p3d_batch_img_out_")
        self.addCleanup(shutil.rmtree, src_root, ignore_errors=True)
        self.addCleanup(shutil.rmtree, out_root, ignore_errors=True)

        sub_dir = os.path.join(src_root, "01_flanges")
        os.makedirs(sub_dir, exist_ok=True)
        part_py = os.path.join(sub_dir, "SAMPLE_BOX.py")
        with open(part_py, "w", encoding="utf-8") as fp:
            fp.write(
                "# -*- coding: utf-8 -*-\n"
                "from varmain.primitiv import *\n"
                "from varmain.custom import *\n"
                "@activate(Group='Support', TooltipShort=u'示例方块', Ports='1')\n"
                "@param(D=LENGTH, TooltipShort=u'边长')\n"
                "def SAMPLE_BOX(s, D=50.0, **kw):\n"
                "    BOX(s, L=D, W=D, H=D)\n"
                "    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n"
            )

        win = self._window(src_root)
        win.show()
        _pump(self.app)
        self.assertEqual(win.main_tabs.currentIndex(), 1, "传入目录应自动进入批量测试 Tab")

        win.start_batch_images(out_dir=out_root)
        self.assertTrue(win._wait_for_batch_idle(60000), "批量生成四档图应在超时前完成")
        self.assertEqual(win.file_tree.get_script_test_result(part_py)[0], "pass")

        expected_dir = os.path.join(out_root, "01_flanges")
        for sz in (640, 200, 64, 32):
            img_path = os.path.join(expected_dir, f"SAMPLE_BOX_{sz}.png")
            self.assertTrue(os.path.isfile(img_path), f"缺少规范图片: {img_path}")
            self.assertGreater(os.path.getsize(img_path), 100, f"图片文件过小: {img_path}")

    def test_single_mode_parses_params_with_helper_functions(self):
        """粘贴包含辅助函数的脚本时，应准确解析 @activate 主函数的 @param 与默认值。"""
        win = self._window()
        win._switch_mode(0)
        code = textwrap.dedent(
            """\
            # -*- coding: utf-8 -*-
            from varmain.primitiv import *
            from varmain.custom import *

            def _helper(s, x, y):
                return BOX(s, L=x, W=y, H=10.0)

            @activate(Group="Support", TooltipShort=u"测试管夹", Ports="1")
            @param(D=LENGTH, TooltipShort=u"管道外径")
            @param(B=LENGTH, TooltipShort=u"宽度")
            @param(d=STRING, TooltipShort=u"螺栓规格")
            def SAMPLE_CLAMP(s, D=17.0, B=30.0, d=u"M12", **kw):
                _helper(s, D, B)
                s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
            """
        )
        win.code_editor.setPlainText(code)
        win._on_parse_params()
        vals = win.property_grid.get_values()
        self.assertEqual(vals.get("D"), "17.0")
        self.assertEqual(vals.get("B"), "30.0")
        self.assertEqual(vals.get("d"), "M12")

    def test_batch_mode_runs_all_scripts_and_marks_results(self):
        """批量测试模式应能扫描目录、一键测试全部脚本并区分通过/失败状态。"""
        import shutil

        tmp = tempfile.mkdtemp(prefix="p3d_batch_gui_")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        ok_py = os.path.join(tmp, "OK_PART.py")
        bad_py = os.path.join(tmp, "BAD_CLONE.py")
        with open(ok_py, "w", encoding="utf-8") as fp:
            fp.write(
                "# -*- coding: utf-8 -*-\n"
                "from varmain.primitiv import *\n"
                "from varmain.custom import *\n"
                "@activate(Group='Support', TooltipShort=u'正常构件', Ports='1')\n"
                "@param(D=LENGTH, TooltipShort=u'外径')\n"
                "def OK_PART(s, D=50.0, **kw):\n"
                "    BOX(s, L=D, W=D, H=D)\n"
                "    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n"
            )
        with open(bad_py, "w", encoding="utf-8") as fp:
            fp.write(
                "# -*- coding: utf-8 -*-\n"
                "from varmain.primitiv import *\n"
                "from varmain.custom import *\n"
                "@activate(Group='Support', TooltipShort=u'错误构件', Ports='1')\n"
                "def BAD_CLONE(s, **kw):\n"
                "    a = BOX(s, L=20.0, W=20.0, H=20.0)\n"
                "    b = a.clone().rotateZ(60.0)\n"
                "    a.uniteWith(b); b.erase()\n"
                "    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n"
            )

        win = self._window(tmp)
        win.show()
        _pump(self.app)
        self.assertTrue(win.file_tree.isVisible(), "传入目录应自动进入批量测试模式")
        self.assertEqual(len(win.file_tree.iter_script_paths(visible_only=True)), 2)

        win.start_batch_test()
        self.assertTrue(win._wait_for_batch_idle(15000), "批量测试应在超时前完成")
        self.assertEqual(win.file_tree.get_script_test_result(ok_py)[0], "pass")
        self.assertEqual(win.file_tree.get_script_test_result(bad_py)[0], "fail")

        win.file_tree.chk_only_failed.setChecked(True)
        _pump(self.app)
        self.assertEqual(win.file_tree.iter_script_paths(visible_only=True), [bad_py])

    def test_opens_on_directory(self):
        """目录浏览模式：main.py 的默认入口就是传一个目录。"""
        win = self._window(SCRIPTS_ROOT)
        win.show()
        _pump(self.app)
        self.assertGreater(win.file_tree.tree.topLevelItemCount(), 0,
                           "目录模式下文件树应有条目")
        self.assertIsNone(win._current_script_path,
                          "目录模式默认不应自动打开任何脚本")
        self.assertIsNone(win.file_tree.tree.currentItem(),
                          "目录模式默认不应选中任何脚本")
        self.assertEqual(win.code_editor.toPlainText().strip(), "",
                         "目录模式默认编辑器应为空白，便于直接粘贴测试")

    def test_new_blank_clears_editor_and_path(self):
        win = self._window()
        win.code_editor.setPlainText("# 临时粘贴的测试代码\n")
        win._current_script_path = "dummy_script.py"

        original = QtWidgets.QMessageBox.question
        QtWidgets.QMessageBox.question = staticmethod(
            lambda *args, **kwargs: QtWidgets.QMessageBox.Yes)
        try:
            win._on_new_script()
        finally:
            QtWidgets.QMessageBox.question = original
        _pump(self.app)

        self.assertIsNone(win._current_script_path, "新建空白后不应保留脚本路径")
        self.assertEqual(win.code_editor.toPlainText().strip(), "",
                         "新建空白后编辑器应为空")
        self.assertEqual(win.property_grid.get_values(), {},
                         "新建空白后参数网格应为空")

    def test_opens_on_single_script(self):
        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        win = self._window(SAMPLE_SCRIPT)
        win.show()
        _pump(self.app)
        self.assertGreater(len(win.property_grid.get_values()), 0,
                           "单脚本模式应直接载入参数")

    def test_load_script_and_csv(self):
        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        script = SAMPLE_SCRIPT
        win = self._window()
        win.show()
        _pump(self.app)

        win.load_script_file(script)
        _pump(self.app)
        self.assertTrue(win.property_grid.get_values(), "载入脚本后应有参数值")

        csv_path = os.path.splitext(script)[0] + ".csv"
        if os.path.isfile(csv_path):
            win.load_csv_file(csv_path)
            _pump(self.app)
            self.assertTrue(win._presets, "CSV 应被读成预设列表")
            self.assertGreater(win.preset_combo.count(), 0, "预设下拉应有条目")

    def test_run_before_show_is_deferred(self):
        """未上屏时 run_and_render 只记待渲染标记，不能抛异常。"""
        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        win = self._window()
        win.load_script_file(SAMPLE_SCRIPT)
        _pump(self.app)
        win.run_and_render()
        self.assertTrue(win._pending_render or win.display is not None)


class TestDisplayStyleAndViews(unittest.TestCase):
    """显示样式与标准视图：每个档位必须真的改变画面，而不是只改状态。"""

    @classmethod
    def setUpClass(cls):
        if not HAS_PYSIDE6:
            raise unittest.SkipTest("PySide6 未安装，跳过桌面窗口用例")
        cls.app = _app()

    def setUp(self):
        from plant3d_manifold.gui.app_window import Plant3dPadAppWindow
        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        self.win = Plant3dPadAppWindow(default_path=SAMPLE_SCRIPT)
        self.win.resize(900, 700)
        self.win.show()
        _pump(self.app)
        if self.win.display is None:
            self.win.close()
            self.skipTest("OCCT 视口不可用（需要桌面会话）")
        if not self.win._ais_objects:
            self.win.close()
            self.skipTest("样板脚本没有渲染出实体")

    def tearDown(self):
        try:
            self.win.close()
            self.win.deleteLater()
        finally:
            _pump(self.app)

    def _dump_hash(self, tag):
        import hashlib
        path = os.path.join(self.tmpdir, tag + ".png")
        self.assertTrue(self.win.display.View.Dump(path), "抓图失败: " + tag)
        with open(path, "rb") as handle:
            return hashlib.md5(handle.read()).hexdigest()

    def test_every_display_style_renders_differently(self):
        import tempfile
        from plant3d_manifold.gui.app_window import DISPLAY_STYLES

        self.tmpdir = tempfile.mkdtemp(prefix="p3d_style_")
        self.addCleanup(__import__("shutil").rmtree, self.tmpdir, ignore_errors=True)

        seen = {}
        for value, _label in DISPLAY_STYLES:
            self.win.set_display_style(value)
            _pump(self.app)
            self.assertEqual(self.win._display_style, value)
            seen[value] = self._dump_hash("style_" + value)

        self.assertEqual(len(set(seen.values())), len(seen),
                         "存在画面完全相同的显示样式: " + str(seen))

    def test_every_standard_view_renders_differently(self):
        import shutil
        import tempfile
        from plant3d_manifold.gui.app_window import VIEW_MODES

        self.tmpdir = tempfile.mkdtemp(prefix="p3d_view_")
        self.addCleanup(shutil.rmtree, self.tmpdir, ignore_errors=True)

        seen = {}
        for value, _label, _key in VIEW_MODES:
            self.win._set_view(value)
            _pump(self.app)
            self.assertEqual(self.win._current_view, value)
            seen[value] = self._dump_hash("view_" + value)

        self.assertEqual(len(set(seen.values())), len(seen),
                         "存在画面完全相同的标准视图: " + str(seen))

    def test_combos_reflect_programmatic_changes(self):
        """快捷键/代码触发时，右侧显示与视图按钮高亮必须同步，不能只改内部状态。"""
        from plant3d_manifold.gui import theme

        self.win._set_view("top")
        self.assertEqual(self.win._current_view, "top")
        self.assertEqual(
            self.win._view_buttons["top"].styleSheet(),
            theme.STYLE_SIDE_BTN_ACTIVE,
        )
        self.win.set_display_style("wireframe")
        self.assertEqual(self.win._display_style, "wireframe")
        self.assertEqual(
            self.win._style_buttons["wireframe"].styleSheet(),
            theme.STYLE_SIDE_BTN_ACTIVE,
        )
        # 无效视图名不应改动当前视图
        self.win._set_view("nonsense")
        self.assertEqual(self.win._current_view, "top")

    def test_header_shows_view_and_style(self):
        self.win._set_view("left")
        self.win.set_display_style("hidden_line")
        text = self.win.right_header.text()
        self.assertIn("左视", text)
        self.assertIn("隐藏线", text)

    def test_shortcuts_do_not_hijack_editor_typing(self):
        """在代码编辑器里敲数字/字母是输入内容，不能触发视图或样式切换。"""
        from PySide6 import QtGui, QtCore

        self.win._set_view("iso")
        self.win.set_display_style("shaded_with_edges")
        self.win.code_editor.setFocus()
        _pump(self.app)

        for key in (QtCore.Qt.Key_5, QtCore.Qt.Key_W):
            event = QtGui.QKeyEvent(QtCore.QEvent.KeyPress, key, QtCore.Qt.NoModifier)
            self.win.keyPressEvent(event)

        self.assertEqual(self.win._current_view, "iso", "编辑器里按 5 不应切换视图")
        self.assertEqual(self.win._display_style, "shaded_with_edges",
                         "编辑器里按 W 不应切换样式")


class TestEditorExecution(unittest.TestCase):
    """GUI 编辑器里的“运行”必须与文件沙箱行为一致。

    这条路径以前自己 exec 了一份代码，沙箱里补的 Python 2 兼容垫片与
    @activate 入口识别都拿不到，编辑器里跑存量脚本会直接 NameError: reload。
    """

    PY2_SCRIPT = textwrap.dedent(
        """        #coding=utf-8
        import sys
        reload(sys)
        sys.setdefaultencoding('utf-8')

        from varmain.divsub.cnut6_001 import *
        from varmain.divsub.divutil import *

        from aqa.math import *
        from varmain.primitiv import *
        from varmain.var_basic import *
        from varmain.custom import *

        @activate(Group="Support", TooltipShort="门形支撑", Ports="1")
        @param(D=LENGTH, TooltipLong="管径")
        @param(H=LENGTH, TooltipLong="高度")
        def test_support001(s, D=114.3, H=600.0, **kw):
            beam = BOX(s, L=H, W=40.0, H=40.0).translate((0, 0, 0))
            nut = NUT_BOLT_HEAD_6_001(s, W=20.0, H=10.0).translate((20.0, 0, -25.0))
            beam.uniteWith(nut)
            nut.erase()
            s.setPoint((0, 0, 0), (0, 1, 0))
        """
    )

    @classmethod
    def setUpClass(cls):
        if not HAS_PYSIDE6:
            raise unittest.SkipTest("PySide6 未安装，跳过桌面窗口用例")
        cls.app = _app()

    def setUp(self):
        from plant3d_manifold.gui.app_window import Plant3dPadAppWindow
        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        self.win = Plant3dPadAppWindow(default_path=SAMPLE_SCRIPT)
        self.win.resize(1000, 720)
        self.win.show()
        _pump(self.app)
        if self.win.display is None:
            self.win.close()
            self.skipTest("OCCT 视口不可用（需要桌面会话）")

    def tearDown(self):
        try:
            self.win.close()
            self.win.deleteLater()
        finally:
            _pump(self.app)

    def _run(self, code, hint):
        self.win.code_editor.setPlainText(code)
        self.win._current_script_path = hint
        self.win.run_and_render()
        self.win._wait_for_build_idle()
        _pump(self.app)
        return self.win.log_box.toPlainText(), self.win.lbl_status.text()

    def test_editor_runs_python2_header_script(self):
        log, status = self._run(self.PY2_SCRIPT, "test_support001.py")
        self.assertNotIn("执行失败", log, "编辑器执行报错：" + log)
        self.assertNotIn("NameError", log)
        self.assertTrue(self.win._shapes, "应生成实体")
        self.assertIn("test_support001", status)

    def test_editor_entry_not_tied_to_filename(self):
        """文件名与函数名不一致时也要能跑（靠 @activate 识别）。"""
        log, status = self._run(self.PY2_SCRIPT, "完全不相干的名字.py")
        self.assertNotIn("执行失败", log, "编辑器执行报错：" + log)
        self.assertIn("test_support001", status)

    def test_editor_reports_missing_entry_clearly(self):
        log, _status = self._run("x = 1", "")
        self.assertIn("未在代码中找到", log)


class TestRenderPipeline(unittest.TestCase):

    def test_mesh_and_bounds(self):
        from plant3d_manifold.renderer.mesher import extract_mesh_and_bounds
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        _session, _entry, shapes = run_script_in_sandbox(SAMPLE_SCRIPT)
        self.assertTrue(shapes, "脚本应生成实体")

        triangles, bounds = extract_mesh_and_bounds(shapes)
        self.assertGreater(len(triangles), 0, "应提取到三角面片")
        self.assertEqual(len(bounds), 6, "包围盒应有 6 个分量")
        xmin, ymin, zmin, xmax, ymax, zmax = bounds
        self.assertLess(xmin, xmax)
        self.assertLess(ymin, ymax)
        self.assertLess(zmin, zmax)
        for triangle in triangles[:5]:
            self.assertEqual(len(triangle), 3, "每个面片应有 3 个顶点")
            for vertex in triangle:
                self.assertEqual(len(vertex), 3, "每个顶点应有 3 个坐标")

    def test_offscreen_render_writes_png(self):
        from plant3d_manifold.renderer.offscreen import render_manifold_viewer
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        _session, _entry, shapes = run_script_in_sandbox(SAMPLE_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "shot.png")
            render_manifold_viewer(shapes, out, show_gui=False)
            self.assertTrue(os.path.isfile(out), "应生成 PNG")
            self.assertGreater(os.path.getsize(out), 1000, "渲染图不应为空")

    def test_visual_check_entry_point(self):
        from plant3d_manifold.runner.visual_check import visual_check

        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "check.png")
            ok = visual_check(SAMPLE_SCRIPT, output_png=out, show_gui=False)
            self.assertTrue(ok, "visual_check 应返回 True")
            self.assertTrue(os.path.isfile(out))
            self.assertGreater(os.path.getsize(out), 1000)

    def test_numba_numpy_pixel_parity(self):
        """numba 光栅器必须与 NumPy 路径逐像素一致，不能为了快牺牲画质。"""
        import time

        import numpy as np

        from plant3d_manifold.core import backend as backend
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        if not SAMPLE_SCRIPT:
            self.skipTest("没有可用脚本")
        if backend._RASTER_NUMBA_STATE is None:
            backend.warmup_rasterizer_async()
            deadline = time.time() + 180
            while backend._RASTER_NUMBA_STATE is None and time.time() < deadline:
                time.sleep(0.05)
        if backend._RASTER_NUMBA_STATE is not True:
            self.skipTest("numba 不可用，视口已回退纯 NumPy 路径")

        _session, _entry, shapes = run_script_in_sandbox(SAMPLE_SCRIPT)
        original_state = backend._RASTER_NUMBA_STATE
        try:
            images = []
            for state in (False, True):
                backend._RASTER_NUMBA_STATE = state
                viewer = backend.Viewer3d()
                viewer.SetSize(320, 240)
                for shape in shapes:
                    viewer.DisplayShape(shape)
                images.append(
                    np.asarray(viewer._render_image((245, 246, 248), (222, 226, 232)))
                )
        finally:
            backend._RASTER_NUMBA_STATE = original_state
        self.assertTrue(
            np.array_equal(images[0], images[1]),
            "numba 与 NumPy 渲染结果必须逐像素一致",
        )


class TestMergedPublishCatalogPage(unittest.TestCase):
    """验证发布构件与元件库管理页已合并、移除等级库选择并具备多库检索/移除控件。"""

    def test_merged_tabs_and_publish_page_controls(self):
        from PySide6 import QtWidgets
        from plant3d_manifold.gui.app_window import Plant3dPadAppWindow

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        win = Plant3dPadAppWindow()
        try:
            self.assertEqual(win.main_tabs.count(), 5)
            self.assertEqual(
                [win.main_tabs.tabText(i) for i in range(5)],
                ["单个测试", "批量测试", "发布元件", "发布设备", "等级库管理"],
            )
            # 切到合并后的「发布元件」页，触发按需构造
            page = win._ensure_page(2)
            self.assertIsNotNone(page)
            self.assertFalse(hasattr(page, "combo_spec"), "发布构件页不应再包含等级库下拉框")
            self.assertFalse(hasattr(page, "btn_new_spec"), "发布构件页不应再包含新建等级库按钮")
            self.assertTrue(hasattr(page, "combo_scope"))
            self.assertTrue(hasattr(page, "combo_catalog"))
            self.assertTrue(hasattr(page, "btn_new_catalog"))
            self.assertTrue(hasattr(page, "btn_run"))
            self.assertTrue(hasattr(page, "btn_remove_selected"))
            self.assertTrue(hasattr(page, "btn_remove_all"))
            self.assertTrue(hasattr(page, "chk_only_scripts_dir"))
            self.assertTrue(page.chk_only_scripts_dir.isChecked())
        finally:
            win.close()
            app.processEvents()

    def test_only_scripts_dir_filter_hides_unrelated_catalog_items(self):
        """勾选「仅显示当前目录脚本」时隐藏其他元件库的无关构件，取消勾选后显示全部。"""
        from PySide6 import QtWidgets
        from plant3d_manifold.gui.component_publish_page import ComponentPublishPage

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = ComponentPublishPage(scripts_root=r"C:\fake\dir", lazy_load=True)
        try:
            page._loaded = True
            page._items = [
                {"stem": "LOCAL_ELBOW", "group": "Elbow", "source": "workspace", "script_sizes": 2},
                {"stem": "OTHER_LIB_VALVE", "group": "Valve", "source": "custom_scripts", "script_sizes": 5},
            ]
            page._catalog_index = {
                "OTHER_LIB_VALVE": [{"catalog_file": "Other.pcat", "catalog_path": r"C:\other\Other.pcat", "size_count": 5}],
            }
            page._rebuild_filter_tree()
            page._fill_table()
            self.assertEqual([it["stem"] for it in page._visible_items], ["LOCAL_ELBOW"])

            page.chk_only_scripts_dir.setChecked(False)
            app.processEvents()
            self.assertEqual(
                sorted(it["stem"] for it in page._visible_items),
                ["LOCAL_ELBOW", "OTHER_LIB_VALVE"],
            )
        finally:
            page.close()
            app.processEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
