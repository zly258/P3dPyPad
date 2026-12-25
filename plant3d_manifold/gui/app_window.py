# -*- coding: utf-8 -*-
import os
import sys
import time
import re
import traceback
from PySide6 import QtCore, QtGui, QtWidgets

from ..core.backend import (
    VIEWPORT_FACE_RGB, Quantity_NOC_BLACK, Quantity_Color, Aspect_TOL_SOLID,
)
from .viewport import SafeQtViewer3d


def _solid_color(rgb):
    """构造内置软件渲染器颜色对象。"""
    return Quantity_Color(rgb)


def _set_view_background(display, top, bottom):
    """设置内置软件渲染器视口的渐变背景。"""
    if display is None:
        return
    try:
        if hasattr(display, "set_bg_gradient_color"):
            display.set_bg_gradient_color(top, bottom)
            return
        view = getattr(display, "View", None)
        if view is not None and hasattr(view, "SetBgGradientColors"):
            c_top = Quantity_Color((top[0] / 255.0, top[1] / 255.0, top[2] / 255.0))
            c_bot = Quantity_Color((bottom[0] / 255.0, bottom[1] / 255.0, bottom[2] / 255.0))
            view.SetBgGradientColors(c_top, c_bot, 2, True)
    except Exception:
        pass

from .property_grid import PropertyGridWidget
from .file_tree import FileTreeWidget
from .component_publish_page import ComponentPublishPage
from .equipment_publish_page import EquipmentPublishPage
from .spec_manager_page import SpecManagerPage
from .python_highlighter import PythonHighlighter
from . import theme
from .theme import apply_theme, get_app_icon
from .i18n import (
    tr, current_language, set_current_language, register_language_listener,
    LANG_AUTO, LANG_ZH, LANG_EN, detect_system_language, load_configured_language,
    apply_qt_default_translations
)
from ..core.session import ManifoldSession

EDGE_LINE_WIDTH = 1.0


def get_view_modes():
    return (
        ("iso", tr("view_iso", "等轴测"), "1"),
        ("front", tr("view_front", "前视"), "2"),
        ("rear", tr("view_rear", "后视"), "3"),
        ("left", tr("view_left", "左视"), "4"),
        ("right", tr("view_right", "右视"), "5"),
        ("top", tr("view_top", "俯视"), "6"),
        ("bottom", tr("view_bottom", "仰视"), "7"),
    )


def get_display_styles():
    return (
        ("shaded", tr("style_shaded", "着色")),
        ("shaded_with_edges", tr("style_shaded_edges", "着色带边")),
        ("hidden_line", tr("style_hidden_line", "隐藏线")),
        ("wireframe", tr("style_wireframe", "线框")),
    )


VIEW_MODES = get_view_modes()
DISPLAY_STYLES = get_display_styles()
DEFAULT_DISPLAY_STYLE = "shaded_with_edges"
DEFAULT_VIEW = "iso"


