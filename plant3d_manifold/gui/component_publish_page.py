# -*- coding: utf-8 -*-
"""发布构件与元件库管理合并页：
将自定义构件脚本发布到 CustomScripts 并加入任意选定元件库 (.pcat/.acat)，
支持新建元件库、自动检索全部或指定元件库的真实入库情况（含多库归属），
以及从指定元件库或全部元件库中移除构件。
"""

import os
import subprocess
import sys
from typing import Dict, List, Optional

from PySide6 import QtCore, QtGui, QtWidgets

from ..catalog import inventory
from ..catalog.audit import audit_publish_paths
from ..catalog.manager import (
    clear_catalog_caches,
    create_user_catalog,
    load_catalog_config,
    remove_item_from_all_catalogs,
    remove_item_from_catalog,
    save_catalog_config,
)
from ..catalog.model import inspect_script, iter_scripts
from ..catalog.policies import bucket_jobs_by_target, get_domain_policy
from ..catalog.publish import REGISTER_HINT
from .content_dir_box import ContentDirBox
from .i18n import tr, group_label
from .library_tree_view import (
    LibraryDetailPanel,
    LibraryFilterTree,
    LibraryTreeModel,
    LibraryTreeView,
)
from .page_layout import make_action_bar, make_action_button
from .progress import ThreadTask
from .preview_update_process import PreviewUpdateProcess
from .publish_audit_dialog import PublishAuditDialog, has_audit_findings
from .publish_process import PublishProcess
from .size_detail_dialog import SizeDetailDialog
from .thumbnails import clear_thumbnail_cache, show_image_preview_dialog


def get_standard_component_types():
    return [
        ("ALL", tr("type_all", "全部类型 (ALL)")),
        ("Support", tr("type_support", "支吊架 (Support)")),
        ("Elbow", tr("type_elbow", "弯头 (Elbow)")),
        ("Tee", tr("type_tee", "三通 (Tee)")),
        ("Reducer", tr("type_reducer", "异径管 (Reducer)")),
        ("Cross", tr("type_cross", "四通 (Cross)")),
        ("Valve", tr("type_valve", "阀门 (Valve)")),
        ("Flange", tr("type_flange", "法兰 (Flange)")),
        ("Blind", tr("type_blind", "盲板 (Blind)")),
        ("Cap", tr("type_cap", "管帽/封头 (Cap)")),
        ("Instrument", tr("type_instrument", "仪表 (Instrument)")),
        ("Pipe", tr("type_pipe", "管段/管道 (Pipe)")),
    ]


def _ask_new_catalog(parent):
    """弹窗输入新元件库名称与库格式（.pcat / .acat），不限制业务领域。"""
    dlg = QtWidgets.QDialog(parent)
    dlg.setWindowTitle("新建元件库")
    dlg.setMinimumWidth(380)

    lay = QtWidgets.QVBoxLayout(dlg)
    lay.setSpacing(8)

    form = QtWidgets.QFormLayout()
    form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)

    txt_name = QtWidgets.QLineEdit(dlg)
    txt_name.setPlaceholderText("例如：MyPipingCatalog 或 MySupports")
    form.addRow("元件库名称:", txt_name)

    combo_kind = QtWidgets.QComboBox(dlg)
    combo_kind.addItem(".pcat（元件库）", "piping")
    combo_kind.addItem(".acat（支吊架 / 辅助元件库）", "support")
    form.addRow("文件格式:", combo_kind)

    lay.addLayout(form)

    hint = QtWidgets.QLabel(
        "新建后保存在 CPak Common 目录，不限定构件类型，任意构件均可发布加入。", dlg)
    hint.setWordWrap(True)
    hint.setObjectName("actionHint")
    lay.addWidget(hint)

    btns = QtWidgets.QDialogButtonBox(
        QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel, dlg)
    btns.accepted.connect(dlg.accept)
    btns.rejected.connect(dlg.reject)
    lay.addWidget(btns)

    txt_name.setFocus()
    if dlg.exec() != QtWidgets.QDialog.Accepted:
        return None
    name = txt_name.text().strip()
    if not name:
        return None
    # 若用户手动输入了 .acat / .pcat 后缀，优先尊重用户输入的后缀
    low = name.lower()
    kind = combo_kind.currentData() or "piping"
    if low.endswith(".acat"):
        kind = "support"
    elif low.endswith(".pcat") and kind == "support":
        kind = "piping"
    return name, kind