def get_app_root():
    """动态获取当前软件运行根目录，支持源码模式、便携免安装版与安装版，杜绝使用依赖终端的 cwd。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def get_default_scripts_dir():
    """动态智能解析构件脚本的默认根目录 (优先级: 环境变量 > 持久化配置 > 相对安装目录 > 用户主目录)。"""
    # 1. 显式环境变量
    env_dir = os.environ.get("P3DPYPAD_SCRIPTS")
    if env_dir and os.path.isdir(env_dir):
        return env_dir

    # 2. 读取用户上次在软件中选择并持久化的配置
    try:
        from ..catalog.manager import load_catalog_config
        cfg = load_catalog_config()
        saved_dir = cfg.get("scripts_dir")
        if saved_dir and os.path.isdir(saved_dir):
            return saved_dir
    except Exception:
        pass

    # 3. 相对于程序根目录动态查找
    app_root = get_app_root()
    candidates = [
        os.path.join(app_root, "pyscripts", "custom_scripts"),
        os.path.join(app_root, "pyscripts"),
        os.path.join(app_root, "custom_scripts"),
    ]
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.extend([
            os.path.join(sys._MEIPASS, "pyscripts", "custom_scripts"),
            os.path.join(sys._MEIPASS, "pyscripts"),
        ])
    for c in candidates:
        if os.path.isdir(c):
            return c

    # 4. 用户文档目录兜底
    user_dir = os.path.join(os.path.expanduser("~"), "Plant3D_Scripts", "custom_scripts")
    return user_dir


def _clean_script_arg(arg_val):
    """把属性网格里的字符串转成脚本参数（M12/12mm/纯数字等）。"""
    if not isinstance(arg_val, str):
        return arg_val
    s_val = arg_val.strip()
    if not s_val:
        return None
    m_b = re.match(r'^[Mm](\d+(?:\.\d+)?)$', s_val)
    if m_b:
        return float(m_b.group(1))
    m_n = re.match(r'^([+-]?\d+(?:\.\d+)?)\s*[\u4e00-\u9fa5a-zA-Z]*$', s_val)
    if m_n:
        return float(m_n.group(1))
    return s_val


def _resolve_call_args(entry_fn, values):
    """按入口函数签名过滤属性网格参数，避免把无关字段塞进脚本。"""
    import inspect

    try:
        sig = inspect.signature(entry_fn)
        call_args = {}
        has_var_kw = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )
        for k, v in values.items():
            if has_var_kw or k in sig.parameters:
                c_val = _clean_script_arg(v)
                if c_val is not None:
                    call_args[k] = c_val
        return call_args
    except Exception:
        call_args = {}
        for k, v in values.items():
            c_val = _clean_script_arg(v)
            if c_val is not None:
                call_args[k] = c_val
        return call_args


class _ModelBuildSignals(QtCore.QObject):
    """QRunnable 不能带信号，用一个轻量 QObject 转发回 GUI 线程。"""

    finished = QtCore.Signal(object)
    failed = QtCore.Signal(object)


class _ModelBuildTask(QtCore.QRunnable):
    """在线程池里执行脚本建模（CSG），避免 GUI 线程被 1~3 秒的建模阻塞。"""

    def __init__(self, generation, signature, code, filename_base, values):
        super(_ModelBuildTask, self).__init__()
        self.setAutoDelete(True)
        self.generation = generation
        self.signature = signature
        self.code = code
        self.filename_base = filename_base
        self.values = dict(values)
        self.signals = _ModelBuildSignals()

    def run(self):
        try:
            from ..runner.sandbox import execute_script_source

            mod_globals, entry_name = execute_script_source(
                self.code, filename_hint=self.filename_base, origin="<editor_script>"
            )
            if not entry_name:
                self.signals.failed.emit(
                    (self.generation, self.signature,
                     "未在代码中找到可执行的自定义构件 def 函数入口。")
                )
                return
            entry_fn = mod_globals[entry_name]
            call_args = _resolve_call_args(entry_fn, self.values)

            session = ManifoldSession()
            t0 = time.perf_counter()
            entry_fn(session, **call_args)
            elapsed = time.perf_counter() - t0
            shapes = session.get_final_shapes()
            # Precompute mesh, smooth corner normals, static lighting, and silhouette
            # topology off the GUI thread so DisplayShape + first frame never stall.
            if shapes:
                from ..core.backend import prepare_shape_for_display

                for sp in shapes:
                    try:
                        prepare_shape_for_display(sp)
                    except Exception:
                        pass
            self.signals.finished.emit(
                (self.generation, self.signature, entry_name, shapes, session, elapsed)
            )
        except BaseException:
            self.signals.failed.emit(
                (self.generation, self.signature, traceback.format_exc())
            )


class _BatchTestSignals(QtCore.QObject):
    """批量测试后台任务信号转发器。"""

    item_started = QtCore.Signal(int, int, int, str)
    item_finished = QtCore.Signal(int, int, int, str, bool, str, str)
    batch_finished = QtCore.Signal(int, int, int, bool)


class _BatchTestTask(QtCore.QRunnable):
    """在线程池中顺序测试目录下的所有构件脚本，不阻塞 GUI 线程。"""

    def __init__(self, run_id, script_paths, cancel_event):
        super(_BatchTestTask, self).__init__()
        self.setAutoDelete(True)
        self.run_id = run_id
        self.script_paths = list(script_paths)
        self.cancel_event = cancel_event
        self.signals = _BatchTestSignals()

    def run(self):
        from ..catalog.validate import _find_unsupported_primitive_calls
        from ..runner.sandbox import run_script_in_sandbox

        total = len(self.script_paths)
        passed = 0
        failed = 0
        stopped = False

        for idx, py_path in enumerate(self.script_paths, 1):
            if self.cancel_event.is_set():
                stopped = True
                break
            self.signals.item_started.emit(self.run_id, idx, total, py_path)
            t0 = time.perf_counter()
            try:
                api_issues = _find_unsupported_primitive_calls(py_path)
                if api_issues:
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    failed += 1
                    msg = "; ".join(api_issues)
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {msg}", msg,
                    )
                    continue

                session, entry_name, shapes = run_script_in_sandbox(py_path)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                if not shapes:
                    failed += 1
                    msg = f"脚本 {entry_name} 未生成任何有效 3D 实体"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {msg}", msg,
                    )
                else:
                    passed += 1
                    summary = f"{entry_name} | 实体:{len(shapes)} 端口:{len(session.ports)} | {elapsed_ms:.0f}ms"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, True, summary, summary,
                    )
            except BaseException as exc:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                failed += 1
                tb = traceback.format_exc()
                brief = f"{type(exc).__name__}: {exc}"
                self.signals.item_finished.emit(
                    self.run_id, idx, total, py_path, False,
                    f"{elapsed_ms:.0f}ms | {brief}", tb,
                )

        self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)


class _BatchImageTask(QtCore.QRunnable):
    """在线程池中顺序为目录下的所有构件脚本生成标准四档预览图（保留原相对子目录）。"""

    def __init__(self, run_id, script_paths, source_root, out_dir, cancel_event):
        super(_BatchImageTask, self).__init__()
        self.setAutoDelete(True)
        self.run_id = run_id
        self.script_paths = list(script_paths)
        self.source_root = source_root or ""
        self.out_dir = out_dir
        self.cancel_event = cancel_event
        self.signals = _BatchTestSignals()

    def _target_subdir(self, py_path):
        script_dir = os.path.dirname(os.path.abspath(py_path))
        if self.source_root:
            try:
                root_abs = os.path.abspath(self.source_root)
                rel = os.path.relpath(script_dir, root_abs)
                if rel and rel != "." and not rel.startswith(".."):
                    return os.path.normpath(os.path.join(self.out_dir, rel))
            except ValueError:
                pass
        return os.path.abspath(self.out_dir)

    def run(self):
        from ..catalog.model import inspect_script
        from ..catalog.preview import (
            close_display,
            open_offscreen_display,
            render_custom_script_previews,
        )
        from ..catalog.preview_update import _pick_representative_size
        from ..runner.sandbox import run_script_in_sandbox

        total = len(self.script_paths)
        passed = 0
        failed = 0
        stopped = False

        display = None
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            display = open_offscreen_display()
        except BaseException as exc:
            err = f"离屏渲染视口创建失败: {exc}"
            for idx, py_path in enumerate(self.script_paths, 1):
                failed += 1
                self.signals.item_finished.emit(
                    self.run_id, idx, total, py_path, False, err, traceback.format_exc()
                )
            self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)
            return

        try:
            for idx, py_path in enumerate(self.script_paths, 1):
                if self.cancel_event.is_set():
                    stopped = True
                    break
                self.signals.item_started.emit(self.run_id, idx, total, py_path)
                t0 = time.perf_counter()
                try:
                    job = inspect_script(py_path, auto_generate_sizes=True)
                    stem = job.get("stem") or os.path.splitext(os.path.basename(py_path))[0]
                    preset, call_values = _pick_representative_size(job)
                    if call_values is None:
                        call_values = {}
                    target_dir = self._target_subdir(py_path)
                    os.makedirs(target_dir, exist_ok=True)

                    session, entry_name, shapes = run_script_in_sandbox(py_path, call_values)
                    if not shapes:
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        failed += 1
                        msg = f"脚本 {entry_name} 未生成任何有效 3D 实体"
                        self.signals.item_finished.emit(
                            self.run_id, idx, total, py_path, False,
                            f"{elapsed_ms:.0f}ms | {msg}", msg,
                        )
                        continue

                    out_map = render_custom_script_previews(
                        display,
                        shapes,
                        target_dir,
                        stem,
                        session=session,
                        params_meta=job.get("params_meta") or job.get("params"),
                        call_values=call_values,
                    )
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    passed += 1
                    names = ", ".join(os.path.basename(out_map[s]) for s in (640, 200, 64, 32) if s in out_map)
                    summary = f"{stem} | {len(out_map)} 张图 ({names}) | 规格:{preset or '默认'} | {elapsed_ms:.0f}ms"
                    detail = f"输出目录: {target_dir}\n{summary}"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, True, summary, detail,
                    )
                except BaseException as exc:
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    failed += 1
                    tb = traceback.format_exc()
                    brief = f"{type(exc).__name__}: {exc}"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {brief}", tb,
                    )
        finally:
            if display is not None:
                close_display(display)

        self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)


class Plant3dPadAppWindow(QtWidgets.QMainWindow):
    """Plant 3D 独立交互式 3D 构件设计工作台。"""

    def __init__(self, default_path=None):
        super(Plant3dPadAppWindow, self).__init__()
        apply_qt_default_translations()
        # Start JIT warmup in the background as early as possible so the first
        # viewport interaction uses the fast kernel instead of the NumPy path.
        try:
            from ..core import backend as _backend
            _backend.warmup_rasterizer_async()
        except Exception:
            pass
        self._current_script_path = None
        self._current_csv_path = None
        self._presets = []
        self._shapes = []
        self._viewport_synced = False
        self._display_style = DEFAULT_DISPLAY_STYLE
        self._current_view = DEFAULT_VIEW
        self._ais_objects = []
        self._build_in_flight = False
        self._build_queued = None
        self._build_generation = 0
        self._shape_cache = {}
        self._shape_cache_order = []
        self._build_tasks = set()
        self._design_mode = 0  # 0=单个测试，1=批量测试
        self._batch_run_id = 0
        self._batch_running = False
        self._batch_cancel_event = None
        self._batch_tasks = set()
        self._batch_passed = 0
        self._batch_failed = 0
        self._batch_total = 0
        self._code_parse_timer = QtCore.QTimer(self)
        self._code_parse_timer.setSingleShot(True)
        self._code_parse_timer.setInterval(400)
        self._code_parse_timer.timeout.connect(lambda: self._parse_and_update_grid(preserve_values=True))
        # Resolve the scripts root once: each lookup scans the Plant 3D content
        # registry and config on disk, and the tree + 4 publish pages all need it.
        self._initial_scripts_root = get_default_scripts_dir()
        self._page_scripts_root = self._initial_scripts_root
        # 原厂构件以 zip 为唯一真源（仿 Plant 3D 的 variants.zip）；
        # 目录树需要物理路径，这里按需物化一份可再生缓存。
        self._ensure_vendor_cache()

        self.setWindowTitle(tr("app_title"))
        icon = get_app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)
        apply_theme(self)

        self.resize(1440, 880)
        self._center_on_screen()

        self._setup_ui()
        self._setup_viewer()
        self.retranslate_ui()

        init_target = default_path or self._initial_scripts_root
        if os.path.isdir(init_target):
            self.file_tree.load_directory(init_target)
            # 显式传入目录时直接进入批量测试模式；默认启动进入单个测试模式（且目录树已预加载）
            self._switch_mode(1 if default_path else 0)
        elif os.path.isfile(init_target):
            parent_dir = os.path.dirname(init_target)
            self.file_tree.load_directory(parent_dir)
            self._switch_mode(0)
            self.load_script_file(init_target)
        else:
            self._switch_mode(0)

    def _ensure_vendor_cache(self):
        """按需把原厂构件 zip 物化成目录树可浏览的磁盘缓存。

        zip（``plant3d_manifold/vendor_libs/vendor_py311.zip``）是唯一真源；
        ``pyscripts/system_defaults`` 只是可再生缓存，删掉会自动重建。
        物化失败不阻塞启动 —— 目录树只是少一个分类而已。
        """
        try:
            from ..catalog.vendor_store import ensure_materialized
            ensure_materialized()
        except Exception:
            pass

    def _center_on_screen(self):
        screen = QtGui.QGuiApplication.primaryScreen().availableGeometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(max(0, x), max(0, y))

    def _setup_ui(self):
        central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(central_widget)

        outer_layout = QtWidgets.QVBoxLayout(central_widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # 顶层 5 个 Tab：单个测试 / 批量测试 / 发布元件 / 发布设备 / 等级库管理。
        # 「单个测试」与「批量测试」共享同一套 design_page（单 3D 视口 + 编辑器），
        # 切换时无缝挂载到对应容器，避免双 OpenGL 视口内存翻倍与状态分裂。
        self.main_tabs = QtWidgets.QTabWidget(central_widget)
        outer_layout.addWidget(self.main_tabs)

        self._single_tab_holder = QtWidgets.QWidget(self.main_tabs)
        single_holder_layout = QtWidgets.QVBoxLayout(self._single_tab_holder)
        single_holder_layout.setContentsMargins(0, 0, 0, 0)
        single_holder_layout.setSpacing(0)

        self._batch_tab_holder = QtWidgets.QWidget(self.main_tabs)
        batch_holder_layout = QtWidgets.QVBoxLayout(self._batch_tab_holder)
        batch_holder_layout.setContentsMargins(0, 0, 0, 0)
        batch_holder_layout.setSpacing(0)

        design_page = QtWidgets.QWidget(self._single_tab_holder)
        self._design_page = design_page
        single_holder_layout.addWidget(design_page)

        main_layout = QtWidgets.QVBoxLayout(design_page)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)

        # 1. 顶部紧凑工具栏 (简化操作流：新建/打开/解析/保存/重载/规格表 -> 运行建模/手册/关于)
        toolbar_widget = QtWidgets.QWidget(design_page)
        toolbar_widget.setFixedHeight(40)
        tb_layout = QtWidgets.QHBoxLayout(toolbar_widget)
        tb_layout.setContentsMargins(6, 4, 6, 4)
        tb_layout.setSpacing(6)

        # 左上角不显示节点名称（窗口标题栏和左侧目录树已有清晰指示），保留对象兼容
        self.lbl_script_path = QtWidgets.QLabel("", toolbar_widget)
        self.lbl_script_path.setVisible(False)

        # 隐藏的兼容按钮组（保留 btn_mode_single / btn_mode_batch 契约，实际切换已升级为顶层 Tab）
        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.setExclusive(True)

        self.btn_mode_single = QtWidgets.QPushButton(tr("mode_single", "单个测试"), self)
        self.btn_mode_single.setCheckable(True)
        self.btn_mode_single.setChecked(True)
        self.btn_mode_single.setVisible(False)
        self.btn_mode_single.clicked.connect(lambda: self._switch_mode(0))
        self.mode_group.addButton(self.btn_mode_single, 0)

        self.btn_mode_batch = QtWidgets.QPushButton(tr("mode_batch", "批量测试"), self)
        self.btn_mode_batch.setCheckable(True)
        self.btn_mode_batch.setVisible(False)
        self.btn_mode_batch.clicked.connect(lambda: self._switch_mode(1))
        self.mode_group.addButton(self.btn_mode_batch, 1)

        self.btn_new_script = QtWidgets.QPushButton("新建空白", toolbar_widget)
        self.btn_new_script.setFixedHeight(26)
        self.btn_new_script.setToolTip("清空编辑器与视口，新建空白脚本，可直接粘贴代码测试 (Ctrl+N)")
        self.btn_new_script.clicked.connect(self._on_new_script)
        tb_layout.addWidget(self.btn_new_script)

        self.btn_open_script = QtWidgets.QPushButton(tr("btn_open_script", "打开脚本..."), toolbar_widget)
        self.btn_open_script.setFixedHeight(26)
        self.btn_open_script.clicked.connect(self._on_open_script)
        tb_layout.addWidget(self.btn_open_script)

        self.btn_parse_params = QtWidgets.QPushButton(tr("btn_parse_params", "解析参数"), toolbar_widget)
        self.btn_parse_params.setFixedHeight(26)
        self.btn_parse_params.setToolTip(tr("btn_parse_params_tip", "从当前编辑器代码重新解析 @param 与函数默认参数"))
        self.btn_parse_params.clicked.connect(self._on_parse_params)
        tb_layout.addWidget(self.btn_parse_params)

        self.btn_save_code = QtWidgets.QPushButton("保存源码 (Ctrl+S)", toolbar_widget)
        self.btn_save_code.setFixedHeight(26)
        self.btn_save_code.clicked.connect(self._on_save_script)
        tb_layout.addWidget(self.btn_save_code)

        self.btn_reload = QtWidgets.QPushButton("重载", toolbar_widget)
        self.btn_reload.setFixedHeight(26)
        self.btn_reload.clicked.connect(self._on_reload_script)
        tb_layout.addWidget(self.btn_reload)

        self.btn_csv = QtWidgets.QPushButton("规格表...", toolbar_widget)
        self.btn_csv.setFixedHeight(26)
        self.btn_csv.clicked.connect(self._on_select_csv)
        tb_layout.addWidget(self.btn_csv)

        self.lbl_csv_path = QtWidgets.QLabel("", self)
        self.lbl_csv_path.setVisible(False)

        # 语言切换三按钮单选组 (Auto / 中文 / EN)，将放置在右下角任务栏
        lang_widget = QtWidgets.QWidget(self)
        lang_layout = QtWidgets.QHBoxLayout(lang_widget)
        lang_layout.setContentsMargins(0, 0, 4, 0)
        lang_layout.setSpacing(2)

        self.lang_group = QtWidgets.QButtonGroup(self)
        self.lang_group.setExclusive(True)

        self.btn_lang_auto = QtWidgets.QPushButton("Auto", lang_widget)
        self.btn_lang_auto.setCheckable(True)
        self.btn_lang_auto.setFixedHeight(20)
        self.btn_lang_auto.setProperty("compact", "true")
        self.btn_lang_auto.setToolTip("跟随系统语言")

        self.btn_lang_zh = QtWidgets.QPushButton("中文", lang_widget)
        self.btn_lang_zh.setCheckable(True)
        self.btn_lang_zh.setFixedHeight(20)
        self.btn_lang_zh.setProperty("compact", "true")
        self.btn_lang_zh.setToolTip("简体中文界面")

        self.btn_lang_en = QtWidgets.QPushButton("EN", lang_widget)
        self.btn_lang_en.setCheckable(True)
        self.btn_lang_en.setFixedHeight(20)
        self.btn_lang_en.setProperty("compact", "true")
        self.btn_lang_en.setToolTip("English Interface")

        self.lang_group.addButton(self.btn_lang_auto, 0)
        self.lang_group.addButton(self.btn_lang_zh, 1)
        self.lang_group.addButton(self.btn_lang_en, 2)

        lang_layout.addWidget(self.btn_lang_auto)
        lang_layout.addWidget(self.btn_lang_zh)
        lang_layout.addWidget(self.btn_lang_en)

        cur_lang_cfg = load_configured_language()
        if cur_lang_cfg == LANG_ZH:
            self.btn_lang_zh.setChecked(True)
        elif cur_lang_cfg == LANG_EN:
            self.btn_lang_en.setChecked(True)
        else:
            self.btn_lang_auto.setChecked(True)

        self.btn_lang_auto.clicked.connect(lambda: self._set_language(LANG_AUTO))
        self.btn_lang_zh.clicked.connect(lambda: self._set_language(LANG_ZH))
        self.btn_lang_en.clicked.connect(lambda: self._set_language(LANG_EN))

        tb_layout.addStretch()

        self.btn_run = QtWidgets.QPushButton("运行建模 (F5)", toolbar_widget)
        self.btn_run.setFixedHeight(28)
        self.btn_run.setProperty("primary", "true")
        self.btn_run.clicked.connect(lambda: self.run_and_render(force=True))
        tb_layout.addWidget(self.btn_run)

        # 使用手册：打开离线零基础 HTML 手册（介绍每个功能、CSV 14 个真实字段与常见问题修复）
        self.btn_manual = QtWidgets.QPushButton("使用手册", toolbar_widget)
        self.btn_manual.setFixedHeight(28)
        self.btn_manual.setToolTip("在默认浏览器中打开离线使用手册（功能说明、CSV 字段字典、常见问题修复）")
        self.btn_manual.clicked.connect(self._on_show_manual)
        tb_layout.addWidget(self.btn_manual)

        # 关于：与插件端 PYABOUT 信息口径一致（项目地址 / 许可证 / 作者 / 邮箱 / 打赏）
        self.btn_about = QtWidgets.QPushButton("关于", toolbar_widget)
        self.btn_about.setFixedHeight(28)
        self.btn_about.setToolTip("项目信息、许可证、作者、邮箱与打赏")
        self.btn_about.clicked.connect(self._on_show_about)
        tb_layout.addWidget(self.btn_about)

        main_layout.addWidget(toolbar_widget)

        # 2. 中间主体区域：3D 构件设计工作台 (三栏清爽布局：左目录、中参数与代码、右 3D 视口)
        self.main_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal, central_widget)

        # 栏 1 (左)：构件目录树与关键字检索 (始终显示，单击即可即时切换，默认优先打开 custom_scripts)
        # The tree is populated once below (with the resolved init_target); loading
        # it here too would scan every script twice during window construction.
        self.file_tree = FileTreeWidget(default_dir=None, parent=self.main_splitter)
        self.file_tree.script_selected.connect(self._on_tree_script_selected)
        self.file_tree.directory_changed.connect(self._on_tree_dir_changed)
        self.file_tree.batch_run_requested.connect(self.start_batch_test)
        self.file_tree.batch_stop_requested.connect(self.stop_batch_test)
        self.file_tree.batch_images_requested.connect(lambda: self.start_batch_images())
        self.main_splitter.addWidget(self.file_tree)

        # 兼容性包装容器 (防止历史脚本调用报错)
        self.left_stack = QtWidgets.QStackedWidget(self)
        self.left_stack.setVisible(False)

        # 栏 2 (中)：预设切换栏 + 参数属性网格 (PropertyGrid) + 源码编辑器 (CodeEditor)
        edit_container = QtWidgets.QWidget(self.main_splitter)
        edit_layout = QtWidgets.QVBoxLayout(edit_container)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        edit_layout.setSpacing(4)

        preset_bar = QtWidgets.QWidget(edit_container)
        preset_bar.setFixedHeight(30)
        preset_layout = QtWidgets.QHBoxLayout(preset_bar)
        preset_layout.setContentsMargins(4, 2, 4, 2)
        preset_layout.setSpacing(4)

        self.lbl_spec = QtWidgets.QLabel("规格:", preset_bar)
        preset_layout.addWidget(self.lbl_spec)

        self.preset_combo = QtWidgets.QComboBox(preset_bar)
        self.preset_combo.setFixedHeight(24)
        self.preset_combo.setEditable(True)
        self.preset_combo.setInsertPolicy(QtWidgets.QComboBox.NoInsert)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        preset_layout.addWidget(self.preset_combo, stretch=1)

        self.btn_reset_defaults = QtWidgets.QPushButton("还原默认", preset_bar)
        self.btn_reset_defaults.setFixedHeight(24)
        self.btn_reset_defaults.clicked.connect(self._on_reset_defaults)
        preset_layout.addWidget(self.btn_reset_defaults)

        edit_layout.addWidget(preset_bar)

        self.edit_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical, edit_container)
        self.property_grid = PropertyGridWidget(self.edit_splitter)
        self.property_grid.parameters_edited.connect(self.run_and_render)
        self.edit_splitter.addWidget(self.property_grid)

        code_box = QtWidgets.QWidget(self.edit_splitter)
        code_layout = QtWidgets.QVBoxLayout(code_box)
        code_layout.setContentsMargins(0, 0, 0, 0)
        code_layout.setSpacing(2)

        code_header_bar = QtWidgets.QWidget(code_box)
        code_header_bar.setFixedHeight(26)
        ch_layout = QtWidgets.QHBoxLayout(code_header_bar)
        ch_layout.setContentsMargins(4, 2, 4, 2)
        ch_layout.setSpacing(6)

        self.code_header = QtWidgets.QLabel("Python 源码", code_header_bar)
        ch_layout.addWidget(self.code_header, stretch=1)

        self.btn_toggle_code = QtWidgets.QPushButton("收起源码 ▲", code_header_bar)
        self.btn_toggle_code.setFixedHeight(22)
        self.btn_toggle_code.setToolTip("折叠或展开下方的 Python 源码编辑器")
        self.btn_toggle_code.clicked.connect(self._toggle_code_editor)
        ch_layout.addWidget(self.btn_toggle_code)

        code_layout.addWidget(code_header_bar)

        self.code_editor = QtWidgets.QPlainTextEdit(code_box)
        self.code_editor.setLineWrapMode(QtWidgets.QPlainTextEdit.NoWrap)
        # 语法高亮：挂在编辑器文档上，QPlainTextEdit 本身也能着色
        self._highlighter = PythonHighlighter(self.code_editor.document())
        self.code_editor.textChanged.connect(self._on_code_text_changed)
        code_layout.addWidget(self.code_editor)

        self.edit_splitter.addWidget(code_box)
        self.edit_splitter.setStretchFactor(0, 6)
        self.edit_splitter.setStretchFactor(1, 4)

        edit_layout.addWidget(self.edit_splitter)
        self.main_splitter.addWidget(edit_container)

        # 右侧实时 3D 视口（纯 Python 软件渲染）
        right_container = QtWidgets.QWidget(self.main_splitter)
        right_layout = QtWidgets.QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        view_bar = QtWidgets.QWidget(right_container)
        view_bar.setFixedHeight(32)
        view_layout = QtWidgets.QHBoxLayout(view_bar)
        view_layout.setContentsMargins(4, 2, 4, 2)
        view_layout.setSpacing(6)

        self.right_header = QtWidgets.QLabel("3D 视口", view_bar)
        view_layout.addWidget(self.right_header, stretch=1)

        self.btn_fit = QtWidgets.QPushButton("适应窗口", view_bar)
        self.btn_fit.setFixedHeight(24)
        self.btn_fit.setToolTip("缩放至全部实体 (快捷键 0)")
        self.btn_fit.clicked.connect(lambda: self._set_view('fit'))
        view_layout.addWidget(self.btn_fit)

        self.btn_dim_preview = QtWidgets.QPushButton("轴测预览", view_bar)
        self.btn_dim_preview.setFixedHeight(24)
        self.btn_dim_preview.setToolTip("生成当前构件的轴测着色预览图")
        self.btn_dim_preview.clicked.connect(self._on_show_preview)
        view_layout.addWidget(self.btn_dim_preview)

        self.btn_ports = QtWidgets.QPushButton("端口", view_bar)
        self.btn_ports.setFixedHeight(24)
        self.btn_ports.setCheckable(True)
        self.btn_ports.setChecked(True)
        self.btn_ports.setToolTip("显示/隐藏端口位置与方向箭头 (S1/S2...)")
        self.btn_ports.toggled.connect(self._on_toggle_ports)
        view_layout.addWidget(self.btn_ports)

        right_layout.addWidget(view_bar)

        # 3D 视口主体 + 右侧纵向显示/视图按钮栏（非勾选普通按钮，高亮当前项）
        viewer_row = QtWidgets.QWidget(right_container)
        viewer_row_layout = QtWidgets.QHBoxLayout(viewer_row)
        viewer_row_layout.setContentsMargins(0, 0, 0, 0)
        viewer_row_layout.setSpacing(0)

        self.viewer_widget = SafeQtViewer3d(viewer_row)
        viewer_row_layout.addWidget(self.viewer_widget, stretch=1)

        self.viewer_side_bar = QtWidgets.QWidget(viewer_row)
        self.viewer_side_bar.setFixedWidth(92)
        theme.style_widget(self.viewer_side_bar, theme.STYLE_VIEWPORT_SIDEBAR)
        side_layout = QtWidgets.QVBoxLayout(self.viewer_side_bar)
        side_layout.setContentsMargins(6, 8, 6, 8)
        side_layout.setSpacing(4)

        self.lbl_style = QtWidgets.QLabel("显示:", self.viewer_side_bar)
        side_layout.addWidget(self.lbl_style)

        style_keys = {
            "shaded": "S",
            "shaded_with_edges": "E",
            "hidden_line": "H",
            "wireframe": "W",
        }
        self._style_buttons = {}
        for value, label in DISPLAY_STYLES:
            btn = QtWidgets.QPushButton(label, self.viewer_side_bar)
            btn.setFixedHeight(24)
            btn.setToolTip(f"{label} (快捷键 {style_keys.get(value, '')})")
            btn.clicked.connect(lambda _checked=False, v=value: self.set_display_style(v))
            side_layout.addWidget(btn)
            self._style_buttons[value] = btn

        side_sep = QtWidgets.QFrame(self.viewer_side_bar)
        side_sep.setFrameShape(QtWidgets.QFrame.HLine)
        side_sep.setFrameShadow(QtWidgets.QFrame.Sunken)
        side_layout.addSpacing(4)
        side_layout.addWidget(side_sep)
        side_layout.addSpacing(4)

        self.lbl_view = QtWidgets.QLabel("视图:", self.viewer_side_bar)
        side_layout.addWidget(self.lbl_view)

        self._view_buttons = {}
        for value, label, key in VIEW_MODES:
            btn = QtWidgets.QPushButton(label, self.viewer_side_bar)
            btn.setFixedHeight(24)
            btn.setToolTip(f"{label} (快捷键 {key})")
            btn.clicked.connect(lambda _checked=False, v=value: self._set_view(v))
            side_layout.addWidget(btn)
            self._view_buttons[value] = btn

        side_layout.addStretch(1)
        self._update_style_buttons()
        self._update_view_buttons()

        viewer_row_layout.addWidget(self.viewer_side_bar)
        right_layout.addWidget(viewer_row, stretch=1)

        self.file_tree.setMinimumWidth(260)
        edit_container.setMinimumWidth(340)
        right_container.setMinimumWidth(500)

        self.main_splitter.addWidget(right_container)
        self.main_splitter.setSizes([280, 380, 780])
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 0)
        self.main_splitter.setStretchFactor(2, 1)

        main_layout.addWidget(self.main_splitter, stretch=1)

        # 3. 底部日志区
        bottom_widget = QtWidgets.QWidget(design_page)
        bottom_widget.setFixedHeight(82)
        bottom_layout = QtWidgets.QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(2)

        self.lbl_log = QtWidgets.QLabel("执行与调试日志", bottom_widget)
        bottom_layout.addWidget(self.lbl_log)

        self.log_box = QtWidgets.QPlainTextEdit(bottom_widget)
        self.log_box.setReadOnly(True)
        bottom_layout.addWidget(self.log_box)

        main_layout.addWidget(bottom_widget)

        # 4. 主窗口底部全局任务栏/状态栏 (跨所有标签页常驻，右下角为语言切换)
        status_bar = self.statusBar()
        status_bar.setSizeGripEnabled(False)
        status_bar.setFixedHeight(30)

        self.lbl_status = QtWidgets.QLabel("就绪", self)
        self.lbl_status.setContentsMargins(6, 0, 6, 0)
        status_bar.addWidget(self.lbl_status)

        self.loading_bar = QtWidgets.QProgressBar(self)
        self.loading_bar.setFixedSize(140, 12)
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setTextVisible(False)
        self.loading_bar.setVisible(False)
        status_bar.addWidget(self.loading_bar)

        # 语言切换常驻右下角任务栏
        status_bar.addPermanentWidget(lang_widget)

        # ---- 注册各 Tab：单个测试 | 批量测试 | 发布元件 | 发布设备 | 等级库管理 ----
        self.main_tabs.addTab(self._single_tab_holder, tr("tab_single_test", "单个测试"))
        self.main_tabs.addTab(self._batch_tab_holder, tr("tab_batch_test", "批量测试"))

        # 发布/管理页等首次切到该 Tab 再构造，不阻塞启动；占位容器保证 Tab 顺序与标题不变。
        self._page_holders = {}
        self._page_attrs = {}
        for idx, (attr, label_key, label_default) in enumerate(
            (
                ("publish_page", "tab_publish_component", "发布元件"),
                ("equipment_publish_page", "tab_publish_equipment", "发布设备"),
                ("spec_page", "tab_manage_spec", "等级库管理"),
            ),
            start=2,
        ):
            holder = QtWidgets.QWidget(self.main_tabs)
            holder_layout = QtWidgets.QVBoxLayout(holder)
            holder_layout.setContentsMargins(0, 0, 0, 0)
            holder_layout.setSpacing(0)
            self.main_tabs.addTab(holder, tr(label_key, label_default))
            self._page_holders[idx] = (attr, holder)
            self._page_attrs[idx] = attr
        self.main_tabs.currentChanged.connect(self._on_tab_changed)

    _PAGE_CLASSES = {
        "publish_page": ComponentPublishPage,
        "equipment_publish_page": EquipmentPublishPage,
        "spec_page": SpecManagerPage,
    }

    def _ensure_page(self, idx: int):
        """按需构造 Tab 页；返回已存在的页面（设计页或无此页时返回 None）。"""
        spec = self._page_holders.pop(idx, None)
        if spec is None:
            attr = self._page_attrs.get(idx)
            if attr is None:
                return None
            return getattr(self, attr, None)
        attr, holder = spec
        page = getattr(self, attr, None)
        if page is None:
            page = self._PAGE_CLASSES[attr](holder, scripts_root=self._page_scripts_root)
            holder.layout().addWidget(page)
            setattr(self, attr, page)
            if hasattr(page, "status_message"):
                page.status_message.connect(self._on_page_status)
        return page

    def _on_tab_changed(self, idx: int):
        """Tab 切换时共享挂载设计工作台或按需惰性加载业务页，防止双视口卡顿与闪退。"""
        if idx in (0, 1):
            self._apply_design_mode(idx)
            # 切回 3D 页：延后一拍，等 Qt 完成本帧布局/绘制后再同步视口
            QtCore.QTimer.singleShot(0, self._ensure_viewport_ready)
            return
        page = self._ensure_page(idx)
        if page is not None and hasattr(page, "ensure_loaded"):
            page.ensure_loaded()

    def closeEvent(self, event):
        """关窗前先停止各页后台任务，避免 QThread 在窗口析构后仍在运行导致闪退。"""
        self._closing = True
        self._build_queued = None
        self.stop_batch_test()
        if self._build_in_flight or self._batch_running:
            try:
                QtCore.QThreadPool.globalInstance().waitForDone(2500)
            except Exception:
                pass
        preview_proc = getattr(self, "_preview_proc", None)
        if preview_proc is not None and preview_proc.state() != QtCore.QProcess.NotRunning:
            try:
                preview_proc.kill()
                preview_proc.waitForFinished(1500)
            except Exception:
                pass
        viewport = getattr(self, "viewer_widget", None)
        if viewport is not None and hasattr(viewport, "shutdown"):
            try:
                viewport.shutdown()
            except Exception:
                pass
        for attr in ("publish_page", "equipment_publish_page", "spec_page"):
            page = getattr(self, attr, None)
            if page is not None and hasattr(page, "shutdown"):
                try:
                    page.shutdown()
                except Exception:
                    pass
        super(Plant3dPadAppWindow, self).closeEvent(event)

    def _scripts_root(self):
        """发布/管理页共用的脚本根目录。"""
        return get_default_scripts_dir()

    def _on_page_status(self, message: str):
        """各页操作结果都进窗口左下角任务栏，不跟当前 Tab 走。"""
        text = str(message or "").strip()
        if text:
            self.lbl_status.setText(text)

    def _begin_loading(self, message: str, done: int = None, total: int = None,
                       wait_cursor: bool = True):
        """开启底部任务状态栏与窗口 Loading；总量已知时显示确定进度百分比，未知时流动条。"""
        self.lbl_status.setText(message)
        if done is not None and total:
            self.loading_bar.setRange(0, 100)
            self.loading_bar.setValue(int(done * 100.0 / max(1, total)))
            self.loading_bar.setVisible(True)
            self.setWindowTitle("[%d%% %s] - %s" % (
                int(done * 100.0 / max(1, total)), message, tr("app_title")))
        else:
            self.loading_bar.setRange(0, 0)
            self.loading_bar.setVisible(True)
            self.setWindowTitle(f"[{message}] - {tr('app_title')}")
        if wait_cursor:
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)

    def _update_loading(self, message: str, done: int, total: int):
        """进行中更新：不重复压光标，只刷新进度。"""
        if total:
            self.lbl_status.setText(message)
            pct = int(done * 100.0 / max(1, total))
            self.loading_bar.setRange(0, 100)
            self.loading_bar.setValue(pct)
            self.setWindowTitle("[%d%% %s] - %s" % (pct, message, tr("app_title")))

    def _end_loading(self, message: str = "就绪"):
        """结束 Loading 指示并恢复状态栏与任务栏标题。"""
        self.loading_bar.setVisible(False)
        self.lbl_status.setText(message)
        script_tag = f" - {os.path.basename(self._current_script_path)}" if self._current_script_path else ""
        self.setWindowTitle(f"{tr('app_title')}{script_tag}")
        while QtWidgets.QApplication.overrideCursor() is not None:
            QtWidgets.QApplication.restoreOverrideCursor()

    def _setup_viewer(self):
        self.display = None
        self._pending_render = False

    def _configure_smooth_drawer(self, show_edges: bool = False):
        """配置视口着色：亮底深蓝灰粗边线、关等参线、高精度平滑曲面细分。"""
        if not self.display:
            return
        try:
            ctx = getattr(self.display, "Context", None)
            if ctx is not None and hasattr(ctx, "DefaultDrawer"):
                drawer = ctx.DefaultDrawer()
                if hasattr(drawer, "SetFaceBoundaryDraw"):
                    drawer.SetFaceBoundaryDraw(bool(show_edges))
                if show_edges and hasattr(drawer, "FaceBoundaryAspect"):
                    aspect = drawer.FaceBoundaryAspect()
                    # 深蓝灰 1.4px 实线，配合浅冷灰渐变底获得清晰的 CAD 轮廓层次
                    aspect.SetColor(Quantity_Color((0.10, 0.14, 0.20)))
                    aspect.SetWidth(1.4)
                    aspect.SetTypeOfLine(Aspect_TOL_SOLID)
                # 关闭曲面 UV 等参线，面上只保留真实棱线，消除“脏纹”
                if hasattr(drawer, "UIsoAspect"):
                    drawer.UIsoAspect().SetNumber(0)
                if hasattr(drawer, "VIsoAspect"):
                    drawer.VIsoAspect().SetNumber(0)
                if hasattr(drawer, "SetDeviationCoefficient"):
                    drawer.SetDeviationCoefficient(0.001)
                if hasattr(drawer, "SetDeviationAngle"):
                    drawer.SetDeviationAngle(0.15)
        except Exception:
            pass

    def _configure_view_antialiasing(self):
        """开启原生 OpenGL MSAA 抗锯齿与 HiDPI 逻辑分辨率密度。"""
        try:
            view = getattr(self.display, "View", None)
            if view is None or not hasattr(view, "ChangeRenderingParams"):
                return
            rp = view.ChangeRenderingParams()
            rp.NbMsaaSamples = 4
            rp.IsAntialiasingEnabled = True
            try:
                dpr = float(self.viewer_widget.devicePixelRatioF()) if hasattr(self.viewer_widget, "devicePixelRatioF") else 1.0
                if dpr > 0 and hasattr(rp, "Resolution"):
                    rp.Resolution = int(round(96.0 * dpr))
            except Exception:
                pass
        except Exception:
            pass

    def _configure_camera_and_helpers(self):
        """内置软件光栅视口默认正交投影并自带坐标轴指示，无需原生 OCC 相机配置。"""
        return

    def _ensure_display(self):
        if self.display is not None and getattr(self.viewer_widget, "_inited", False):
            return True
        if not self.viewer_widget.isVisible() or self.viewer_widget.width() <= 1:
            return False

        try:
            self.viewer_widget.InitDriver()
            if not getattr(self.viewer_widget, "_inited", False):
                self.display = None
                return False
            self.display = getattr(self.viewer_widget, "_display", None)
            if self.display is None:
                return False
            # 浅冷灰渐变底（(0.88,0.90,0.93) -> (0.96,0.97,0.98)），提升与深蓝灰边界线的对比度
            _set_view_background(self.display, [224, 230, 237], [245, 247, 250])
            self._configure_lights()

            # 原生 OpenGL 视口开启 MSAA + HiDPI 密度；软件回退视口自动忽略。
            self._configure_view_antialiasing()
            self._configure_smooth_drawer(show_edges=(self._display_style == "shaded_with_edges"))
            self._configure_camera_and_helpers()
            self.display.View_Iso()
            self._update_view_header()
            return True
        except Exception:
            return False

    def _configure_lights(self):
        """内置软件光栅视口已固定双方向主辅光路，无需原生 OCC 灯光配置。"""
        return

    def showEvent(self, event):
        super(Plant3dPadAppWindow, self).showEvent(event)
        if self._viewport_synced:
            return
        self._viewport_synced = True
        try:
            # 显式绑定 Windows 原生大图标 (48x48) 与小图标 (24x24) 到 HWND，确保任务栏高清无裁切
            if sys.platform == "win32":
                try:
                    import ctypes
                    hwnd = int(self.winId())
                    icon_path = os.path.join(os.path.dirname(__file__), "app_icon.ico")
                    if os.path.isfile(icon_path):
                        IMAGE_ICON = 1
                        LR_LOADFROMFILE = 0x00000010
                        hicon_big = ctypes.windll.user32.LoadImageW(0, icon_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                        hicon_small = ctypes.windll.user32.LoadImageW(0, icon_path, IMAGE_ICON, 24, 24, LR_LOADFROMFILE)
                        WM_SETICON = 0x0080
                        if hicon_big:
                            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
                        if hicon_small:
                            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
                except Exception:
                    pass

            self._apply_mode_splitter_sizes()
            # 关键：InitDriver / 首次渲染 / Repaint 都不能在 showEvent（Qt 正在
            # 处理显示与绘制）里同步执行——会与 GL 窗口的 backing store 冲突，
            # 触发 "QWidget::repaint: Recursive repaint detected" 与
            # "QBackingStore::endPaint() called with active painter"。
            self._viewport_init_retries = 0
            QtCore.QTimer.singleShot(0, self._ensure_viewport_ready)
            # Show variants.zip version in the status bar on first show.
            QtCore.QTimer.singleShot(200, self._show_variants_status)
        except Exception:
            pass

    def _ensure_viewport_ready(self):
        """在 paint 事件之外完成 3D 视口初始化；视口暂不可见时短暂重试。"""
        try:
            if self.display is not None:
                self._sync_viewport()
                return
            if not self._ensure_display():
                if getattr(self, "_viewport_init_retries", 0) < 40:
                    self._viewport_init_retries = getattr(self, "_viewport_init_retries", 0) + 1
                    QtCore.QTimer.singleShot(50, self._ensure_viewport_ready)
                return
            self._viewport_init_retries = 0
            if self._pending_render:
                self._pending_render = False
                self.run_and_render()
            else:
                self._sync_viewport()
        except Exception:
            pass

    def _sync_viewport(self):
        if self.display is None or not getattr(self.viewer_widget, "_inited", False):
            return
        try:
            self.display.View.MustBeResized()
            self.display.Repaint()
        except Exception:
            pass

    def _show_variants_status(self):
        """Display variants.zip path/version in the status bar on startup (only when idle)."""
        try:
            # Only update when the status bar still shows the initial ready message.
            # If a script has already run, do not overwrite its result.
            current = self.lbl_status.text()
            if current not in ("就绪", "Ready", "variants: (not found)") and current.startswith("variants"):
                return
            if current not in ("就绪", "Ready"):
                return
            from plant3d_manifold.runner.sandbox import get_variants_zip_info
            _zpath, _version, label = get_variants_zip_info()
            self.lbl_status.setText(label)
        except Exception:
            pass

    def _apply_mode_splitter_sizes(self):
        """按当前模式分配主分隔条宽度：单个测试隐藏目录树，批量测试三栏均衡显示。"""
        if self._design_mode == 0:
            self.main_splitter.setSizes([0, 480, 960])
        else:
            self.main_splitter.setSizes([300, 380, 760])

    def _mount_design_page(self, mode):
        """把唯一的工作台容器挂载到「单个测试」(0) 或「批量测试」(1) Tab 下。"""
        design_page = getattr(self, "_design_page", None)
        target_holder = self._batch_tab_holder if mode == 1 else self._single_tab_holder
        if design_page is None or target_holder is None:
            return
        if design_page.parent() is target_holder:
            return
        old_parent = design_page.parentWidget()
        if old_parent is not None and old_parent.layout() is not None:
            old_parent.layout().removeWidget(design_page)
        target_holder.layout().addWidget(design_page)
        design_page.setVisible(True)

    def _apply_design_mode(self, mode_idx=0):
        """应用单个测试(0) / 批量测试(1) 的布局、控件可见性与兼容按钮状态。"""
        mode = 1 if int(mode_idx or 0) == 1 else 0
        self._design_mode = mode
        is_batch = (mode == 1)

        self._mount_design_page(mode)

        if hasattr(self, "btn_mode_single"):
            self.btn_mode_single.blockSignals(True)
            self.btn_mode_single.setChecked(not is_batch)
            self.btn_mode_single.blockSignals(False)
        if hasattr(self, "btn_mode_batch"):
            self.btn_mode_batch.blockSignals(True)
            self.btn_mode_batch.setChecked(is_batch)
            self.btn_mode_batch.blockSignals(False)

        self.file_tree.setVisible(is_batch)
        if hasattr(self, "btn_new_script"):
            self.btn_new_script.setVisible(not is_batch)
        if hasattr(self, "btn_open_script"):
            self.btn_open_script.setVisible(not is_batch)

        self._apply_mode_splitter_sizes()
        QtCore.QTimer.singleShot(0, self._sync_viewport)

    def _switch_mode(self, mode_idx=0):
        """切换构件设计模式：0=单个测试，1=批量测试（同步顶层 Tab 索引）。"""
        mode = 1 if int(mode_idx or 0) == 1 else 0
        if hasattr(self, "main_tabs") and self.main_tabs.currentIndex() != mode:
            self.main_tabs.blockSignals(True)
            self.main_tabs.setCurrentIndex(mode)
            self.main_tabs.blockSignals(False)
        self._apply_design_mode(mode)

    def _on_code_text_changed(self):
        """编辑器内容变化时防抖自动解析参数，粘贴代码后即可在参数面板看到 @param。"""
        if getattr(self, "_suppress_code_parse", False):
            return
        self._code_parse_timer.start()

    def _on_parse_params(self):
        """手动点击“解析参数”按钮，立即解析当前编辑器源码中的 @param 与默认值。"""
        self._code_parse_timer.stop()
        count = self._parse_and_update_grid(preserve_values=True)
        if current_language() == "zh":
            self.lbl_status.setText(f"已解析 {count} 个参数")
        else:
            self.lbl_status.setText(f"Parsed {count} parameters")

    def _on_open_script(self):
        """单个测试模式下直接打开单个 .py 构件脚本。"""
        start_dir = (
            os.path.dirname(self._current_script_path)
            if self._current_script_path
            else self._page_scripts_root
        )
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "打开 Python 构件脚本" if current_language() == "zh" else "Open Python Component Script",
            start_dir,
            "Python 脚本 (*.py);;所有文件 (*.*)",
        )
        if file_path:
            self.load_script_file(file_path)

    def start_batch_test(self, paths=None):
        """一键批量测试目录树中所有（或当前过滤可见的）构件脚本。"""
        import threading

        if self._batch_running:
            return
        targets = list(paths) if paths is not None else self.file_tree.iter_script_paths(visible_only=True)
        if not targets:
            msg = "当前目录树中没有可测试的 .py 脚本。" if current_language() == "zh" else "No .py scripts to test."
            self.log_box.setPlainText(msg)
            self.lbl_status.setText(msg)
            return

        self._batch_run_id += 1
        run_id = self._batch_run_id
        self._batch_running = True
        self._batch_kind = "test"
        self._batch_passed = 0
        self._batch_failed = 0
        self._batch_total = len(targets)
        self._batch_cancel_event = threading.Event()

        self.file_tree.reset_test_statuses()
        self.file_tree.set_batch_running(True)
        self.file_tree.set_batch_summary(f"测试中: 0/{len(targets)} ...")
        self.log_box.setPlainText(f"开始批量测试，共 {len(targets)} 个脚本...\n")
        self._begin_loading(f"批量测试 0/{len(targets)}", done=0, total=len(targets), wait_cursor=False)

        task = _BatchTestTask(run_id, targets, self._batch_cancel_event)
        task.signals.item_started.connect(self._on_batch_item_started)
        task.signals.item_finished.connect(self._on_batch_item_finished)
        task.signals.batch_finished.connect(self._on_batch_finished)
        self._batch_tasks.add(task)
        QtCore.QThreadPool.globalInstance().start(task)

    def start_batch_images(self, out_dir=None, paths=None):
        """批量生成目录树中所有（或当前过滤可见的）脚本的四档规范预览图（按原相对路径保留子目录）。"""
        import threading

        if self._batch_running:
            return
        targets = list(paths) if paths is not None else self.file_tree.iter_script_paths(visible_only=True)
        if not targets:
            msg = "当前目录树中没有可生成预览图的 .py 脚本。" if current_language() == "zh" else "No .py scripts to render."
            self.log_box.setPlainText(msg)
            self.lbl_status.setText(msg)
            return

        source_root = getattr(self.file_tree, "_root_dir", "") or ""
        if not out_dir:
            default_out = source_root or self._page_scripts_root
            out_dir = QtWidgets.QFileDialog.getExistingDirectory(
                self,
                "选择四档预览图输出目录（按原相对路径保留子目录）"
                if current_language() == "zh"
                else "Select Output Directory for 4-Tier Previews",
                default_out,
            )
            if not out_dir:
                return

        self._batch_run_id += 1
        run_id = self._batch_run_id
        self._batch_running = True
        self._batch_kind = "images"
        self._batch_out_dir = out_dir
        self._batch_passed = 0
        self._batch_failed = 0
        self._batch_total = len(targets)
        self._batch_cancel_event = threading.Event()

        self.file_tree.reset_test_statuses()
        self.file_tree.set_batch_running(True)
        self.file_tree.set_batch_summary(f"生成四档图中: 0/{len(targets)} ...")
        self.log_box.setPlainText(
            f"开始批量生成四档规范预览图（640/200/64/32，保留原相对子目录），共 {len(targets)} 个脚本...\n"
            f"输出目录: {out_dir}\n"
        )
        self._begin_loading(f"生成四档图 0/{len(targets)}", done=0, total=len(targets), wait_cursor=False)

        task = _BatchImageTask(run_id, targets, source_root, out_dir, self._batch_cancel_event)
        task.signals.item_started.connect(self._on_batch_item_started)
        task.signals.item_finished.connect(self._on_batch_item_finished)
        task.signals.batch_finished.connect(self._on_batch_finished)
        self._batch_tasks.add(task)
        QtCore.QThreadPool.globalInstance().start(task)

    def stop_batch_test(self):
        """请求停止正在进行的批量测试或批量生图。"""
        if self._batch_cancel_event is not None:
            self._batch_cancel_event.set()

    def _on_batch_item_started(self, run_id, idx, total, py_path):
        if run_id != self._batch_run_id or getattr(self, "_closing", False):
            return
        label = "生成四档图" if getattr(self, "_batch_kind", "test") == "images" else "批量测试"
        self.file_tree.set_script_test_status(py_path, "running", f"{label} ({idx}/{total})...")
        self._update_loading(f"{label} ({idx}/{total}): {os.path.basename(py_path)}", idx - 1, total)

    def _on_batch_item_finished(self, run_id, idx, total, py_path, ok, summary, detail):
        if run_id != self._batch_run_id or getattr(self, "_closing", False):
            return
        if ok:
            self._batch_passed += 1
        else:
            self._batch_failed += 1
        self.file_tree.set_script_test_status(py_path, "pass" if ok else "fail", detail)
        tag = "[通过]" if ok else "[失败]"
        self.log_box.appendPlainText(f"{tag} ({idx}/{total}) {os.path.basename(py_path)} — {summary}")
        is_images = getattr(self, "_batch_kind", "test") == "images"
        verb = "已生成" if is_images else "已测"
        label = "生成四档图" if is_images else "批量测试"
        self.file_tree.set_batch_summary(
            f"{verb} {idx}/{total} | 成功 {self._batch_passed} | 失败 {self._batch_failed}"
            if is_images
            else f"已测 {idx}/{total} | 通过 {self._batch_passed} | 失败 {self._batch_failed}"
        )
        self._update_loading(
            f"{label} {idx}/{total} (成功 {self._batch_passed} / 失败 {self._batch_failed})"
            if is_images
            else f"批量测试 {idx}/{total} (通过 {self._batch_passed} / 失败 {self._batch_failed})",
            idx, total,
        )

    def _on_batch_finished(self, run_id, passed, failed, stopped):
        self._batch_tasks = {t for t in self._batch_tasks if getattr(t, "run_id", None) != run_id}
        if run_id != self._batch_run_id or getattr(self, "_closing", False):
            return
        self._batch_running = False
        self.file_tree.set_batch_running(False)
        is_images = getattr(self, "_batch_kind", "test") == "images"
        if is_images:
            prefix = "批量生成四档图已中止" if stopped else "批量生成四档图完成"
            summary = f"{prefix}：共 {passed + failed}/{self._batch_total}，成功 {passed}，失败 {failed}"
            out_dir = getattr(self, "_batch_out_dir", "")
            if out_dir:
                summary += f" | 输出: {out_dir}"
        else:
            prefix = "批量测试已中止" if stopped else "批量测试完成"
            summary = f"{prefix}：共 {passed + failed}/{self._batch_total}，通过 {passed}，失败 {failed}"
        self.file_tree.set_batch_summary(summary)
        self.log_box.appendPlainText("\n" + summary)
        self._end_loading(summary)

    def _wait_for_batch_idle(self, timeout_ms: int = 30000) -> bool:
        """阻塞等待批量测试后台任务完成（单测同步用）。"""
        if not self._batch_running:
            return True
        deadline = time.time() + (timeout_ms / 1000.0)
        while self._batch_running and time.time() < deadline:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.02)
        QtWidgets.QApplication.processEvents()
        return not self._batch_running

    def _on_tree_script_selected(self, py_path):
        self._begin_loading(f"正在切换脚本: {os.path.basename(py_path)}...")
        try:
            self.load_script_file(py_path)
            status, detail = self.file_tree.get_script_test_result(py_path)
            if status == "fail" and detail:
                self.log_box.setPlainText(f"[批量测试失败] {os.path.basename(py_path)}\n{detail}")
        finally:
            self._end_loading(self.lbl_status.text())

    def _on_tree_dir_changed(self, folder_path):
        """文件树切换根目录后，同步发布构件/发布设备两个 tab 的扫描目录。"""
        self._page_scripts_root = folder_path
        for page_attr in ("publish_page", "equipment_publish_page"):
            page = getattr(self, page_attr, None)
            if page is not None and hasattr(page, "set_scripts_root"):
                page.set_scripts_root(folder_path)

    _STYLE_KEYS = {
        QtCore.Qt.Key_W: "wireframe",
        QtCore.Qt.Key_S: "shaded",
        QtCore.Qt.Key_E: "shaded_with_edges",
        QtCore.Qt.Key_H: "hidden_line",
    }

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key_F5:
            self.run_and_render()
            event.accept()
            return
        if (event.modifiers() & QtCore.Qt.ControlModifier) and event.key() == QtCore.Qt.Key_S:
            self._on_save_script()
            event.accept()
            return
        if (event.modifiers() & QtCore.Qt.ControlModifier) and event.key() == QtCore.Qt.Key_N:
            self._on_new_script()
            event.accept()
            return

        focus = QtWidgets.QApplication.focusWidget()
        editing = isinstance(focus, (QtWidgets.QPlainTextEdit, QtWidgets.QLineEdit, QtWidgets.QTextEdit))
        if editing:
            super(Plant3dPadAppWindow, self).keyPressEvent(event)
            return

        for _value, _label, key in VIEW_MODES:
            if event.key() == getattr(QtCore.Qt, "Key_" + key):
                self._set_view(_value)
                event.accept()
                return
        if event.key() == QtCore.Qt.Key_0:
            self._set_view("fit")
            event.accept()
            return

        style = self._STYLE_KEYS.get(event.key())
        if style is not None:
            self.set_display_style(style)
            event.accept()
            return

        super(Plant3dPadAppWindow, self).keyPressEvent(event)

    @staticmethod
    def _style_index(style):
        for index, (value, _label) in enumerate(DISPLAY_STYLES):
            if value == style:
                return index
        return 0

    @staticmethod
    def _view_index(view):
        for index, (value, _label, _key) in enumerate(VIEW_MODES):
            if value == view:
                return index
        return 0

    def _view_label(self, view):
        for value, label, _key in get_view_modes():
            if value == view:
                return label
        return tr("view_iso")

    def _style_label(self, style):
        for value, label in get_display_styles():
            if value == style:
                return label
        return tr("style_shaded")

    def _toggle_code_editor(self):
        is_vis = self.code_editor.isVisible()
        self.code_editor.setVisible(not is_vis)
        if is_vis:
            self.btn_toggle_code.setText("展开源码 ▼" if current_language() == "zh" else "Expand Code ▼")
            self.edit_splitter.setSizes([1000, 26])
        else:
            self.btn_toggle_code.setText("收起源码 ▲" if current_language() == "zh" else "Collapse Code ▲")
            self.edit_splitter.setSizes([550, 450])

    def _set_language(self, code):
        set_current_language(code, persist=True)
        self.retranslate_ui()

    def _on_language_changed(self, index_or_code):
        if isinstance(index_or_code, str):
            code = index_or_code
        elif hasattr(self, "combo_lang") and self.combo_lang is not None:
            code = self.combo_lang.itemData(index_or_code)
        else:
            code = None
        if code:
            self._set_language(code)

    def retranslate_ui(self):
        script_tag = f" - {os.path.basename(self._current_script_path)}" if self._current_script_path else ""
        self.setWindowTitle(f"{tr('app_title')}{script_tag}")

        if not self._current_script_path:
            self.lbl_script_path.setText(tr("lbl_no_script"))
        else:
            self.lbl_script_path.setText(f"📄 {os.path.basename(self._current_script_path)}")

        if hasattr(self, "btn_mode_single"):
            self.btn_mode_single.setText(tr("mode_single", "单个测试"))
            self.btn_mode_single.setToolTip(tr("mode_single_tip", "单个脚本模式：输入或粘贴代码、解析参数、实时 3D 预览"))
        if hasattr(self, "btn_mode_batch"):
            self.btn_mode_batch.setText(tr("mode_batch", "批量测试"))
            self.btn_mode_batch.setToolTip(tr("mode_batch_tip", "批量目录模式：打开目录树查看源码与参数，一键测试所有脚本"))
        if hasattr(self, "btn_open_script"):
            self.btn_open_script.setText(tr("btn_open_script", "打开脚本..."))
        if hasattr(self, "btn_parse_params"):
            self.btn_parse_params.setText(tr("btn_parse_params", "解析参数"))
            self.btn_parse_params.setToolTip(tr("btn_parse_params_tip", "从当前编辑器代码重新解析 @param 与函数默认参数"))
        self.btn_save_code.setText(tr("btn_save_code"))
        self.btn_new_script.setText(tr("btn_new_script"))
        self.btn_new_script.setToolTip(tr("btn_new_script_tip"))
        self.btn_reload.setText(tr("btn_reload"))
        self.btn_csv.setText(tr("btn_preset"))
        self.btn_run.setText(tr("btn_run"))

        self.lbl_spec.setText(tr("lbl_spec"))
        self.btn_reset_defaults.setText(tr("btn_reset_defaults"))
        self.code_header.setText(tr("code_header", "Python 源码"))
        if hasattr(self, "btn_toggle_code"):
            is_vis = self.code_editor.isVisible()
            self.btn_toggle_code.setText(("收起源码 ▲" if is_vis else "展开源码 ▼") if current_language() == "zh" else ("Collapse Code ▲" if is_vis else "Expand Code ▼"))

        self.right_header.setText(tr("lbl_3d_model", "3D 视口"))
        self.lbl_style.setText(tr("lbl_style"))
        self.lbl_view.setText(tr("lbl_view"))
        self.btn_fit.setText(tr("btn_fit"))
        self.btn_dim_preview.setText(tr("btn_dim_preview"))
        self.btn_dim_preview.setToolTip(tr("btn_dim_preview_tip"))

        self.lbl_log.setText(tr("lbl_log_title"))
        if self.lbl_status.text() in ("就绪", "Ready"):
            self.lbl_status.setText(tr("status_ready"))

        style_keys = {
            "shaded": "S",
            "shaded_with_edges": "E",
            "hidden_line": "H",
            "wireframe": "W",
        }
        prefix = "快捷键 " if current_language() == "zh" else "Shortcut "
        for val, lbl in get_display_styles():
            btn = self._style_buttons.get(val)
            if btn is not None:
                btn.setText(lbl)
                btn.setToolTip(f"{lbl} ({prefix}{style_keys.get(val, '')})")
        self._update_style_buttons()

        for val, lbl, key in get_view_modes():
            btn = self._view_buttons.get(val)
            if btn is not None:
                btn.setText(lbl)
                btn.setToolTip(f"{lbl} ({prefix}{key})")
        self._update_view_buttons()

        self._update_view_header()

        if hasattr(self, "file_tree"):
            self.file_tree.retranslate_ui()
        if hasattr(self, "property_grid"):
            self.property_grid.retranslate_ui()

        # 业务页各自刷新文案（未实现 retranslate_ui 的页跳过）
        for attr in ("publish_page", "equipment_publish_page", "spec_page"):
            page = getattr(self, attr, None)
            if page is not None and hasattr(page, "retranslate_ui"):
                page.retranslate_ui()

        # Tab 标题：单个测试 | 批量测试 | 发布元件 | 发布设备 | 等级库管理
        if hasattr(self, "main_tabs"):
            self.main_tabs.setTabText(0, tr("tab_single_test", "单个测试"))
            self.main_tabs.setTabText(1, tr("tab_batch_test", "批量测试"))
            self.main_tabs.setTabText(2, tr("tab_publish_component", "发布元件"))
            self.main_tabs.setTabText(3, tr("tab_publish_equipment", "发布设备"))
            self.main_tabs.setTabText(4, tr("tab_manage_spec", "等级库管理"))

    def _update_style_buttons(self):
        for val, btn in getattr(self, "_style_buttons", {}).items():
            theme.style_widget(
                btn,
                theme.STYLE_SIDE_BTN_ACTIVE if val == self._display_style else theme.STYLE_SIDE_BTN,
            )

    def _update_view_buttons(self):
        for val, btn in getattr(self, "_view_buttons", {}).items():
            theme.style_widget(
                btn,
                theme.STYLE_SIDE_BTN_ACTIVE if val == self._current_view else theme.STYLE_SIDE_BTN,
            )

    def set_display_style(self, style):
        self._display_style = style
        self._update_style_buttons()
        self._apply_display_style()
        self._update_view_header()

    def _apply_display_style(self):
        if not self.display:
            return
        style = self._display_style
        context = getattr(self.display, "Context", None)
        try:
            if style == "wireframe":
                self._configure_smooth_drawer(show_edges=False)
                self.display.SetModeWireFrame()
            elif style == "hidden_line":
                self._configure_smooth_drawer(show_edges=False)
                self.display.SetModeHLR()
            else:
                show_edges = (style == "shaded_with_edges")
                self._configure_smooth_drawer(show_edges=show_edges)
                self.display.SetModeShaded()
                if context is not None:
                    for ais in self._ais_objects:
                        try:
                            if show_edges:
                                self._apply_edge_style(ais)
                                continue
                            drawer = ais.Attributes()
                            drawer.SetFaceBoundaryDraw(False)
                            ais.SetAttributes(drawer)
                            context.Redisplay(ais, False)
                        except Exception:
                            pass
            self.display.Repaint()
        except Exception:
            pass

    def _set_face_boundaries(self, enabled):
        self._configure_smooth_drawer(show_edges=bool(enabled))
        context = getattr(self.display, "Context", None)
        if context is not None:
            for ais in self._ais_objects:
                try:
                    context.Redisplay(ais, False)
                except Exception:
                    pass

    def _set_view(self, view_type, repaint=True):
        if view_type == "fit":
            if not self.display:
                return
            self.display.FitAll()
            if repaint:
                self.display.Repaint()
            return

        if view_type not in [value for value, _l, _k in VIEW_MODES]:
            return

        self._current_view = view_type
        self._update_view_buttons()

        if not self.display:
            return
        if view_type == "iso":
            self.display.View_Iso()
        elif view_type == "front":
            self.display.View_Front()
        elif view_type == "rear":
            self.display.View_Rear()
        elif view_type == "left":
            self.display.View_Left()
        elif view_type == "right":
            self.display.View_Right()
        elif view_type == "top":
            self.display.View_Top()
        elif view_type == "bottom":
            self.display.View_Bottom()
        self.display.FitAll()
        if repaint:
            self.display.Repaint()
        self._update_view_header()

    def _update_view_header(self):
        if not hasattr(self, "right_header"):
            return
        tag = "(平滑无网格着色)" if current_language() == "zh" else "(Smooth Shaded)"
        self.right_header.setText(
            f" {tr('lbl_3d_model')} · {self._view_label(self._current_view)} · {self._style_label(self._display_style)} {tag}"
        )

    def _clear_viewport(self):
        """彻底清除上一个脚本在视口和交互上下文中遗留的所有 3D 实体与 HLR 投影线。"""
        if self.display is not None:
            try:
                ctx = getattr(self.display, "Context", None)
                if ctx is not None:
                    ctx.RemoveAll(True)
                else:
                    self.display.EraseAll()
                if hasattr(self.display, "SetPorts"):
                    self.display.SetPorts([])
                self._ais_objects = []
                self._shapes = []
            except Exception:
                pass

    def load_script_file(self, path):
        if not os.path.exists(path):
            return
        self._clear_viewport()
        self._begin_loading(f"正在加载脚本 {os.path.basename(path)}...")
        try:
            with open(path, 'r', encoding='utf-8-sig') as f:
                code = f.read()
            self._current_script_path = path
            self.lbl_script_path.setText(os.path.basename(path))
            self.lbl_script_path.setToolTip(path)
            self._suppress_code_parse = True
            try:
                self.code_editor.setPlainText(code)
            finally:
                self._suppress_code_parse = False
            self._code_parse_timer.stop()

            auto_csv = os.path.splitext(path)[0] + ".csv"
            csv_notes = []
            if os.path.exists(auto_csv):
                try:
                    from ..catalog.model import audit_and_complete_csv
                    norm_path = path.replace("\\", "/").lower()
                    is_vendor_cache = "/system_defaults/" in norm_path
                    audit = audit_and_complete_csv(path, write=(not is_vendor_cache))
                    if audit["added_cols"] and audit["wrote"]:
                        csv_notes.append(f"CSV 已自动补齐 {len(audit['added_cols'])} 个真实 Plant 3D 字段: {', '.join(audit['added_cols'])}")
                    if audit["alias_warnings"]:
                        pairs = ", ".join(f"{o}->{n}" for o, n in audit["alias_warnings"])
                        csv_notes.append(f"检测到旧别名列（已兼容保留，建议改用标准名）: {pairs}")
                    if audit["duplicate_cols"]:
                        csv_notes.append(f"警告：CSV 存在重复列名: {', '.join(audit['duplicate_cols'])}")
                    if audit["blank_cols"]:
                        csv_notes.append(f"警告：CSV 存在空白表头列（第 {audit['blank_cols']} 列）")
                    if audit["unknown_cols"]:
                        csv_notes.append(f"提示：CSV 存在非参数/非标准列名，请核对是否拼写有误: {', '.join(audit['unknown_cols'])}")
                except Exception as exc:
                    csv_notes.append(f"CSV 列名检查失败: {exc}")
                self.load_csv_file(auto_csv)
            else:
                self.lbl_csv_path.setText("无预设表")
                self.lbl_csv_path.setToolTip(None)
                self._current_csv_path = None
                self._parse_and_update_grid()

            self.run_and_render()
            if csv_notes:
                prev_log = self.log_box.toPlainText().strip()
                msg = "\n".join(csv_notes)
                self.log_box.setPlainText((prev_log + "\n" + msg) if prev_log else msg)
        except Exception as e:
            self.log_box.setPlainText("加载脚本失败: " + str(e))
            self._end_loading("加载脚本失败")
        else:
            self._end_loading(self.lbl_status.text())

    def load_csv_file(self, path):
        if not os.path.exists(path):
            return
        try:
            self._presets.clear()
            self.preset_combo.blockSignals(True)
            self.preset_combo.clear()

            with open(path, 'r', encoding='utf-8-sig') as f:
                lines = [line.strip() for line in f if line.strip()]

            if lines:
                header = [c.strip() for c in lines[0].split(',')]
                for line in lines[1:]:
                    cells = [c.strip() for c in line.split(',')]
                    if len(cells) >= 2 and any(any(ch.isdigit() for ch in c) for c in cells):
                        name = cells[0]
                        row_dict = {header[i]: (cells[i] if i < len(cells) else '') for i in range(len(header))}
                        summary = ", ".join([f"{k}={v}" for k, v in list(row_dict.items())[1:4] if v])
                        display_text = f"{name}  [{summary}]" if summary else name
                        self._presets.append({'name': name, 'display': display_text, 'values': row_dict})
                        self.preset_combo.addItem(display_text, row_dict)

            self.preset_combo.blockSignals(False)
            self._current_csv_path = path
            self.lbl_csv_path.setText(os.path.basename(path))
            self.lbl_csv_path.setToolTip(path)

            self._parse_and_update_grid()
            if self._presets:
                self.preset_combo.blockSignals(True)
                self.preset_combo.setCurrentIndex(0)
                self.preset_combo.blockSignals(False)
                self.property_grid.set_values(self._presets[0]['values'])
        except Exception as e:
            self.log_box.setPlainText("加载 CSV 失败: " + str(e))

    @staticmethod
    def _parse_params_from_code(code):
        """优先用 AST 解析 @activate 主函数的 @param 装饰器与默认值，语法未写完时回退正则。"""
        import ast

        param_list = []
        if not code or not code.strip():
            return param_list

        meta_keys = {"TooltipShort", "TooltipLong", "Ask4Dist", "Value", "Type", "Name", "EnumValues"}

        def _const_str(node):
            if isinstance(node, ast.Constant):
                return "" if node.value is None else str(node.value)
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
                return "-" + str(node.operand.value)
            if isinstance(node, ast.Name):
                return node.id
            return ""

        try:
            tree = ast.parse(code)
            entry_fn = None
            fallback_fn = None
            for node in tree.body:
                if not isinstance(node, ast.FunctionDef):
                    continue
                has_activate = any(
                    (isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "activate")
                    or (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "activate")
                    or (isinstance(d, ast.Name) and d.id == "activate")
                    for d in node.decorator_list
                )
                if has_activate:
                    entry_fn = node
                    break
                if node.args.args and node.args.args[0].arg == "s" and not node.name.startswith("_"):
                    fallback_fn = node
            target_fn = entry_fn or fallback_fn

            if target_fn is not None:
                defaults_map = {}
                args = target_fn.args.args
                defaults = target_fn.args.defaults
                offset = len(args) - len(defaults)
                for idx, d_node in enumerate(defaults):
                    arg_name = args[offset + idx].arg
                    defaults_map[arg_name] = _const_str(d_node)

                seen = set()
                for dec in target_fn.decorator_list:
                    if not isinstance(dec, ast.Call):
                        continue
                    dec_name = dec.func.id if isinstance(dec.func, ast.Name) else (
                        dec.func.attr if isinstance(dec.func, ast.Attribute) else ""
                    )
                    if dec_name != "param":
                        continue
                    p_name = ""
                    p_type = "LENGTH"
                    tooltip = ""
                    long_desc = ""
                    explicit_val = None
                    for kw in dec.keywords:
                        if kw.arg is None:
                            continue
                        if kw.arg == "Name":
                            p_name = _const_str(kw.value)
                        elif kw.arg == "Type":
                            p_type = _const_str(kw.value) or p_type
                        elif kw.arg == "TooltipShort":
                            tooltip = _const_str(kw.value)
                        elif kw.arg == "TooltipLong":
                            long_desc = _const_str(kw.value)
                        elif kw.arg == "Value":
                            explicit_val = _const_str(kw.value)
                        elif kw.arg not in meta_keys and not p_name:
                            p_name = kw.arg
                            p_type = _const_str(kw.value) or "LENGTH"
                    if p_name and p_name not in seen:
                        seen.add(p_name)
                        default_val = defaults_map.get(p_name, explicit_val if explicit_val is not None else "0.0")
                        param_list.append({
                            "name": p_name,
                            "type": p_type,
                            "tooltip": tooltip,
                            "tooltip_long": long_desc,
                            "default": default_val,
                        })

                # 若脚本未写 @param，但入口函数有带默认值的参数，也自动解析出来便于直接调参预览
                if not param_list:
                    for arg in args[1:]:
                        if arg.arg in defaults_map and arg.arg not in seen:
                            seen.add(arg.arg)
                            param_list.append({
                                "name": arg.arg,
                                "type": "LENGTH",
                                "tooltip": "",
                                "tooltip_long": "",
                                "default": defaults_map[arg.arg],
                            })
                return param_list
        except SyntaxError:
            pass

        # 语法不完整时的正则兜底
        for m_param in re.finditer(r'@param\s*\((.*?)\)', code, re.S):
            inner = m_param.group(1)
            m = re.match(r'\s*([A-Za-z0-9_]+)\s*=\s*([A-Za-z0-9_]+)', inner)
            if m:
                p_name, p_type = m.group(1), m.group(2)
                tooltip = ""
                long_desc = ""
                m_tt = re.search(r'TooltipShort\s*=\s*[uU]?["\']([^"\']+)["\']', inner)
                if m_tt:
                    tooltip = m_tt.group(1)
                m_ttl = re.search(r'TooltipLong\s*=\s*[uU]?["\']([^"\']+)["\']', inner)
                if m_ttl:
                    long_desc = m_ttl.group(1)
                param_list.append({
                    'name': p_name,
                    'type': p_type,
                    'tooltip': tooltip,
                    'tooltip_long': long_desc,
                    'default': '0.0',
                })

        all_defs = list(re.finditer(r'def\s+([A-Za-z0-9_]+)\s*\((.*?)\):', code, re.S))
        m_def = None
        for cand in all_defs:
            if not cand.group(1).startswith('_'):
                m_def = cand
        if m_def is None and all_defs:
            m_def = all_defs[-1]
        if m_def:
            args_str = m_def.group(2)
            for part in args_str.split(','):
                if '=' in part:
                    k, v = part.split('=', 1)
                    k = k.strip()
                    v = v.strip()
                    if len(v) >= 2 and v[0] in ('u', 'U') and v[1] in ('"', "'"):
                        v = v[1:]
                    v = v.strip('"').strip("'")
                    for p in param_list:
                        if p['name'] == k:
                            p['default'] = v
        return param_list

    def _parse_and_update_grid(self, preserve_values=False):
        code = self.code_editor.toPlainText()
        old_values = self.property_grid.get_values() if preserve_values else {}
        param_list = self._parse_params_from_code(code)
        self.property_grid.load_parameters(param_list)
        if preserve_values and old_values:
            kept = {k: v for k, v in old_values.items() if k in self.property_grid._param_rows and v != ""}
            if kept:
                self.property_grid.set_values(kept)
        return len(param_list)

    _SHAPE_CACHE_LIMIT = 4

    @staticmethod
    def _build_signature(script_path, code, values):
        """参数签名：脚本 + 源码 + 参数值，任一变化才需要重新 CSG。"""
        return (
            script_path or "",
            len(code),
            hash(code),
            tuple(sorted((str(k), str(v)) for k, v in values.items())),
        )

    def _cache_shape_result(self, signature, payload):
        if signature in self._shape_cache:
            self._shape_cache_order.remove(signature)
        self._shape_cache[signature] = payload
        self._shape_cache_order.append(signature)
        while len(self._shape_cache_order) > self._SHAPE_CACHE_LIMIT:
            oldest = self._shape_cache_order.pop(0)
            self._shape_cache.pop(oldest, None)

    def run_and_render(self, force=False):
        if not self._ensure_display():
            self._pending_render = True
            return

        code = self.code_editor.toPlainText()
        if not code.strip():
            self.log_box.setPlainText("编辑器中无代码。")
            self._end_loading("无代码")
            return

        if self._code_parse_timer.isActive() or not self.property_grid.get_values():
            self._code_parse_timer.stop()
            self._parse_and_update_grid(preserve_values=True)

        values = self.property_grid.get_values()
        filename_base = ""
        if self._current_script_path:
            filename_base = os.path.splitext(os.path.basename(self._current_script_path))[0]
        signature = self._build_signature(self._current_script_path, code, values)

        # 参数没变时直接复用几何结果；F5 / “运行建模”仍可强制重建。
        if not force and signature in self._shape_cache:
            self._build_queued = None
            self._begin_loading("命中几何缓存，正在重绘视口...")
            self._apply_built_shapes(*self._shape_cache[signature], cached=True)
            return

        if self._build_in_flight:
            # 已有构建在跑：只保留最新一次请求，避免排队堆积。
            self._build_queued = (code, filename_base, values, signature)
            self.lbl_status.setText("正在后台建模，参数变更已排队...")
            return

        self._start_model_build(code, filename_base, values, signature)

    def _start_model_build(self, code, filename_base, values, signature):
        self._build_generation += 1
        generation = self._build_generation
        self._build_in_flight = True
        # 后台建模期间界面仍可交互，不抢占鼠标光标
        self._begin_loading("正在后台运行模型并计算 CSG 几何拓扑...", wait_cursor=False)

        task = _ModelBuildTask(generation, signature, code, filename_base, values)
        task.signals.finished.connect(self._on_model_built)
        task.signals.failed.connect(self._on_model_failed)
        self._build_tasks.add(task)
        QtCore.QThreadPool.globalInstance().start(task)

    def _on_model_built(self, payload):
        generation, signature, entry_name, shapes, session, elapsed = payload
        self._build_tasks = {
            t for t in self._build_tasks if getattr(t, "generation", None) != generation
        }
        if generation != self._build_generation or getattr(self, "_closing", False):
            self._drain_build_queue()
            return
        self._build_in_flight = False
        self._cache_shape_result(signature, (entry_name, shapes, session, elapsed))
        self._apply_built_shapes(entry_name, shapes, session, elapsed, cached=False)
        self._drain_build_queue()

    def _on_model_failed(self, payload):
        generation, _signature, err = payload
        self._build_tasks = {
            t for t in self._build_tasks if getattr(t, "generation", None) != generation
        }
        if generation != self._build_generation or getattr(self, "_closing", False):
            self._drain_build_queue()
            return
        self._build_in_flight = False
        self.log_box.setPlainText("执行失败:\n" + str(err))
        self._end_loading("执行出错")
        self._drain_build_queue()

    def _drain_build_queue(self):
        queued = self._build_queued
        self._build_queued = None
        if queued is None or getattr(self, "_closing", False):
            return
        code, filename_base, values, signature = queued
        self._start_model_build(code, filename_base, values, signature)

    def _wait_for_build_idle(self, timeout_ms: int = 15000) -> bool:
        """阻塞等待后台建模完成（测试 / 导出前同步用）。"""
        if not self._build_in_flight and self._build_queued is None:
            return True
        try:
            QtCore.QThreadPool.globalInstance().waitForDone(timeout_ms)
        except Exception:
            return False
        QtWidgets.QApplication.processEvents()
        return not self._build_in_flight and self._build_queued is None

    def _apply_built_shapes(self, entry_name, shapes, session, elapsed, cached=False):
        """把建模结果送到视口（只在 GUI 线程执行）。"""
        try:
            self._shapes = list(shapes)
            if not shapes:
                self.log_box.setPlainText(f"脚本 {entry_name} 执行完毕，但未产生任何 3D 实体！")
                self._end_loading("未产生实体")
                return

            # 预先配置 Drawer（避免显示后再二次 Redisplay 触发重复网格剖分卡顿）
            show_edges = (self._display_style == "shaded_with_edges")
            self._configure_smooth_drawer(show_edges=show_edges)

            # 释放上一轮实体，避免外形堆叠
            try:
                if hasattr(self.display, "Context") and self.display.Context is not None:
                    self.display.EraseAll()
                    for ais in self._ais_objects:
                        try:
                            self.display.Context.Remove(ais, False)
                        except Exception:
                            pass
                else:
                    self.display.EraseAll()
            except Exception:
                pass
            self._ais_objects = []
            steel_gray = _solid_color(VIEWPORT_FACE_RGB)

            for sp in shapes:
                shape = sp.shape if hasattr(sp, 'shape') else sp
                if shape and not shape.IsNull():
                    rgb = getattr(sp, "color", None) or getattr(shape, "color", None)
                    shape_color = _solid_color(rgb) if rgb is not None else steel_gray
                    ais_list = self.display.DisplayShape(
                        shape, update=False,
                        color=shape_color, transparency=0.0,
                    )
                    if ais_list is None:
                        continue
                    self._ais_objects.extend(ais_list)
                    if show_edges:
                        for ais in ais_list:
                            self._apply_edge_style(ais)

            if self._display_style == "wireframe":
                self.display.SetModeWireFrame()
            elif self._display_style == "hidden_line":
                self.display.SetModeHLR()
            else:
                self.display.SetModeShaded()

            if hasattr(self.display, "SetPorts"):
                self.display.SetPorts(getattr(session, "ports", None) or [])
                if hasattr(self, "btn_ports") and hasattr(self.display, "SetShowPorts"):
                    self.display.SetShowPorts(self.btn_ports.isChecked())

            self._set_view(self._current_view, repaint=True)
            self._update_view_header()

            tag = "（缓存）" if cached else ""
            msg = (
                f"已成功生成 {len(shapes)} 个有效 3D 实体。\n"
                f"入口函数: {entry_name}  |  端口数: {len(session.ports)}  |  标注尺寸数: {len(session.grips)}\n"
                f"CSG 建模与平滑着色耗时{tag}: {elapsed*1000:.1f}ms"
            )
            self.log_box.setPlainText(msg)
            self._end_loading(f"{entry_name} 渲染完成 ({elapsed*1000:.1f}ms)")
        except Exception:
            err = traceback.format_exc()
            self.log_box.setPlainText("显示失败:\n" + err)
            self._end_loading("显示出错")

    def _on_toggle_ports(self, checked):
        if self.display is not None and hasattr(self.display, "SetShowPorts"):
            self.display.SetShowPorts(bool(checked))
        if hasattr(self, "viewer_widget") and self.viewer_widget is not None:
            self.viewer_widget.update()

    def _apply_edge_style(self, ais):
        drawer = ais.Attributes()
        drawer.SetFaceBoundaryDraw(True)
        aspect = drawer.FaceBoundaryAspect()
        aspect.SetColor(_solid_color(Quantity_NOC_BLACK))
        aspect.SetWidth(EDGE_LINE_WIDTH)
        aspect.SetTypeOfLine(Aspect_TOL_SOLID)
        ais.SetAttributes(drawer)
        context = getattr(self.display, "Context", None)
        if context is not None:
            context.Redisplay(ais, False)

    def _on_save_script(self):
        if not self._current_script_path:
            file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "保存 Python 构件脚本", "pyscripts", "Python 脚本 (*.py)"
            )
            if not file_path:
                return
            self._current_script_path = file_path
        try:
            with open(self._current_script_path, "w", encoding="utf-8") as fp:
                fp.write(self.code_editor.toPlainText())
            self._parse_and_update_grid()
            self.lbl_status.setText(f"已保存: {os.path.basename(self._current_script_path)}")
        except Exception as exc:
            self.log_box.appendPlainText("保存失败: " + str(exc))

    def _on_new_script(self):
        """新建空白脚本：清空脚本路径、参数、源码、日志与视口，便于直接粘贴测试。"""
        from .i18n import tr
        if self.code_editor.toPlainText().strip():
            answer = QtWidgets.QMessageBox.question(
                self,
                tr("new_script_title"),
                tr("new_script_confirm"),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No,
            )
            if answer != QtWidgets.QMessageBox.Yes:
                return

        self._build_queued = None
        self._build_generation += 1
        self._current_script_path = None
        self._current_csv_path = None
        self._presets.clear()

        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.blockSignals(False)
        self.lbl_csv_path.setText(tr("lbl_no_preset"))
        self.lbl_csv_path.setToolTip(None)

        self._suppress_code_parse = True
        try:
            self.code_editor.setPlainText("")
        finally:
            self._suppress_code_parse = False
        self._code_parse_timer.stop()
        self.property_grid.load_parameters([])
        self.log_box.clear()
        self._clear_viewport()

        self.file_tree.tree.blockSignals(True)
        self.file_tree.tree.clearSelection()
        self.file_tree.tree.setCurrentItem(None)
        self.file_tree.tree.blockSignals(False)

        self.retranslate_ui()
        self.lbl_status.setText(tr("status_blank_script"))

    def _on_show_manual(self):
        """在默认浏览器中打开独立 GUI 离线使用手册。"""
        base = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(base, "gui_manual.html"),
            os.path.join(base, "..", "..", "src", "P3dPyPad", "Resources", "user_manual.html"),
        ]
        target = next((os.path.abspath(p) for p in candidates if os.path.isfile(p)), "")
        if not target:
            QtWidgets.QMessageBox.information(
                self,
                "使用手册",
                "未找到离线使用手册 (gui_manual.html)。\n在线文档：https://github.com/zly258/P3dPyPad",
            )
            return
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(target))

    def _on_show_about(self):
        """打开"关于"对话框（项目地址 / 许可证 / 作者 / 邮箱 / 打赏）。"""
        from .about_dialog import AboutDialog

        AboutDialog(self, controller=getattr(self, "_notice_controller", None)).exec()

    def _on_show_preview(self):
        """异步调用真实 OCCT 离屏视口生成当前构件的高清着色+边线轴测 PNG。"""
        import json
        import tempfile
        from ..catalog.model import inspect_script

        code_text = self.code_editor.toPlainText()
        out_dir = os.path.join(tempfile.gettempdir(), "p3d_occ_live_preview")
        os.makedirs(out_dir, exist_ok=True)

        temp_script = None
        if self._current_script_path and os.path.isfile(self._current_script_path):
            target_script = self._current_script_path
        elif code_text.strip():
            # 单个测试模式下直接粘贴未保存的代码也允许一键生成高清轴测预览
            temp_script = os.path.join(out_dir, "_unsaved_preview.py")
            with open(temp_script, "w", encoding="utf-8") as fp:
                fp.write(code_text)
            target_script = temp_script
        else:
            QtWidgets.QMessageBox.information(self, "提示", "请先选择一个构件脚本或粘贴代码。")
            return

        job = inspect_script(target_script, auto_generate_sizes=True)
        values = self.property_grid.get_values()
        call_params = {}
        for k, v in values.items():
            try:
                call_params[k] = float(v)
            except Exception:
                call_params[k] = v

        param_text = json.dumps(call_params, ensure_ascii=False)
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        if getattr(sys, "frozen", False):
            program = sys.executable
            args = ["--render-preview", target_script,
                    "--output-dir", out_dir, "--params-json", param_text]
        else:
            program = sys.executable
            args = ["-u", "-m", "plant3d_manifold", "--render-preview", target_script,
                    "--output-dir", out_dir, "--params-json", param_text]

        proc = QtCore.QProcess(self)
        proc.setProcessChannelMode(QtCore.QProcess.SeparateChannels)
        proc.setWorkingDirectory(root)
        env = QtCore.QProcessEnvironment.systemEnvironment()
        old_path = env.value("PYTHONPATH", "")
        env.insert("PYTHONPATH", root + (os.pathsep + old_path if old_path else ""))
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("PYTHONUNBUFFERED", "1")
        proc.setProcessEnvironment(env)
        self._preview_proc = proc
        proc.finished.connect(
            lambda code, _status: self._on_preview_finished(proc, code, job))
        proc.errorOccurred.connect(lambda _err: self._on_preview_error(proc))
        self._begin_loading("正在用原生 OCCT 视口生成高清轴测预览图...")
        proc.start(program, args)

    def _on_preview_error(self, proc):
        if proc is not self._preview_proc or getattr(proc, "_p3d_error_reported", False):
            return
        proc._p3d_error_reported = True
        self._end_loading("预览生成失败")
        QtWidgets.QMessageBox.warning(self, "生成轴测预览图失败", "预览渲染子进程启动失败。")

    def _on_preview_finished(self, proc, exit_code, job):
        if proc is not self._preview_proc or getattr(proc, "_p3d_error_reported", False):
            return
        import json

        out_text = bytes(proc.readAllStandardOutput()).decode("utf-8", "replace")
        err_text = bytes(proc.readAllStandardError()).decode("utf-8", "replace")
        paths = {}
        hd_path = ""
        for line in out_text.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue
            if isinstance(data, dict):
                if data.get("hd"):
                    hd_path = str(data["hd"])
                raw_paths = data.get("paths")
                if isinstance(raw_paths, dict):
                    for key, value in raw_paths.items():
                        try:
                            paths[int(key)] = value
                        except (TypeError, ValueError):
                            pass

        img_640 = paths.get(640, "")
        img_200 = paths.get(200, "")
        if exit_code != 0 or (
            not (img_640 and os.path.isfile(img_640))
            and not (img_200 and os.path.isfile(img_200))
        ):
            self._end_loading("预览生成失败")
            detail = err_text.strip()[-1500:] or out_text.strip()[-1500:] \
                or ("渲染子进程退出代码 %s" % exit_code)
            QtWidgets.QMessageBox.warning(self, "生成轴测预览图失败", detail)
            return

        if hd_path and os.path.isfile(hd_path):
            paths["hd"] = hd_path
        self._end_loading("已生成 Plant 3D 四档轴测预览图 (640/200/64/32)")
        self._show_preview_dialog(job, paths)

    def _show_preview_dialog(self, job, paths):
        import shutil

        stem = job["stem"]
        img_640 = paths.get(640, "")
        img_200 = paths.get(200, "")
        img_64 = paths.get(64, "")
        img_32 = paths.get(32, "")
        img_hd = paths.get("hd", "")

        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(f"Plant 3D 轴测预览（640 HLR 标注 & 200/64/32 着色）— {stem}")
        dlg.resize(740, 790)
        root_lay = QtWidgets.QVBoxLayout(dlg)

        tabs = QtWidgets.QTabWidget(dlg)
        tab_save_specs = []
        dpr = max(1.0, float(dlg.devicePixelRatioF()))

        def _render_pixmap(file_path: str, max_px: int):
            raw_pix = QtGui.QPixmap(file_path)
            if raw_pix.isNull():
                return raw_pix, 0, 0
            w, h = raw_pix.width(), raw_pix.height()
            if max(w, h) > max_px:
                pix = raw_pix.scaled(
                    int(max_px * dpr), int(max_px * dpr),
                    QtCore.Qt.KeepAspectRatio,
                    QtCore.Qt.SmoothTransformation,
                )
                pix.setDevicePixelRatio(dpr)
                return pix, w, h
            return raw_pix, w, h

        # Tab 0: Plant 3D 官方 640×640 HLR 消隐线 + 参数名标注图 (<STEM>_640.png)
        if img_640 and os.path.isfile(img_640):
            scroll = QtWidgets.QScrollArea(tabs)
            scroll.setWidgetResizable(True)
            scroll.setAlignment(QtCore.Qt.AlignCenter)
            lbl = QtWidgets.QLabel(scroll)
            lbl.setAlignment(QtCore.Qt.AlignCenter)
            theme.style_widget(lbl, theme.STYLE_PREVIEW_WHITE)
            pix, w, h = _render_pixmap(img_640, 640)
            lbl.setPixmap(pix)
            scroll.setWidget(lbl)
            tabs.addTab(scroll, f"640 标注图 ({stem}_640.png · {w}×{h})")
            tab_save_specs.append((img_640, f"{stem}_640.png"))

        # Tab 1: Plant 3D 官方 200 / 64 / 32 着色缩略图组 (<STEM>_200.png 等)
        if img_200 and os.path.isfile(img_200):
            shaded_tab = QtWidgets.QWidget(tabs)
            shaded_lay = QtWidgets.QVBoxLayout(shaded_tab)
            shaded_lay.setAlignment(QtCore.Qt.AlignCenter)
            shaded_lay.setSpacing(14)

            cards_row = QtWidgets.QHBoxLayout()
            cards_row.setAlignment(QtCore.Qt.AlignCenter)
            cards_row.setSpacing(24)
            for sz, fpath in ((200, img_200), (64, img_64), (32, img_32)):
                if not fpath or not os.path.isfile(fpath):
                    continue
                card = QtWidgets.QVBoxLayout()
                card.setAlignment(QtCore.Qt.AlignCenter)
                card.setSpacing(6)
                img_lbl = QtWidgets.QLabel(shaded_tab)
                img_lbl.setAlignment(QtCore.Qt.AlignCenter)
                theme.style_widget(img_lbl, theme.STYLE_PREVIEW_CARD)
                img_lbl.setPixmap(QtGui.QPixmap(fpath))
                card.addWidget(img_lbl, alignment=QtCore.Qt.AlignCenter)
                cap = QtWidgets.QLabel(f"{stem}_{sz}.png ({sz}×{sz})", shaded_tab)
                cap.setAlignment(QtCore.Qt.AlignCenter)
                theme.style_widget(cap, theme.STYLE_CAPTION)
                card.addWidget(cap)
                cards_row.addLayout(card)
            shaded_lay.addLayout(cards_row)

            if img_hd and os.path.isfile(img_hd):
                hd_lbl = QtWidgets.QLabel(shaded_tab)
                hd_lbl.setAlignment(QtCore.Qt.AlignCenter)
                theme.style_widget(hd_lbl, theme.STYLE_PREVIEW_HD)
                hd_pix, hw, hh = _render_pixmap(img_hd, 360)
                hd_lbl.setPixmap(hd_pix)
                shaded_lay.addWidget(hd_lbl, alignment=QtCore.Qt.AlignCenter)
                hd_cap = QtWidgets.QLabel(f"高清着色参考 ({hw}×{hh})", shaded_tab)
                hd_cap.setAlignment(QtCore.Qt.AlignCenter)
                theme.style_widget(hd_cap, theme.STYLE_CAPTION_SMALL)
                shaded_lay.addWidget(hd_cap)

            tabs.addTab(shaded_tab, f"200/64/32 着色图 ({stem}_200.png)")
            tab_save_specs.append((img_200, f"{stem}_200.png"))

        root_lay.addWidget(tabs, stretch=1)

        btn_row = QtWidgets.QHBoxLayout()
        lbl_hint = QtWidgets.QLabel(
            f"Plant 3D 发布命名：{stem}_640.png / _200.png / _64.png / _32.png", dlg
        )
        theme.style_widget(lbl_hint, theme.STYLE_CAPTION)
        btn_row.addWidget(lbl_hint)
        btn_row.addStretch()

        btn_export_all = QtWidgets.QPushButton("导出四档发布图 (640/200/64/32)...", dlg)
        btn_export_all.setFixedHeight(28)

        def _export_all_tiers():
            default_dir = (
                os.path.dirname(self._current_script_path)
                if self._current_script_path and os.path.isfile(self._current_script_path)
                else ""
            )
            dst_dir = QtWidgets.QFileDialog.getExistingDirectory(
                dlg, "选择导出目录（按 Plant 3D 官方四档命名保存）", default_dir
            )
            if not dst_dir:
                return
            exported = []
            for sz in (640, 200, 64, 32):
                src = paths.get(sz, "")
                if src and os.path.isfile(src):
                    fname = f"{stem}_{sz}.png"
                    shutil.copy2(src, os.path.join(dst_dir, fname))
                    exported.append(fname)
            if exported:
                QtWidgets.QMessageBox.information(
                    dlg,
                    "导出成功",
                    f"已按 Plant 3D 规范导出 {len(exported)} 张预览图到：\n{dst_dir}\n\n"
                    + "\n".join(exported),
                )

        btn_export_all.clicked.connect(_export_all_tiers)
        btn_row.addWidget(btn_export_all)

        btn_save = QtWidgets.QPushButton("保存当前图 PNG...", dlg)
        btn_save.setFixedHeight(28)

        def _save_current():
            idx = tabs.currentIndex()
            if not (0 <= idx < len(tab_save_specs)):
                return
            src_file, default_name = tab_save_specs[idx]
            if not src_file or not os.path.isfile(src_file):
                return
            default_dir = (
                os.path.dirname(self._current_script_path)
                if self._current_script_path and os.path.isfile(self._current_script_path)
                else ""
            )
            default_path = os.path.join(default_dir, default_name) if default_dir else default_name
            dst, _ = QtWidgets.QFileDialog.getSaveFileName(
                dlg, "保存 Plant 3D 预览图", default_path, "PNG 图片 (*.png)"
            )
            if dst:
                shutil.copy2(src_file, dst)

        btn_save.clicked.connect(_save_current)
        btn_row.addWidget(btn_save)

        btn_close = QtWidgets.QPushButton("关闭", dlg)
        btn_close.setFixedHeight(28)
        btn_close.clicked.connect(dlg.accept)
        btn_row.addWidget(btn_close)
        root_lay.addLayout(btn_row)

        dlg.exec()

    def _on_reload_script(self):
        if self._current_script_path and os.path.exists(self._current_script_path):
            self.load_script_file(self._current_script_path)

    def _on_select_csv(self):
        start_dir = os.path.dirname(self._current_script_path) if self._current_script_path else get_default_scripts_dir()
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择 CSV 预设表", start_dir, "CSV 规格表 (*.csv);;所有文件 (*.*)"
        )
        if file_path:
            self.load_csv_file(file_path)

    def _on_clear_csv(self):
        self._presets.clear()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.blockSignals(False)
        self.lbl_csv_path.setText("无预设表")
        self.lbl_csv_path.setToolTip(None)
        self._current_csv_path = None

    def _on_preset_changed(self, idx):
        if 0 <= idx < len(self._presets):
            self.property_grid.set_values(self._presets[idx]['values'])
            self.run_and_render()

    def _on_reset_defaults(self):
        self.property_grid.reset_defaults()
        self.run_and_render()