class ComponentPublishPage(QtWidgets.QWidget):
    """合并后的「发布构件与元件库管理」页。

    - 发布：把勾选的构件脚本部署到 CustomScripts 并写入目标元件库（不碰等级库）。
    - 检索：自动检索 CPak Common 下全部 .pcat/.acat，或筛选查看指定单个元件库。
    - 管理：真实显示每个构件加入了哪些元件库（支持多库），支持从指定库移除或从全部库移除。
    """

    status_message = QtCore.Signal(str)

    def __init__(self, parent=None, scripts_root="", content_dir=None, lazy_load=True):
        super(ComponentPublishPage, self).__init__(parent)
        self._scripts_root = scripts_root
        self._extra_script_paths: List[str] = []  # 用户通过“添加脚本...”临时加入的独立脚本
        self._metadata_overrides: Dict[str, str] = {}  # 用户人工填写的工程属性覆盖项（留空沿用 CSV 原值）
        self._cfg = load_catalog_config()
        if content_dir:
            self._cfg["content_dir"] = content_dir
        self._items: List[dict] = []          # 合并后的全部构件条目（工作区 + 已部署自定义构件）
        self._visible_items: List[dict] = []  # 当前过滤后表格中展示的条目
        self._catalog_index: Dict[str, List[dict]] = {}  # stem_upper -> [catalog membership dicts]
        self._custom_py_stems: set = set()
        self._checked_stems: set = set()      # 跨过滤保留的勾选状态 (stem_upper)
        self._filling_table = False
        self._scan_task = None
        self._scan_gen = 0
        self._publish_task = None
        self._preview_task = None
        self._remove_task = None
        self._audit_task = None
        self._pending_publish = None
        self._inventory = {}
        self._spec_index = {}
        self._active_filter = ("all", None)
        self._search_timer = QtCore.QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(200)
        self._search_timer.timeout.connect(self._fill_table)
        self._loaded = False
        self._setup_ui()
        if not lazy_load:
            self.ensure_loaded()

    def ensure_loaded(self):
        if not self._loaded:
            self._refresh_catalog_combos()
            self.reload_scripts()

    def set_scripts_root(self, root_dir: str):
        """同步文件树当前浏览目录：立即重扫脚本列表。"""
        root_dir = root_dir or ""
        if not root_dir or root_dir == self._scripts_root:
            return
        self._scripts_root = root_dir
        self._checked_stems.clear()
        if hasattr(self, "txt_scripts_dir"):
            self.txt_scripts_dir.setText(root_dir)
        if self._loaded:
            self.reload_scripts()

    def _setup_ui(self):
        box = QtWidgets.QVBoxLayout(self)
        box.setContentsMargins(8, 8, 8, 8)
        box.setSpacing(6)

        # 1. CPak Common 目录配置行
        row = QtWidgets.QHBoxLayout()
        self.lbl_content_dir = QtWidgets.QLabel(tr("cat_lbl_content_dir", "CPak Common 目录:"), self)
        self.lbl_content_dir.setFixedWidth(120)
        self.lbl_content_dir.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        row.addWidget(self.lbl_content_dir)

        self.txt_content = ContentDirBox(self._cfg.get("content_dir", ""), self)
        self.txt_content.editingFinished.connect(self._on_content_changed)
        row.addWidget(self.txt_content, stretch=1)

        self.btn_browse = QtWidgets.QPushButton(tr("tree_btn_browse", "浏览..."), self)
        self.btn_browse.setFixedSize(65, 26)
        self.btn_browse.clicked.connect(self._browse_content)
        row.addWidget(self.btn_browse)
        box.addLayout(row)

        # 1b. 脚本来源目录行（支持切换任意本地脚本目录，或直接添加单个/多个 .py 脚本）
        src_row = QtWidgets.QHBoxLayout()
        src_row.setSpacing(6)
        self.lbl_scripts_dir = QtWidgets.QLabel("构件脚本目录:", self)
        self.lbl_scripts_dir.setFixedWidth(120)
        self.lbl_scripts_dir.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        src_row.addWidget(self.lbl_scripts_dir)

        self.txt_scripts_dir = QtWidgets.QLineEdit(self._scripts_root or "", self)
        self.txt_scripts_dir.setFixedHeight(26)
        self.txt_scripts_dir.setPlaceholderText("选择包含自定义构件 .py 脚本的目录...")
        self.txt_scripts_dir.editingFinished.connect(self._on_scripts_dir_edited)
        src_row.addWidget(self.txt_scripts_dir, stretch=1)

        self.btn_browse_scripts = QtWidgets.QPushButton("浏览...", self)
        self.btn_browse_scripts.setFixedSize(65, 26)
        self.btn_browse_scripts.clicked.connect(self._browse_scripts_dir)
        src_row.addWidget(self.btn_browse_scripts)

        self.btn_add_scripts = QtWidgets.QPushButton("添加脚本...", self)
        self.btn_add_scripts.setFixedHeight(26)
        self.btn_add_scripts.setToolTip("从任意位置选择单个或多个 .py 构件脚本加入发布列表")
        self.btn_add_scripts.clicked.connect(self._add_extra_scripts)
        src_row.addWidget(self.btn_add_scripts)

        self.chk_only_scripts_dir = QtWidgets.QCheckBox("仅显示当前目录脚本", self)
        self.chk_only_scripts_dir.setChecked(True)
        self.chk_only_scripts_dir.setToolTip(
            "仅显示上方「构件脚本目录」（及手动添加脚本）中的构件，"
            "隐藏 CPak Common 其他元件库的无关构件；取消勾选可查看全部已部署构件"
        )
        self.chk_only_scripts_dir.toggled.connect(self._on_only_scripts_dir_toggled)
        src_row.addWidget(self.chk_only_scripts_dir)
        box.addLayout(src_row)

        # 2. 检索范围 + 目标元件库 + 新建元件库（不再包含等级库）
        dest = QtWidgets.QHBoxLayout()
        dest.setSpacing(6)

        self.lbl_scope = QtWidgets.QLabel("检索范围:", self)
        self.lbl_scope.setFixedWidth(120)
        self.lbl_scope.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        dest.addWidget(self.lbl_scope)

        self.combo_scope = QtWidgets.QComboBox(self)
        self.combo_scope.setFixedHeight(26)
        self.combo_scope.setMinimumWidth(210)
        self.combo_scope.setToolTip("自动检索全部元件库，或仅查看指定单个元件库内的构件")
        self.combo_scope.currentIndexChanged.connect(self._fill_table)
        dest.addWidget(self.combo_scope, stretch=1)

        self.lbl_catalog = QtWidgets.QLabel("目标元件库:", self)
        dest.addWidget(self.lbl_catalog)

        self.combo_catalog = QtWidgets.QComboBox(self)
        self.combo_catalog.setFixedHeight(26)
        self.combo_catalog.setMinimumWidth(220)
        self.combo_catalog.setToolTip("发布加入或按库移除时操作的目标元件库（不限制构件类型）")
        self.combo_catalog.currentIndexChanged.connect(self._on_target_catalog_changed)
        dest.addWidget(self.combo_catalog, stretch=1)

        self.btn_new_catalog = QtWidgets.QPushButton("新建元件库", self)
        self.btn_new_catalog.setFixedHeight(26)
        self.btn_new_catalog.clicked.connect(self._new_catalog)
        dest.addWidget(self.btn_new_catalog)

        box.addLayout(dest)

        # 3. 过滤与勾选工具栏
        tools = QtWidgets.QHBoxLayout()
        tools.setSpacing(6)

        self.lbl_type = QtWidgets.QLabel(tr("cat_lbl_domain", "构件分类:"), self)
        tools.addWidget(self.lbl_type)

        self.filter_box = QtWidgets.QComboBox(self)
        self.filter_box.setFixedHeight(26)
        self._populate_type_combo()
        self.filter_box.currentIndexChanged.connect(self._fill_table)
        tools.addWidget(self.filter_box)

        self.btn_check_all = QtWidgets.QPushButton(tr("pub_btn_check_all", "全选"), self)
        self.btn_check_all.setFixedHeight(26)
        self.btn_check_all.clicked.connect(self._check_all_visible)
        tools.addWidget(self.btn_check_all)

        self.btn_check_none = QtWidgets.QPushButton(tr("pub_btn_check_none", "全不选"), self)
        self.btn_check_none.setFixedHeight(26)
        self.btn_check_none.clicked.connect(self._check_none)
        tools.addWidget(self.btn_check_none)

        self.btn_check_invert = QtWidgets.QPushButton(tr("pub_btn_check_invert", "反选"), self)
        self.btn_check_invert.setFixedHeight(26)
        self.btn_check_invert.clicked.connect(self._check_invert)
        tools.addWidget(self.btn_check_invert)

        self.btn_check_unpublished = QtWidgets.QPushButton("勾选未加入目标库", self)
        self.btn_check_unpublished.setFixedHeight(26)
        self.btn_check_unpublished.setToolTip("勾选当前列表中尚未加入上方所选「目标元件库」的构件")
        self.btn_check_unpublished.clicked.connect(self._check_unpublished)
        tools.addWidget(self.btn_check_unpublished)

        self.txt_search = QtWidgets.QLineEdit(self)
        self.txt_search.setFixedHeight(26)
        self.txt_search.setPlaceholderText("实时搜索构件名、说明或已加入的元件库名...")
        self.txt_search.textChanged.connect(lambda _text: self._search_timer.start())
        tools.addWidget(self.txt_search, stretch=1)

        self.btn_reload = QtWidgets.QPushButton(tr("pub_btn_reload", "重新检索"), self)
        self.btn_reload.setFixedHeight(26)
        self.btn_reload.clicked.connect(self._force_reload)
        tools.addWidget(self.btn_reload)

        self.lbl_count = QtWidgets.QLabel("", self)
        tools.addWidget(self.lbl_count)
        box.addLayout(tools)

        # 4. 操作栏：发布/加入目标元件库 + 从目标元件库移除 + 从全部元件库移除
        action_bar = make_action_bar()
        self.lbl_action_hint = QtWidgets.QLabel(
            "发布时写入 CustomScripts 并加入所选目标元件库（不改动等级库）；移除仅删库内记录，保留脚本。", self)
        self.lbl_action_hint.setObjectName("actionHint")
        action_bar.addWidget(self.lbl_action_hint)
        action_bar.addStretch()

        self.lbl_checked = QtWidgets.QLabel("", self)
        action_bar.addWidget(self.lbl_checked)

        self.btn_open_csv = make_action_button("打开 CSV", min_width=92)
        self.btn_open_csv.setToolTip("打开当前选中（或首个勾选）构件的同名 .csv 规格表（打开前自动无损补齐 14 个真实 Plant 3D EngineeringItems 列名）")
        self.btn_open_csv.clicked.connect(self._open_selected_csv)
        action_bar.addWidget(self.btn_open_csv)

        self.btn_run = make_action_button("发布并加入所选元件库", primary=True, min_width=155)
        self.btn_run.setToolTip("将勾选构件发布到 CustomScripts 并加入上方选中的目标元件库")
        self.btn_run.clicked.connect(self._publish)
        action_bar.addWidget(self.btn_run)

        self.btn_update_previews = make_action_button("只更新脚本预览图", min_width=130)
        self.btn_update_previews.setToolTip(
            "仅为勾选构件重新生成 32/64/200/640 预览图到 CustomScripts（不写入元件库、不复制脚本）")
        self.btn_update_previews.clicked.connect(self._update_previews_only)
        action_bar.addWidget(self.btn_update_previews)

        self.btn_remove_selected = make_action_button("从所选元件库移除", min_width=130)
        self.btn_remove_selected.setToolTip("仅从上方选中的目标元件库中移除勾选构件（其他库保留）")
        self.btn_remove_selected.clicked.connect(self._remove_from_selected_catalog)
        action_bar.addWidget(self.btn_remove_selected)

        self.btn_remove_all = make_action_button("从全部元件库移除", danger=True, min_width=130)
        self.btn_remove_all.setToolTip("从 CPak Common 下全部 .pcat/.acat 元件库中移除勾选构件")
        self.btn_remove_all.clicked.connect(self._remove_from_all_catalogs)
        action_bar.addWidget(self.btn_remove_all)

        box.addLayout(action_bar)

        # 5. 主区域：左侧筛选树 + 中间树表（真实数据） + 右侧详情面板
        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal, self)
        self.filter_tree = LibraryFilterTree(splitter)
        self.filter_tree.setMinimumWidth(180)
        self.filter_tree.setMaximumWidth(280)
        self.filter_tree.filter_changed.connect(self._on_filter_changed)

        self.model = LibraryTreeModel(checked_stems=self._checked_stems, parent=self)
        self.model.set_row_loader(self._row_loader)
        self.model.checked_changed.connect(self._update_checked_label)
        self.tree_view = LibraryTreeView(self.model, splitter)
        self.tree_view.doubleClicked.connect(self._on_tree_double_clicked)
        self.tree_view.selectionModel().currentRowChanged.connect(self._on_current_changed)
        self.tree_view.customContextMenuRequested.connect(self._on_tree_context_menu)

        self.detail_panel = LibraryDetailPanel(splitter)
        self.detail_panel.set_row_loader(self._row_loader)
        self.detail_panel.setMinimumWidth(260)
        splitter.addWidget(self.filter_tree)
        splitter.addWidget(self.tree_view)
        splitter.addWidget(self.detail_panel)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 760, 300])
        box.addWidget(splitter, stretch=1)

        # 6. 操作日志
        self.log = QtWidgets.QPlainTextEdit(self)
        self.log.setFixedHeight(85)
        self.log.setReadOnly(True)
        box.addWidget(self.log)

        self._refresh_catalog_combos()

    # ---- 目录与元件库下拉框 ----

    def _content_dir(self) -> str:
        return self.txt_content.text().strip()

    def _list_catalogs(self, content_dir: str) -> List[tuple]:
        """扫描 CPak Common 下的全部 .pcat / .acat 元件库文件。"""
        if not content_dir or not os.path.isdir(content_dir):
            return []
        found = []
        seen = set()
        scan_dirs = [content_dir]
        nested = os.path.join(content_dir, "CPak Common")
        if os.path.isdir(nested) and os.path.normcase(os.path.abspath(nested)) != os.path.normcase(os.path.abspath(content_dir)):
            scan_dirs.append(nested)
        for d in scan_dirs:
            try:
                names = sorted(os.listdir(d))
            except OSError:
                continue
            for fn in names:
                if not fn.lower().endswith((".pcat", ".acat")):
                    continue
                full = os.path.join(d, fn)
                if not (os.path.isfile(full) and os.path.getsize(full) > 0):
                    continue
                norm = os.path.normcase(os.path.abspath(full))
                if norm in seen:
                    continue
                seen.add(norm)
                found.append((fn, full))
        return found

    def _refresh_catalog_combos(self, select_target_path: str = ""):
        """刷新「检索范围」与「目标元件库」下拉框。"""
        content_dir = self._content_dir()
        catalogs = self._list_catalogs(content_dir)

        prev_scope = self.combo_scope.currentData() if self.combo_scope.count() > 0 else ""
        prev_target = select_target_path or (self.combo_catalog.currentData() if self.combo_catalog.count() > 0 else "")
        saved_pref = self._cfg.get("piping_catalog") or "P3dPyPadCustom.pcat"

        self.combo_scope.blockSignals(True)
        self.combo_scope.clear()
        self.combo_scope.addItem("全部构件（自动检索全部元件库）", "")
        self.combo_scope.addItem("未加入当前目标元件库", "__NOT_IN_TARGET__")
        self.combo_scope.addItem("已加入当前目标元件库", "__IN_TARGET__")
        self.combo_scope.addItem("未加入任何元件库", "__UNPUBLISHED__")
        for fn, full in catalogs:
            self.combo_scope.addItem(f"仅看指定库: {fn}", full)
        idx_scope = self.combo_scope.findData(prev_scope)
        self.combo_scope.setCurrentIndex(idx_scope if idx_scope >= 0 else 0)
        self.combo_scope.blockSignals(False)

        self.combo_catalog.blockSignals(True)
        self.combo_catalog.clear()
        for fn, full in catalogs:
            self.combo_catalog.addItem(fn, full)
        if prev_target:
            idx = self.combo_catalog.findData(prev_target)
            if idx >= 0:
                self.combo_catalog.setCurrentIndex(idx)
        if self.combo_catalog.currentIndex() < 0 and self.combo_catalog.count() > 0:
            idx_pref = self.combo_catalog.findText(saved_pref)
            if idx_pref < 0:
                idx_pref = self.combo_catalog.findText("P3dPyPadCustom.pcat")
            if idx_pref < 0:
                idx_pref = self.combo_catalog.findText("CustomParts Metric Catalog.pcat")
            if idx_pref < 0:
                # 避免默认落到 Actuator Catalog.acat 等执行机构库，优先选择任意 .pcat 元件库
                for i in range(self.combo_catalog.count()):
                    if self.combo_catalog.itemText(i).lower().endswith(".pcat"):
                        idx_pref = i
                        break
            self.combo_catalog.setCurrentIndex(idx_pref if idx_pref >= 0 else 0)
        self.combo_catalog.blockSignals(False)
        self._update_action_hint()

    def _on_target_catalog_changed(self):
        self._update_action_hint()
        if self._loaded:
            self._fill_table()

    def _is_in_target_catalog(self, stem_upper: str) -> bool:
        target_path = self.combo_catalog.currentData() or ""
        if not target_path:
            return False
        target_norm = os.path.normcase(os.path.abspath(target_path))
        cats = self._catalog_index.get(stem_upper) or []
        return any(
            os.path.normcase(os.path.abspath(c["catalog_path"])) == target_norm
            for c in cats
        )

    def _on_scripts_dir_edited(self):
        folder = self.txt_scripts_dir.text().strip()
        if folder and os.path.isdir(folder) and folder != self._scripts_root:
            self._scripts_root = folder
            self._checked_stems.clear()
            self.reload_scripts()

    def _browse_scripts_dir(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "选择自定义构件脚本目录", self.txt_scripts_dir.text() or self._scripts_root)
        if folder:
            self.txt_scripts_dir.setText(folder)
            self._scripts_root = folder
            self._checked_stems.clear()
            self.reload_scripts()

    def _on_only_scripts_dir_toggled(self, _checked: bool):
        if self._loaded:
            self._rebuild_filter_tree()
            self._fill_table()

    def _items_for_current_view(self, scope=None, filter_key=None) -> List[dict]:
        """按「仅显示当前目录脚本」开关裁剪基础条目集，避免混入其他元件库的无关构件。"""
        if not self._items:
            return []
        only_dir = hasattr(self, "chk_only_scripts_dir") and self.chk_only_scripts_dir.isChecked()
        has_dir = bool((self._scripts_root or "").strip() or self._extra_script_paths)
        if not only_dir or not has_dir:
            return list(self._items)
        # 用户显式按某个具体元件库查看（含「已加入当前目标元件库」或点击左侧某库节点）时不遮蔽该库成员
        if scope == "__IN_TARGET__" or (scope and not str(scope).startswith("__")):
            return list(self._items)
        if filter_key == "catalog":
            return list(self._items)
        return [it for it in self._items if it.get("source") == "workspace"]

    def _add_extra_scripts(self):
        files, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self, "选择要添加的构件脚本", self._scripts_root or "",
            "Python 构件脚本 (*.py);;所有文件 (*.*)")
        if not files:
            return
        added = 0
        existing = {os.path.normcase(os.path.abspath(p)) for p in self._extra_script_paths}
        for fp in files:
            norm = os.path.normcase(os.path.abspath(fp))
            if norm not in existing:
                self._extra_script_paths.append(fp)
                existing.add(norm)
                added += 1
        if added:
            self.log.appendPlainText(f"已添加 {added} 个独立脚本到发布列表。")
            self.reload_scripts()

    def _update_action_hint(self):
        cat_name = self.combo_catalog.currentText().strip()
        if not cat_name:
            self.lbl_action_hint.setText(
                "未找到元件库文件，请先选择有效的 CPak Common 目录或点击「新建元件库」。"
            )
            return
        cat_lower = cat_name.lower()
        if cat_lower == "nozzle catalog.acat":
            extra = "（专域库：仅接收 Group=Nozzle 设备管嘴/人孔/手孔；其他域将按规则自动分流）"
        elif cat_lower == "actuator catalog.acat":
            extra = "（专域库：仅接收 Group=Actuator/ValveActuator 执行机构；其他域将按规则自动分流）"
        elif cat_lower.endswith(".acat"):
            extra = "（支吊架/专域 .acat 库；配管或管嘴将按域策略自动分流）"
        else:
            extra = "（发布将写入 CustomScripts 并加入该库；管嘴/执行机构/支吊架等专域将自动分流至对应库）"
        self.lbl_action_hint.setText(f"当前目标元件库：{cat_name}{extra}")

    def _populate_type_combo(self):
        cur_data = self.filter_box.currentData() if self.filter_box.count() > 0 else "ALL"
        self.filter_box.blockSignals(True)
        self.filter_box.clear()

        known_codes = set()
        for code, name in get_standard_component_types():
            known_codes.add(code.lower())
            self.filter_box.addItem(name, code)

        for item in self._items:
            grp = (item.get("group") or "").strip()
            if grp and grp.lower() not in known_codes and grp.lower() != "equipment":
                known_codes.add(grp.lower())
                self.filter_box.addItem(f"{grp} (自定义类型)", grp)

        idx = self.filter_box.findData(cur_data)
        self.filter_box.setCurrentIndex(idx if idx >= 0 else 0)
        self.filter_box.blockSignals(False)

    # ---- 后台扫描：工作区脚本 + CustomScripts + 真实全元件库成员索引 ----

    def _force_reload(self):
        clear_catalog_caches()
        inventory.clear_inventory_caches(clear_inspect=True)
        self._refresh_catalog_combos()
        self.reload_scripts()

    def reload_scripts(self):
        """后台扫描工作区脚本、CustomScripts 与全部元件库的真实入库状态。"""
        if self._scan_task is not None and self._scan_task.is_running():
            self._scan_task.cancel()
        self._scan_gen += 1
        gen = self._scan_gen
        self.lbl_count.setText(tr("pub_loading", "正在检索脚本与元件库..."))
        self.btn_reload.setEnabled(False)
        root = self._scripts_root
        extra_paths = list(self._extra_script_paths)
        content = self._content_dir()
        project_spec_dir = ""
        try:
            cfg = load_catalog_config()
            project_spec_dir = cfg.get("project_spec_dir", "") or ""
        except Exception:
            project_spec_dir = ""
        self._scan_task = ThreadTask(
            lambda progress, token: self._scan_worker(
                root, extra_paths, content, project_spec_dir, gen, progress, token),
            parent=self, name="component-catalog-scan")
        self._scan_task.progress.connect(self._on_scan_progress)
        self._scan_task.finished.connect(self._on_scan_finished)
        self._scan_task.failed.connect(self._on_scan_failed)
        self._scan_task.start()

    def _scan_worker(self, root, extra_paths, content, project_spec_dir, gen, progress, token):
        def _on_progress(msg):
            if token is not None:
                token.check()
            progress(str(msg))
        inv = inventory.build_inventory(
            content, scripts_root=root, extra_paths=extra_paths,
            project_spec_dir=project_spec_dir, on_progress=_on_progress, token=token)
        token.check()
        return gen, inv

    def _on_scan_progress(self, payload):
        text = payload[0] if isinstance(payload, tuple) else str(payload)
        self.lbl_count.setText(text)
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(text)

    def _on_scan_finished(self, payload):
        gen, inv = payload
        if gen != self._scan_gen:
            return
        self._scan_task = None
        self.btn_reload.setEnabled(True)
        self._loaded = True
        self._inventory = inv or {}
        self._items = list(self._inventory.get("items") or [])
        self._catalog_index = self._inventory.get("catalog_index") or {}
        self._custom_py_stems = set((self._inventory.get("custom_py_map") or {}).keys())
        self._spec_index = self._inventory.get("spec_index") or {}
        self._populate_type_combo()
        self._active_filter = ("all", None)
        self._rebuild_filter_tree()
        self._fill_table()
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText("元件库检索完成")

    def _on_scan_failed(self, detail):
        self._scan_task = None
        self.btn_reload.setEnabled(True)
        self.lbl_count.setText("检索失败")
        self.log.appendPlainText("检索失败:\n" + detail)

    # ---- 过滤、分组与树表渲染 ----

    def _matches_type(self, item: dict, wanted: str) -> bool:
        if not wanted or wanted == "ALL":
            return True
        grp = (item.get("group") or "").strip().lower()
        w = wanted.lower()
        if grp == w or w in grp:
            return True
        if w == "support" and item.get("domain") == "support":
            return True
        return False

    def _row_loader(self, item):
        source = item.get("_row_source") or ""
        if source:
            return inventory.rows_for_tree(source, item.get("stem") or "", limit=500)
        return []

    def _on_filter_changed(self, key, value):
        self._active_filter = (key or "all", value)
        self._fill_table()

    def _rebuild_filter_tree(self):
        content = self._content_dir()
        all_items = self._items
        items = self._items_for_current_view()
        cats_count = {}
        for it in items:
            g = (it.get("group") or "Other").strip() or "Other"
            cats_count[g] = cats_count.get(g, 0) + 1
        cat_items = [
            {"key": "category", "value": g, "label": group_label(g), "count": cats_count[g]}
            for g in sorted(cats_count, key=lambda x: x.upper())
        ]
        # 元件库归属计数基于完整库存统计，点击某具体库时会自动放开视图
        lib_count = {}
        for it in all_items:
            for c in self._catalog_index.get(it["stem"].upper()) or []:
                p = c.get("catalog_path") or ""
                if p:
                    lib_count[p] = lib_count.get(p, 0) + 1
        lib_items = []
        seen = set()
        for cat in inventory.list_catalog_files(content):
            p = cat["path"]
            seen.add(p)
            lib_items.append({
                "key": "catalog", "value": p,
                "label": cat["file"], "count": lib_count.get(p, 0),
            })
        for p, cnt in sorted(lib_count.items(), key=lambda kv: os.path.basename(kv[0]).lower()):
            if p not in seen:
                lib_items.append({
                    "key": "catalog", "value": p,
                    "label": os.path.basename(p), "count": cnt,
                })
        # 状态计数
        unpublished = sum(1 for it in items if not (self._catalog_index.get(it["stem"].upper()) or []))
        multi_cat = sum(1 for it in items if len(self._catalog_index.get(it["stem"].upper()) or []) > 1)
        no_spec = sum(1 for it in items if not (it.get("specs") or []))
        in_spec = len(items) - no_spec
        multi_spec = sum(1 for it in items if len(it.get("specs") or []) > 1)
        error_cnt = sum(1 for it in items if it.get("error"))
        status_items = [
            {"key": "status", "value": "unpublished", "label": tr("lib_status_unpublished", "未加入任何元件库"), "count": unpublished},
            {"key": "status", "value": "multi_catalog", "label": tr("lib_status_multi_catalog", "已加入多个元件库"), "count": multi_cat},
            {"key": "status", "value": "in_spec", "label": tr("lib_status_in_spec", "已加入等级库"), "count": in_spec},
            {"key": "status", "value": "not_in_spec", "label": tr("lib_status_not_in_spec", "未加入任何等级库"), "count": no_spec},
            {"key": "status", "value": "multi_spec", "label": tr("lib_status_multi_spec", "已加入多个等级库"), "count": multi_spec},
        ]
        if error_cnt:
            status_items.append({
                "key": "status", "value": "error", "label": tr("lib_status_error", "脚本异常"), "count": error_cnt})
        # 等级库归属
        spec_count = {}
        for it in items:
            for sp in it.get("specs") or []:
                p = sp.get("path") or ""
                spec_count[p] = spec_count.get(p, 0) + 1
        spec_items = []
        for p, cnt in sorted(spec_count.items(), key=lambda kv: os.path.basename(kv[0]).lower()):
            spec_items.append({
                "key": "spec", "value": p,
                "label": os.path.basename(p), "count": cnt,
            })
        sections = [
            {"title": tr("lib_section_category", "类别"), "items": cat_items},
            {"title": tr("lib_section_catalog", "元件库归属"), "items": lib_items},
            {"title": tr("lib_section_status", "状态"), "items": status_items},
            {"title": tr("lib_section_spec", "等级库归属"), "items": spec_items},
        ]
        self.filter_tree.set_filters(
            "%s (%d)" % (tr("lib_filter_all", "全部构件"), len(items)), sections)

    def _match_filter(self, item, cats, key, value):
        if not key or key == "all":
            return True
        if key == "category":
            return ((item.get("group") or "Other").strip() or "Other") == value
        if key == "catalog":
            norm = os.path.normcase(os.path.abspath(str(value or "")))
            return any(
                os.path.normcase(os.path.abspath(c.get("catalog_path") or "")) == norm
                for c in cats
            )
        if key == "status":
            if value == "unpublished":
                return not cats
            if value == "multi_catalog":
                return len(cats) > 1
            if value == "in_spec":
                return bool(item.get("specs"))
            if value == "not_in_spec":
                return not (item.get("specs") or [])
            if value == "multi_spec":
                return len(item.get("specs") or []) > 1
            if value == "error":
                return bool(item.get("error"))
            return True
        if key == "spec":
            norm = os.path.normcase(os.path.abspath(str(value or "")))
            return any(
                os.path.normcase(os.path.abspath(sp.get("path") or "")) == norm
                for sp in (item.get("specs") or [])
            )
        return True

    def _make_display_item(self, item, cats, scope, target_path):
        stem = item["stem"]
        su = stem.upper()
        content_dir = self._content_dir()
        cat_rows = [c for c in (item.get("catalogs") or [])] if item.get("catalogs") is not None else cats
        # 统一从条目自身 / catalog_index 获取多库归属
        cats = item.get("catalogs") if item.get("catalogs") is not None else cats
        if cats is None:
            cats = self._catalog_index.get(su) or []
        specs = item.get("specs") or []
        has_err = bool(item.get("error"))
        in_cs = su in self._custom_py_stems

        # 库内规格数：按检索范围显示对应库内数量，否则取库内最大值 / 脚本规格数
        if scope and not scope.startswith("__"):
            scope_norm = os.path.normcase(os.path.abspath(scope))
            matched = [c for c in cats
                       if os.path.normcase(os.path.abspath(c.get("catalog_path") or "")) == scope_norm]
            sz_cnt = int(matched[0]["size_count"]) if matched else int(item.get("script_sizes", 0) or 0)
        elif cats:
            sz_cnt = max(int(c.get("size_count") or 0) for c in cats)
        else:
            sz_cnt = int(item.get("script_sizes", 0) or 0)

        disp = (item.get("display_name") or item.get("description") or "").strip()
        if disp and disp.upper() != su:
            name_text = f"{disp} ({stem})"
        else:
            name_text = stem

        if has_err and not cats:
            libs_text = "[脚本异常] %s" % item.get("error")
            status_text = "不可发布"
            fg = "#B91C1C"
        elif cats:
            parts = [f"{c.get('catalog_file')}({c.get('size_count')})" for c in cats]
            libs_text = " + ".join(parts[:2])
            if len(parts) > 2:
                libs_text = f"{cats[0].get('catalog_file')} 等 {len(parts)} 库"
            if specs:
                sparts = [f"{s.get('file')}({s.get('count')})" for s in specs]
                status_text = "等级库: " + " + ".join(sparts[:2])
                if len(sparts) > 2:
                    status_text = f"等级库: {specs[0].get('file')} 等 {len(sparts)} 库"
                fg = "#2A704E"
            else:
                status_text = "未加入等级库"
                fg = "#B54708"
        else:
            libs_text = "未入库" + (" (已部署 CustomScripts)" if in_cs else "")
            if specs:
                sparts = [f"{s.get('file')}({s.get('count')})" for s in specs]
                status_text = "等级库: " + " + ".join(sparts[:2])
                fg = "#2A704E"
            else:
                status_text = "未加入任何库"
                fg = "#6B7280"

        # 树表展开真实规格行的数据源：优先目标库/当前范围指定的库，其次首个元件库，最后脚本 CSV
        row_source = ""
        if target_path:
            target_norm = os.path.normcase(os.path.abspath(target_path))
            for c in cats:
                if os.path.normcase(os.path.abspath(c.get("catalog_path") or "")) == target_norm:
                    row_source = c.get("catalog_path")
                    break
        if not row_source and scope and not scope.startswith("__"):
            scope_norm = os.path.normcase(os.path.abspath(scope))
            for c in cats:
                if os.path.normcase(os.path.abspath(c.get("catalog_path") or "")) == scope_norm:
                    row_source = c.get("catalog_path")
                    break
        if not row_source and cats:
            row_source = cats[0].get("catalog_path") or ""
        if not row_source and specs:
            row_source = specs[0].get("path") or ""
        if not row_source:
            row_source = item.get("path") or ""

        tip_lines = [f"脚本名: {stem}"]
        if item.get("path"):
            tip_lines.append(f"路径: {item['path']}")
        if item.get("description") and item.get("description") != stem:
            tip_lines.append(f"说明: {item['description']}")
        if cats:
            tip_lines.append("所在元件库:")
            for c in cats:
                tip_lines.append("  • %s（%d 条规格）\n    %s" % (
                    c.get("catalog_file"), int(c.get("size_count") or 0), c.get("catalog_path")))
        else:
            tip_lines.append("所在元件库: 未加入任何元件库")
        if specs:
            tip_lines.append("所在等级库:")
            for sp in specs:
                tip_lines.append("  • %s（%d 行）\n    %s" % (
                    sp.get("file"), int(sp.get("count") or 0), sp.get("path")))
        else:
            tip_lines.append("所在等级库: 未加入任何等级库")
        if has_err:
            tip_lines.append("脚本问题: %s" % item.get("error"))

        thumb = item.get("thumb") or inventory.find_script_thumbnail_cached(content_dir, stem)
        out = dict(item)
        out.update({
            "catalogs": cats,
            "specs": specs,
            "_name": name_text,
            "_category": group_label(item.get("group") or ""),
            "_count": str(sz_cnt),
            "_count_value": sz_cnt,
            "_libs": libs_text,
            "_status": status_text,
            "_fg": fg,
            "_thumb": thumb,
            "_preview": thumb,
            "_tip": "\n".join(tip_lines),
            "_row_source": row_source,
            "_checkable": not (has_err and not cats),
        })
        return out

    def _fill_table(self):
        wanted_type = self.filter_box.currentData() or "ALL"
        scope = self.combo_scope.currentData() or ""
        query = self.txt_search.text().strip().lower()
        target_path = self.combo_catalog.currentData() or ""
        filter_key, filter_value = self._active_filter

        base_items = self._items_for_current_view(scope=scope, filter_key=filter_key)
        visible = []
        in_catalog_cnt = 0
        for item in base_items:
            if not self._matches_type(item, wanted_type):
                continue
            su = item["stem"].upper()
            cats = self._catalog_index.get(su) or []
            if cats:
                in_catalog_cnt += 1

            # 检索范围过滤
            if scope == "__NOT_IN_TARGET__":
                if self._is_in_target_catalog(su):
                    continue
            elif scope == "__IN_TARGET__":
                if not self._is_in_target_catalog(su):
                    continue
            elif scope == "__UNPUBLISHED__":
                if cats:
                    continue
            elif scope:
                scope_norm = os.path.normcase(os.path.abspath(scope))
                if not any(
                    os.path.normcase(os.path.abspath(c["catalog_path"])) == scope_norm
                    for c in cats
                ):
                    continue

            if not self._match_filter(item, cats, filter_key, filter_value):
                continue

            # 关键字实时检索（构件名 / 说明 / 类别 / 已加入的元件库与等级库名）
            if query:
                hay = " ".join([
                    item.get("stem") or "",
                    item.get("display_name") or "",
                    item.get("description") or "",
                    item.get("group") or "",
                    " ".join(c.get("catalog_file", "") for c in cats),
                    " ".join(sp.get("file", "") for sp in (item.get("specs") or [])),
                ]).lower()
                if query not in hay:
                    continue

            visible.append(self._make_display_item(item, cats, scope, target_path))

        self._visible_items = visible
        groups = {}
        order = []
        for disp_item in visible:
            g = (disp_item.get("group") or "Other").strip() or "Other"
            if g not in groups:
                groups[g] = []
                order.append(g)
            groups[g].append(disp_item)
        order.sort(key=lambda x: x.upper())
        grouped = []
        for g in order:
            g_items = groups[g]
            in_lib = sum(1 for it in g_items if it.get("catalogs"))
            in_spec = sum(1 for it in g_items if it.get("specs"))
            grouped.append({
                "key": g,
                "label": group_label(g),
                "subtitle": tr("lib_group_subtitle_count", "{n} 项").format(n=len(g_items))
                            + " · " + (
                                "已入库 %d · 已入等级库 %d" % (in_lib, in_spec)
                                if tr("lib_th_check", "勾选") == "勾选"
                                else "In catalogs %d · In specs %d" % (in_lib, in_spec)),
                "items": g_items,
            })
        self.model.set_groups(grouped)
        self.tree_view.expandToDepth(0)
        if hasattr(self, "detail_panel"):
            self.detail_panel.clear()

        self.lbl_count.setText(
            f"显示 {len(visible)} / 共 {len(base_items)} 项 · 已入库 {in_catalog_cnt}"
        )
        self._update_checked_label()

    def _on_current_changed(self, current, _previous):
        item = self.model.item_for_index(current) if current.isValid() else None
        if item:
            self.detail_panel.set_item(item, content_dir=self._content_dir())
        else:
            self.detail_panel.clear()

    # ---- 树表交互：图标预览 / 双击规格 / 右键菜单 ----

    def _on_tree_double_clicked(self, index):
        item = self.model.item_for_index(index)
        if item:
            SizeDetailDialog.show_for(self, item, content_dir=self._content_dir())

    def _on_tree_context_menu(self, pos):
        index = self.tree_view.indexAt(pos)
        if not index.isValid():
            return
        item = self.model.item_for_index(index)
        if not item:
            return
        self.tree_view.setCurrentIndex(index)
        py_path = item.get("path") or ""
        csv_path = os.path.splitext(py_path)[0] + ".csv" if py_path else ""

        menu = QtWidgets.QMenu(self)
        act_sizes = menu.addAction("查看真实规格明细...")
        act_expand = menu.addAction("展开查看真实规格行")
        menu.addSeparator()
        act_design = menu.addAction("在「构件设计」页打开编辑")
        act_open_py = menu.addAction("用系统默认程序打开脚本 (.py)")
        act_open_csv = menu.addAction("用系统默认程序打开规格表 (.csv)")
        act_reveal = menu.addAction("在资源管理器中定位文件")

        has_py = bool(py_path and os.path.isfile(py_path))
        has_csv = bool(csv_path and os.path.isfile(csv_path))
        act_design.setEnabled(has_py)
        act_open_py.setEnabled(has_py)
        act_open_csv.setEnabled(has_py or has_csv)
        act_reveal.setEnabled(has_py)

        chosen = menu.exec(self.tree_view.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == act_sizes:
            SizeDetailDialog.show_for(self, item, content_dir=self._content_dir())
        elif chosen == act_expand:
            self.tree_view.expand(index)
        elif chosen == act_design:
            self._open_in_design_tab(py_path)
        elif chosen == act_open_py:
            self._open_with_default_app(py_path)
        elif chosen == act_open_csv:
            self._open_csv_with_auto_columns(py_path)
        elif chosen == act_reveal:
            self._reveal_in_explorer(py_path)

    # ---- 勾选操作 ----

    def _check_all_visible(self):
        self.model.set_all_checked(True)

    def _check_none(self):
        self.model.set_all_checked(False)

    def _check_invert(self):
        self.model.invert_checked()

    def _check_unpublished(self):
        has_target = bool(self.combo_catalog.currentData())
        for item in self._visible_items:
            if not item.get("_checkable", True):
                continue
            su = item["stem"].upper()
            already_in = self._is_in_target_catalog(su) if has_target else bool(
                self._catalog_index.get(su))
            if not already_in and not item.get("error"):
                self._checked_stems.add(su)
            else:
                self._checked_stems.discard(su)
        self.model.refresh_checked_state()

    def _update_checked_label(self):
        checked = self._checked_visible_items()
        cnt = len(checked)
        self.lbl_checked.setText(f"已勾选 {cnt} 项" if cnt else "")

    def _checked_visible_items(self) -> List[dict]:
        picked = []
        for item in self._visible_items:
            if not item.get("_checkable", True):
                continue
            if (item.get("stem") or "").upper() in self._checked_stems:
                picked.append(item)
        return picked

    def _selected_visible_items(self) -> List[dict]:
        sm = self.tree_view.selectionModel()
        if sm is None:
            return []
        picked = []
        seen = set()
        for ix in sm.selectedRows():
            item = self.model.item_for_index(ix)
            if item is None:
                continue
            key = (item.get("stem") or "").upper()
            if key in seen:
                continue
            seen.add(key)
            picked.append(item)
        return picked

    def _target_items(self) -> List[dict]:
        return self._checked_visible_items() or self._selected_visible_items()

    def _open_in_design_tab(self, py_path: str):
        win = self.window()
        if hasattr(win, "main_tabs"):
            win.main_tabs.setCurrentIndex(0)
        if hasattr(win, "load_script_file"):
            win.load_script_file(py_path)

    @staticmethod
    def _open_with_default_app(file_path: str):
        if file_path and os.path.isfile(file_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(os.path.abspath(file_path)))

    @staticmethod
    def _reveal_in_explorer(file_path: str):
        if not file_path or not os.path.isfile(file_path):
            return
        try:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(os.path.abspath(file_path))])
        except Exception:
            QtGui.QDesktopServices.openUrl(
                QtCore.QUrl.fromLocalFile(os.path.dirname(os.path.abspath(file_path))))

    def _show_sizes_dialog(self, item: dict):
        """兼容入口：使用共享的真实规格明细弹窗。"""
        SizeDetailDialog.show_for(self, item, content_dir=self._content_dir())

    def _active_item_for_csv(self) -> Optional[dict]:
        idx = self.tree_view.currentIndex()
        if idx.isValid():
            item = self.model.item_for_index(idx)
            if item and (item.get("path") or item.get("py_path")):
                return item
        for item in self._checked_visible_items():
            if item and (item.get("path") or item.get("py_path")):
                return item
        return None

    @staticmethod
    def _ensure_csv_real_columns(py_path: str):
        """复用 model.audit_and_complete_csv 自动无损补齐 14 个真实 Plant 3D 列名。"""
        from ..catalog.model import audit_and_complete_csv

        audit = audit_and_complete_csv(py_path, write=True)
        return audit["csv_path"], audit["added_cols"]

    def _open_csv_with_auto_columns(self, py_path: str):
        """打开 CSV 前自动无损补齐 14 个真实 Plant 3D EngineeringItems 列名（不存在 CSV 时自动创建）。"""
        if not py_path:
            return
        try:
            csv_path, added_cols = self._ensure_csv_real_columns(py_path)
            if added_cols:
                self.log.appendPlainText(
                    f"已自动补齐真实 Plant 3D 列：{os.path.basename(csv_path)}（新增：{', '.join(added_cols)}）"
                )
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "补齐 CSV 失败", f"写入 CSV 失败：\n{exc}")
            return
        self._open_with_default_app(csv_path)

    def _open_selected_csv(self):
        item = self._active_item_for_csv()
        if not item:
            QtWidgets.QMessageBox.information(self, "提示", "请先在列表中选中或勾选一个有脚本路径的构件。")
            return
        py_path = item.get("path") or item.get("py_path") or ""
        self._open_csv_with_auto_columns(py_path)

    def _update_props_button_label(self):
        # 工程属性已改为直接写入 CSV，不再使用右侧面板覆盖。
        return

    # ---- 新建元件库 / 目录变更 ----

    def _new_catalog(self):
        content = self._content_dir()
        if not content or not os.path.isdir(content):
            QtWidgets.QMessageBox.information(self, "新建元件库", "请先选择有效的 CPak Common 目录。")
            return
        asked = _ask_new_catalog(self)
        if not asked:
            return
        name, kind = asked
        try:
            info = create_user_catalog(content, name, kind=kind)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "新建元件库", str(exc))
            return
        self._refresh_catalog_combos(select_target_path=info["catalog_path"])
        # 新建空元件库后，自动把检索范围切回「未加入当前目标元件库」，方便直接勾选添加到新库
        idx_not_in = self.combo_scope.findData("__NOT_IN_TARGET__")
        if idx_not_in >= 0:
            self.combo_scope.setCurrentIndex(idx_not_in)
        self.log.appendPlainText(f"已新建元件库: {info['catalog_file']} ({info['catalog_path']})")

    def _on_content_changed(self):
        folder = self._content_dir()
        if not folder:
            return
        save_catalog_config({"content_dir": folder})
        clear_catalog_caches()
        self._refresh_catalog_combos()
        self.reload_scripts()

    def _browse_content(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "选择 CPak Common", self.txt_content.text())
        if folder:
            self.txt_content.setText(folder)
            self._on_content_changed()

    def _set_actions_enabled(self, enabled: bool):
        self.btn_run.setEnabled(enabled)
        self.btn_update_previews.setEnabled(enabled)
        self.btn_remove_selected.setEnabled(enabled)
        self.btn_remove_all.setEnabled(enabled)
        self.btn_reload.setEnabled(enabled)
        self.btn_new_catalog.setEnabled(enabled)

    # ---- 发布并加入所选元件库 ----

    def _publish(self):
        if (self._publish_task is not None and self._publish_task.is_running()) or (
                self._audit_task is not None and self._audit_task.is_running()):
            return
        targets = self._target_items()
        if not targets:
            self.log.appendPlainText("请先勾选或选中至少一个要发布的构件。")
            return
        paths = [it["path"] for it in targets if it.get("path") and os.path.isfile(it["path"])]
        if not paths:
            self.log.appendPlainText("所选构件缺少可用的 .py 源文件，无法发布。")
            return
        content = self._content_dir()
        if not content:
            self.log.appendPlainText("请填写 CPak Common 目录。")
            return
        catalog_path = self.combo_catalog.currentData() or ""
        if not catalog_path:
            QtWidgets.QMessageBox.information(
                self, "发布构件", "请先选择一个目标元件库，或点击「新建元件库」。")
            return
        catalog_file = os.path.basename(catalog_path)
        catalog_name = os.path.splitext(catalog_file)[0]

        # 按域策略做发布前分桶提示：防止 Nozzle 误写入 .pcat 或混批串库
        plan = bucket_jobs_by_target(targets, requested_catalog_file=catalog_file, content_dir=content)
        auto_routed_buckets = [b for b in plan["buckets"] if b.get("auto_routed")]
        blocked_items = list(plan.get("blocked") or [])
        auto_route_locked = False
        if auto_routed_buckets or blocked_items:
            lines = ["检测到不同类别的构件需要按 Plant 3D 规范分流到对应元件库："]
            for b in plan["buckets"]:
                tag = "（自动分流）" if b.get("auto_routed") else ""
                lines.append(f"• {b['label']}（{len(b['jobs'])} 个）→ {b['catalog_file']}{tag}")
            for blk in blocked_items:
                stem = blk["job"].get("stem") or os.path.basename(blk["job"].get("path") or "")
                lines.append(f"• 跳过 {stem}：{blk['reason']}")
            lines.append("\n是否按上述分流规则继续发布？")
            reply = QtWidgets.QMessageBox.question(
                self, "按域分流确认", "\n".join(lines),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.Yes,
            )
            if reply != QtWidgets.QMessageBox.Yes:
                self.log.appendPlainText("已取消发布。")
                return
            auto_route_locked = True
            self.log.appendPlainText("已启用按域自动分流：" + "；".join(
                f"{b['label']}({len(b['jobs'])})->{b['catalog_file']}" for b in plan["buckets"]
            ))

        save_catalog_config({
            "content_dir": content,
            "auto_generate_sizes": True,
            "write_preview": True,
            "piping_catalog": catalog_file,
        })

        self._set_actions_enabled(False)
        self.log.clear()
        self.log.appendPlainText(
            f"正在检查 {len(paths)} 个构件的发布数据（ISO/SKEY、ItemCode、工程数据）...")
        win = self.window()
        if hasattr(win, "_begin_loading"):
            win._begin_loading(f"正在检查发布数据（{len(paths)} 个构件）...")

        self._pending_publish = {
            "paths": paths,
            "content": content,
            "catalog_file": catalog_file,
            "catalog_name": catalog_name,
            "targets": len(targets),
            "auto_route_locked": auto_route_locked,
        }

        def _work(progress, token):
            def _on_prog(payload):
                token.check()
                progress(payload)
            results, aggregate = audit_publish_paths(
                paths, overrides=self._metadata_overrides,
                on_progress=_on_prog, token=token)
            token.check()
            return results, aggregate

        self._audit_task = ThreadTask(_work, parent=self, name="publish-audit")
        self._audit_task.progress.connect(self._on_audit_progress)
        self._audit_task.finished.connect(self._on_audit_finished)
        self._audit_task.failed.connect(self._on_audit_failed)
        self._audit_task.start()

    def _on_audit_progress(self, payload):
        if isinstance(payload, tuple) and len(payload) == 3:
            i, total, fn = payload
            msg = "正在检查发布数据 %d/%d: %s" % (i, total, fn)
        else:
            msg = str(payload)
        self.lbl_count.setText(msg)
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(msg)

    def _on_audit_finished(self, payload):
        self._audit_task = None
        results, aggregate = payload
        pending = self._pending_publish or {}
        auto_filled = list((aggregate.get("auto_filled") or {}).values())
        required = list((aggregate.get("required") or {}).values())
        recommended = list((aggregate.get("recommended") or {}).values())
        if auto_filled:
            self.log.appendPlainText("可自动补全: " + "；".join(
                "%s × %d 行" % (f.get("label", ""), int(f.get("count") or 0))
                for f in auto_filled))
        if required:
            self.log.appendPlainText("缺少必要数据: " + "；".join(
                "%s（%d 行）" % (m.get("label", ""), int(m.get("count") or 0))
                for m in required))
        if recommended:
            self.log.appendPlainText("缺少建议工程数据: " + "；".join(
                "%s（%d 行）" % (m.get("label", ""), int(m.get("count") or 0))
                for m in recommended))

        overrides = dict(self._metadata_overrides)
        if has_audit_findings(aggregate):
            dlg = PublishAuditDialog(aggregate, overrides=overrides, parent=self)
            if dlg.exec() != QtWidgets.QDialog.Accepted:
                self._pending_publish = None
                self._set_actions_enabled(True)
                self.log.appendPlainText("已取消发布。")
                win = self.window()
                if hasattr(win, "_end_loading"):
                    win._end_loading("已取消发布")
                return
            overrides = dlg.values()
            self._metadata_overrides = dict(overrides)
            if overrides:
                self.log.appendPlainText("已应用工程数据: " + "；".join(
                    "%s=%s" % (k, v) for k, v in overrides.items()))

        if not pending:
            self._set_actions_enabled(True)
            return
        self._start_publish_process(
            pending["paths"], pending["content"], pending["catalog_file"],
            pending["catalog_name"], overrides,
            auto_route_locked=bool(pending.get("auto_route_locked", False)))

    def _on_audit_failed(self, detail):
        self._audit_task = None
        self._pending_publish = None
        self._set_actions_enabled(True)
        tail = str(detail or "").strip().splitlines()
        msg = tail[-1] if tail else "发布数据检查失败"
        self.log.appendPlainText("发布数据检查失败: " + msg)
        win = self.window()
        if hasattr(win, "_end_loading"):
            win._end_loading("发布数据检查失败")

    def _start_publish_process(self, paths, content, catalog_file, catalog_name, overrides,
                               auto_route_locked=False):
        self._pending_publish = None
        win = self.window()
        self.log.appendPlainText(
            f"开始发布 {len(paths)} 个构件到 CustomScripts 并加入元件库 {catalog_file}...")
        if hasattr(win, "_begin_loading"):
            win._begin_loading(f"正在发布 {len(paths)} 个构件到 {catalog_file}...")
        self._publish_task = PublishProcess(
            paths, content, include_equipment=False,
            auto_generate_sizes=True, write_preview=True, parent=self,
            catalog_file=catalog_file, catalog_name=catalog_name,
            project_spec="", project_spec_dir="",
            metadata_overrides=dict(overrides or {}),
            auto_route_locked=auto_route_locked)
        self._publish_task.progress.connect(self._on_publish_progress)
        self._publish_task.finished.connect(self._on_publish_finished)
        self._publish_task.failed.connect(self._on_publish_failed)
        self._publish_task.start()

    def _on_publish_progress(self, message):
        self.log.appendPlainText(str(message))
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(str(message))
        if hasattr(win, "loading_bar"):
            win.loading_bar.setRange(0, 0)

    def _on_publish_finished(self, results):
        win = self.window()
        ok = sum(1 for i in results if i.get("status") == "published")
        sk = sum(1 for i in results if i.get("status") == "skipped")
        bad = sum(1 for i in results if i.get("status") == "failed")
        self.log.appendPlainText("结果汇总：成功 %d，跳过 %d，失败 %d。" % (ok, sk, bad))
        if ok:
            self.log.appendPlainText(REGISTER_HINT)
        for item in results:
            if item.get("status") in ("published", "failed"):
                self.log.appendPlainText(
                    os.path.basename(item.get("script", "")) + " — " + item.get("message", ""))

        self._publish_task = None
        self._set_actions_enabled(True)
        if hasattr(win, "_end_loading"):
            win._end_loading(f"发布完成 (成功 {ok}, 失败 {bad})")
        # 发布后真实重扫元件库归属，确保界面与 SQLite 磁盘状态完全一致
        clear_catalog_caches()
        inventory.clear_inventory_caches()
        self.reload_scripts()

    def _on_publish_failed(self, detail):
        self.log.appendPlainText("发布中断:\n" + detail)
        self._publish_task = None
        self._set_actions_enabled(True)
        win = self.window()
        if hasattr(win, "_end_loading"):
            win._end_loading("发布中断")

    # ---- 只更新脚本预览图（每脚本一套 32/64/200/640，不写元件库）----

    def _update_previews_only(self):
        if (self._preview_task is not None and self._preview_task.is_running()) or (
            self._publish_task is not None and self._publish_task.is_running()
        ):
            return
        targets = self._target_items()
        if not targets:
            self.log.appendPlainText("请先勾选或选中至少一个要更新预览图的构件。")
            return
        paths = [it["path"] for it in targets if it.get("path") and os.path.isfile(it["path"])]
        if not paths:
            self.log.appendPlainText("所选构件缺少可用的 .py 源文件，无法更新预览图。")
            return
        content = self._content_dir()
        if not content:
            self.log.appendPlainText("请填写 CPak Common 目录。")
            return

        save_catalog_config({"content_dir": content})

        self._set_actions_enabled(False)
        self.log.clear()
        self.log.appendPlainText(
            f"开始只更新 {len(paths)} 个构件的预览图（32/64/200/640）到 CustomScripts..."
        )
        win = self.window()
        if hasattr(win, "_begin_loading"):
            win._begin_loading(f"正在更新 {len(paths)} 个构件的预览图...")

        self._preview_task = PreviewUpdateProcess(
            paths,
            content,
            auto_generate_sizes=True,
            parent=self,
        )
        self._preview_task.progress.connect(self._on_preview_progress)
        self._preview_task.finished.connect(self._on_preview_finished)
        self._preview_task.failed.connect(self._on_preview_failed)
        self._preview_task.start()

    def _on_preview_progress(self, message):
        self.log.appendPlainText(str(message))
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(str(message))
        if hasattr(win, "loading_bar"):
            win.loading_bar.setRange(0, 0)

    def _on_preview_finished(self, results):
        win = self.window()
        ok = sum(1 for i in results if i.get("status") == "updated")
        sk = sum(1 for i in results if i.get("status") == "skipped")
        bad = sum(1 for i in results if i.get("status") == "failed")
        total_pngs = sum(len(i.get("written_files") or []) for i in results)
        summary = "预览图更新汇总：成功 %d / 失败 %d" % (ok, bad)
        if sk:
            summary += "（跳过 %d）" % sk
        summary += "，共输出 %d 张预览图。" % total_pngs
        self.log.appendPlainText(summary)
        for item in results:
            self.log.appendPlainText(
                os.path.basename(item.get("script", "")) + " — " + item.get("message", "")
            )

        self._preview_task = None
        self._set_actions_enabled(True)
        if hasattr(win, "_end_loading"):
            win._end_loading(f"预览图更新完成 (成功 {ok} / 失败 {bad})")
        clear_thumbnail_cache()
        if hasattr(self, "model"):
            self.model.clear_icon_cache()
        inventory.clear_inventory_caches()
        self.reload_scripts()

    def _on_preview_failed(self, detail):
        self.log.appendPlainText("预览图更新中断:\n" + detail)
        self._preview_task = None
        self._set_actions_enabled(True)
        win = self.window()
        if hasattr(win, "_end_loading"):
            win._end_loading("预览图更新中断")

    # ---- 移除构件：从指定元件库移除 / 从全部元件库移除 ----

    def _remove_from_selected_catalog(self):
        if self._remove_task is not None and self._remove_task.is_running():
            return
        targets = self._target_items()
        if not targets:
            QtWidgets.QMessageBox.information(self, "从所选元件库移除", "请先勾选或选中要移除的构件。")
            return
        catalog_path = self.combo_catalog.currentData() or ""
        if not catalog_path or not os.path.isfile(catalog_path):
            QtWidgets.QMessageBox.information(self, "从所选元件库移除", "请先选择一个有效的目标元件库。")
            return
        cat_file = os.path.basename(catalog_path)
        cat_norm = os.path.normcase(os.path.abspath(catalog_path))

        in_target = []
        for it in targets:
            cats = self._catalog_index.get(it["stem"].upper()) or []
            if any(os.path.normcase(os.path.abspath(c["catalog_path"])) == cat_norm for c in cats):
                in_target.append(it)
        if not in_target:
            QtWidgets.QMessageBox.information(
                self, "从所选元件库移除",
                f"勾选的构件当前均不在元件库【{cat_file}】中。")
            return

        names = [it["stem"] for it in in_target]
        shown = "、".join(names[:8]) + (f" 等共 {len(names)} 个构件" if len(names) > 8 else "")
        ans = QtWidgets.QMessageBox.question(
            self, "确认从所选元件库移除",
            f"确定要仅从元件库【{cat_file}】中移除以下 {len(names)} 个构件吗？\n\n{shown}\n\n"
            "其他元件库中的记录与 CustomScripts 脚本均会保留。",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if ans != QtWidgets.QMessageBox.Yes:
            return

        self._run_remove_worker(
            in_target,
            mode="single",
            catalog_path=catalog_path,
            label=f"正在从 {cat_file} 移除...",
        )

    def _remove_from_all_catalogs(self):
        if self._remove_task is not None and self._remove_task.is_running():
            return
        targets = self._target_items()
        if not targets:
            QtWidgets.QMessageBox.information(self, "从全部元件库移除", "请先勾选或选中要移除的构件。")
            return
        in_any = [it for it in targets if self._catalog_index.get(it["stem"].upper())]
        if not in_any:
            QtWidgets.QMessageBox.information(
                self, "从全部元件库移除", "勾选的构件当前均未加入任何元件库。")
            return

        names = [it["stem"] for it in in_any]
        shown = "、".join(names[:8]) + (f" 等共 {len(names)} 个构件" if len(names) > 8 else "")
        ans = QtWidgets.QMessageBox.question(
            self, "确认从全部元件库移除",
            f"确定要从 CPak Common 下【全部元件库】中移除以下 {len(names)} 个构件的所有记录吗？\n\n{shown}\n\n"
            "CustomScripts 中的脚本文件会保留，可随时重新发布。",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if ans != QtWidgets.QMessageBox.Yes:
            return

        self._run_remove_worker(
            in_any,
            mode="all",
            catalog_path="",
            label="正在从全部元件库移除...",
        )

    def _run_remove_worker(self, targets: List[dict], mode: str, catalog_path: str, label: str):
        content_dir = self._content_dir()
        self._set_actions_enabled(False)
        self.log.clear()
        self.log.appendPlainText(label)
        win = self.window()
        if hasattr(win, "_begin_loading"):
            win._begin_loading(label, done=0, total=len(targets))

        def _work(progress, token):
            total_rows = 0
            deleted_items = 0
            touched = set()
            errors = []
            for idx, it in enumerate(targets, 1):
                token.check()
                stem = it["stem"]
                progress((idx, len(targets), stem))
                try:
                    if mode == "single":
                        out = remove_item_from_catalog(catalog_path, stem)
                        if out.get("ok"):
                            total_rows += int(out.get("removed_rows") or 0)
                            deleted_items += 1
                            touched.add(out.get("catalog_file") or os.path.basename(catalog_path))
                    else:
                        out = remove_item_from_all_catalogs(
                            content_dir, stem, remove_custom_script_files=False)
                        if out.get("ok"):
                            total_rows += int(out.get("deleted_rows") or 0)
                            deleted_items += 1
                            for fn in out.get("touched_files") or []:
                                touched.add(fn)
                        for err in out.get("errors") or []:
                            errors.append(f"{stem}: {err}")
                except Exception as exc:
                    errors.append(f"{stem}: {exc}")
            return {
                "deleted_items": deleted_items,
                "total_rows": total_rows,
                "touched": sorted(touched),
                "errors": errors,
            }

        self._remove_task = ThreadTask(_work, parent=self, name="catalog-remove")
        self._remove_task.progress.connect(self._on_remove_progress)
        self._remove_task.finished.connect(self._on_remove_finished)
        self._remove_task.failed.connect(self._on_remove_failed)
        self._remove_task.start()

    def _on_remove_progress(self, payload):
        idx, total, stem = payload
        msg = f"正在移除 {idx}/{total}: {stem}"
        self.lbl_count.setText(msg)
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(msg)

    def _on_remove_finished(self, summary):
        self._remove_task = None
        self._set_actions_enabled(True)
        win = self.window()
        deleted = summary.get("deleted_items", 0)
        rows = summary.get("total_rows", 0)
        touched = summary.get("touched") or []
        errors = summary.get("errors") or []
        msg = f"已移除 {deleted} 个构件（共 {rows} 条规格记录）"
        if touched:
            msg += "，涉及元件库：" + "、".join(touched)
        self.log.appendPlainText(msg)
        if errors:
            self.log.appendPlainText("部分失败:\n" + "\n".join(errors[:10]))
            QtWidgets.QMessageBox.warning(self, "部分移除失败", "\n".join(errors[:10]))
        if hasattr(win, "_end_loading"):
            win._end_loading(f"移除完成 ({deleted} 个构件)")
        clear_catalog_caches()
        inventory.clear_inventory_caches()
        self.reload_scripts()

    def _on_remove_failed(self, detail):
        self._remove_task = None
        self._set_actions_enabled(True)
        self.log.appendPlainText("移除失败:\n" + detail)
        win = self.window()
        if hasattr(win, "_end_loading"):
            win._end_loading("移除失败")
        QtWidgets.QMessageBox.critical(self, "移除失败", detail[-1200:])

    def retranslate_ui(self):
        self.lbl_content_dir.setText(tr("cat_lbl_content_dir", "CPak Common 目录:"))
        self.btn_browse.setText(tr("tree_btn_browse", "浏览..."))
        self.lbl_type.setText(tr("cat_lbl_domain", "构件分类:"))
        self.btn_check_all.setText(tr("pub_btn_check_all", "全选"))
        self.btn_check_none.setText(tr("pub_btn_check_none", "全不选"))
        self.btn_check_invert.setText(tr("pub_btn_check_invert", "反选"))
        self.btn_reload.setText(tr("pub_btn_reload", "重新检索"))
        self._populate_type_combo()
        if hasattr(self, "model"):
            self.model.retranslate_headers()
        if hasattr(self, "filter_tree") and self._items:
            self._rebuild_filter_tree()
        self._fill_table()
        if hasattr(self, "detail_panel"):
            self.detail_panel.retranslate_ui()

    def shutdown(self):
        """窗口关闭前停止可取消的后台任务，避免 QThread/QProcess 析构时异常。"""
        for attr in ("_scan_task", "_remove_task", "_audit_task"):
            task = getattr(self, attr, None)
            if task is not None:
                task.stop(5000)
                setattr(self, attr, None)
        if hasattr(self, "detail_panel"):
            self.detail_panel.shutdown()
        if self._publish_task is not None:
            if not self._publish_task.wait(60000):
                self._publish_task.stop(3000)
            self._publish_task = None
        if self._preview_task is not None:
            if not self._preview_task.wait(60000):
                self._preview_task.stop(3000)
            self._preview_task = None
