# -*- coding: utf-8 -*-
"""发布构件与元件库管理合并页：
将自定义构件脚本发布到 CustomScripts 并加入任意选定元件库 (.pcat/.acat)，
支持新建元件库、自动检索全部或指定元件库的真实入库情况（含多库归属），
以及从指定元件库或全部元件库中移除构件。
"""

import os
import subprocess
import sys
from typing import Dict, List

from PySide6 import QtCore, QtGui, QtWidgets

from ..catalog.manager import (
    build_catalog_membership_index,
    clear_catalog_caches,
    create_user_catalog,
    load_catalog_config,
    query_item_sizes_detail,
    remove_item_from_all_catalogs,
    remove_item_from_catalog,
    save_catalog_config,
)
from ..catalog.model import inspect_script, iter_scripts
from ..catalog.publish import REGISTER_HINT
from .content_dir_box import ContentDirBox
from .i18n import tr
from .page_layout import make_action_bar, make_action_button
from .progress import ThreadTask
from .preview_update_process import PreviewUpdateProcess
from .publish_process import PublishProcess
from .thumbnails import (
    clear_thumbnail_cache,
    find_script_thumbnail,
    make_thumbnail_item,
    show_image_preview_dialog,
)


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

        self.btn_props = make_action_button("工程属性设置...", min_width=124)
        self.btn_props.setToolTip(
            "人工填写/批量覆盖发布写入元件库的工程属性（制造商、材质、材质代码、设计标准、设计压力系数、重量单位、法兰/垫片标准、压力等级、密封面等）；留空则沿用 CSV 原值")
        self.btn_props.clicked.connect(self._open_metadata_overrides_dialog)
        action_bar.addWidget(self.btn_props)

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

        # 5. 构件与元件库归属明细表（6 列：勾选、图标、构件名称、类别、规格数、已加入元件库）
        self.table = QtWidgets.QTableWidget(0, 6, self)
        self.table.setHorizontalHeaderLabels([
            tr("th_select", "勾选"),
            tr("th_icon", "图标"),
            tr("th_script_name", "构件名称"),
            tr("th_category", "类别"),
            tr("th_sizes", "规格数"),
            "已加入元件库",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setIconSize(QtCore.QSize(36, 36))
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._on_table_context_menu)
        self.table.cellClicked.connect(self._on_table_cell_clicked)
        self.table.cellDoubleClicked.connect(self._on_table_double_clicked)
        self.table.itemChanged.connect(self._on_table_item_changed)

        head = self.table.horizontalHeader()
        head.setSectionResizeMode(0, QtWidgets.QHeaderView.Fixed)
        self.table.setColumnWidth(0, 46)

        head.setSectionResizeMode(1, QtWidgets.QHeaderView.Fixed)
        self.table.setColumnWidth(1, 52)

        head.setSectionResizeMode(2, QtWidgets.QHeaderView.Interactive)
        self.table.setColumnWidth(2, 270)

        head.setSectionResizeMode(3, QtWidgets.QHeaderView.Interactive)
        self.table.setColumnWidth(3, 105)

        head.setSectionResizeMode(4, QtWidgets.QHeaderView.Fixed)
        self.table.setColumnWidth(4, 72)

        head.setSectionResizeMode(5, QtWidgets.QHeaderView.Stretch)
        box.addWidget(self.table, stretch=1)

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
            self.reload_scripts()

    def _browse_scripts_dir(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "选择自定义构件脚本目录", self.txt_scripts_dir.text() or self._scripts_root)
        if folder:
            self.txt_scripts_dir.setText(folder)
            self._scripts_root = folder
            self.reload_scripts()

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
        if cat_name:
            self.lbl_action_hint.setText(
                f"当前目标元件库：{cat_name}（发布将写入 CustomScripts 并加入该库，不改动等级库）"
            )
        else:
            self.lbl_action_hint.setText(
                "未找到元件库文件，请先选择有效的 CPak Common 目录或点击「新建元件库」。"
            )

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
        self._scan_task = ThreadTask(
            lambda progress, token: self._scan_worker(root, extra_paths, content, gen, progress, token),
            parent=self, name="component-catalog-scan")
        self._scan_task.progress.connect(self._on_scan_progress)
        self._scan_task.finished.connect(self._on_scan_finished)
        self._scan_task.failed.connect(self._on_scan_failed)
        self._scan_task.start()

    def _scan_worker(self, root, extra_paths, content, gen, progress, token):
        # 1. 扫描工作区中的自定义构件脚本 + 用户手动添加的独立脚本（排除 system_defaults 与 equipment）
        items_by_stem: Dict[str, dict] = {}
        count = 0

        def _collect_from_paths(scan_paths):
            nonlocal count
            for path in scan_paths:
                token.check()
                if "system_defaults" in path.replace("\\", "/"):
                    continue
                job = inspect_script(path, auto_generate_sizes=True)
                if (job.get("domain") or "") == "equipment":
                    continue
                if not (job.get("group") or "").strip():
                    continue
                stem = (job.get("stem") or os.path.splitext(os.path.basename(path))[0]).strip()
                su = stem.upper()
                items_by_stem[su] = {
                    "stem": stem,
                    "path": path,
                    "display_name": job.get("display_name") or stem,
                    "description": job.get("description") or job.get("display_name") or stem,
                    "group": (job.get("group") or "").strip(),
                    "domain": job.get("domain") or "piping",
                    "script_sizes": len(job.get("sizes") or []),
                    "error": job.get("error") or "",
                    "source": "workspace",
                }
                count += 1
                if count % 25 == 0:
                    progress((f"正在扫描脚本... 已解析 {count} 个", 0, 0))

        cand_paths = []
        if root and os.path.isdir(root):
            cand_paths.extend(iter_scripts(root))
        for ep in extra_paths or []:
            if ep and os.path.isfile(ep):
                cand_paths.append(ep)
        _collect_from_paths(cand_paths)

        # 若当前目录（如误切到 06_equipment 或空目录）未扫到任何非设备构件，自动兜底内置 custom_scripts
        if not items_by_stem:
            fallback_roots = []
            if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                fallback_roots.append(os.path.join(sys._MEIPASS, "pyscripts", "custom_scripts"))
            pkg_repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            fallback_roots.append(os.path.join(pkg_repo, "pyscripts", "custom_scripts"))
            for fb in fallback_roots:
                if os.path.isdir(fb) and os.path.normcase(os.path.abspath(fb)) != os.path.normcase(os.path.abspath(root or ".")):
                    _collect_from_paths(iter_scripts(fb))
                    if items_by_stem:
                        break

        token.check()

        # 2. 扫描 CPak Common/CustomScripts/*.py，记录已部署脚本
        custom_py_map: Dict[str, str] = {}
        if content and os.path.isdir(content):
            for base in (content, os.path.join(content, "CPak Common")):
                cs_dir = os.path.join(base, "CustomScripts")
                if not os.path.isdir(cs_dir):
                    continue
                try:
                    for fn in os.listdir(cs_dir):
                        if fn.lower().endswith(".py") and not fn.startswith("_"):
                            st = os.path.splitext(fn)[0]
                            custom_py_map.setdefault(st.upper(), os.path.join(cs_dir, fn))
                except OSError:
                    pass

        token.check()

        # 3. 真实扫描 CPak Common 下全部 .pcat/.acat，建立 {stem_upper: [catalog_entries]}
        def _on_cat_prog(done, total, fn):
            token.check()
            progress((f"正在检索元件库 {done}/{total}: {fn}", done, total))

        catalog_index = build_catalog_membership_index(content, on_progress=_on_cat_prog)
        token.check()

        # 4. 合并仅存在于 CustomScripts 且已入库的自定义构件（确保原“元件库管理”里的项一个不漏）
        for su, cat_entries in catalog_index.items():
            if su in items_by_stem:
                continue
            if su not in custom_py_map:
                continue
            py_path = custom_py_map[su]
            first = cat_entries[0]
            stem = first.get("script_name") or os.path.splitext(os.path.basename(py_path))[0]
            dom_label = first.get("domain") or "Piping"
            grp = "Support" if "support" in dom_label.lower() else (
                "Instrument" if "instrument" in dom_label.lower() else "Piping"
            )
            items_by_stem[su] = {
                "stem": stem,
                "path": py_path,
                "display_name": first.get("description") or stem,
                "description": first.get("description") or stem,
                "group": grp,
                "domain": "support" if grp == "Support" else "piping",
                "script_sizes": int(first.get("size_count") or 0),
                "error": "",
                "source": "custom_scripts",
            }

        merged = list(items_by_stem.values())
        merged.sort(key=lambda it: (
            (it.get("group") or "ZZZ").upper(),
            (it.get("stem") or "").upper(),
        ))
        return gen, merged, catalog_index, set(custom_py_map.keys())

    def _on_scan_progress(self, payload):
        text = payload[0] if isinstance(payload, tuple) else str(payload)
        self.lbl_count.setText(text)
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText(text)

    def _on_scan_finished(self, payload):
        gen, items, catalog_index, custom_py_stems = payload
        if gen != self._scan_gen:
            return
        self._scan_task = None
        self.btn_reload.setEnabled(True)
        self._loaded = True
        self._items = items
        self._catalog_index = catalog_index
        self._custom_py_stems = custom_py_stems
        self._populate_type_combo()
        self._fill_table()
        win = self.window()
        if hasattr(win, "lbl_status"):
            win.lbl_status.setText("元件库检索完成")

    def _on_scan_failed(self, detail):
        self._scan_task = None
        self.btn_reload.setEnabled(True)
        self.lbl_count.setText("检索失败")
        self.log.appendPlainText("检索失败:\n" + detail)

    # ---- 过滤与表格渲染 ----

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

    def _fill_table(self):
        wanted_type = self.filter_box.currentData() or "ALL"
        scope = self.combo_scope.currentData() or ""
        query = self.txt_search.text().strip().lower()
        content_dir = self._content_dir()

        visible: List[dict] = []
        for item in self._items:
            if not self._matches_type(item, wanted_type):
                continue
            su = item["stem"].upper()
            cats = self._catalog_index.get(su) or []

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

            # 关键字实时检索（构件名 / 说明 / 类别 / 已加入的元件库名）
            if query:
                hay = " ".join([
                    item.get("stem") or "",
                    item.get("display_name") or "",
                    item.get("description") or "",
                    item.get("group") or "",
                    " ".join(c.get("catalog_file", "") for c in cats),
                ]).lower()
                if query not in hay:
                    continue

            visible.append(item)

        self._visible_items = visible
        self._filling_table = True
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self.table.setRowCount(len(visible))

        in_catalog_cnt = 0
        for row, item in enumerate(visible):
            stem = item["stem"]
            su = stem.upper()
            cats = self._catalog_index.get(su) or []
            if cats:
                in_catalog_cnt += 1
            in_cs = su in self._custom_py_stems
            has_err = bool(item.get("error"))

            # Col 0: 勾选
            chk = QtWidgets.QTableWidgetItem()
            chk.setData(QtCore.Qt.UserRole, stem)
            if has_err and not cats:
                chk.setFlags(QtCore.Qt.ItemIsEnabled)
                chk.setCheckState(QtCore.Qt.Unchecked)
            else:
                chk.setFlags(QtCore.Qt.ItemIsUserCheckable | QtCore.Qt.ItemIsEnabled)
                chk.setCheckState(
                    QtCore.Qt.Checked if su in self._checked_stems else QtCore.Qt.Unchecked
                )
            self.table.setItem(row, 0, chk)

            # Col 1: 缩略图（优先 CustomScripts 渲染图，兜底脚本同目录 _640.png / _200.png / _64.png / _32.png）
            local_preview = ""
            if item.get("path"):
                base_no_ext = os.path.splitext(item["path"])[0]
                for suffix in ("_640.png", "_200.png", "_64.png", "_32.png"):
                    cand = base_no_ext + suffix
                    if os.path.isfile(cand):
                        local_preview = cand
                        break
            thumb = find_script_thumbnail(content_dir, stem, explicit_path=local_preview)
            self.table.setItem(row, 1, make_thumbnail_item(thumb, stem))

            # Col 2: 构件名称
            disp = (item.get("display_name") or "").strip()
            if disp and disp.upper() != su:
                name_text = f"{disp} ({stem})"
            else:
                name_text = stem
            name_cell = QtWidgets.QTableWidgetItem(name_text)
            tip_lines = [f"脚本名: {stem}"]
            if item.get("path"):
                tip_lines.append(f"路径: {item['path']}")
            if item.get("description") and item["description"] != stem:
                tip_lines.append(f"说明: {item['description']}")
            name_cell.setToolTip("\n".join(tip_lines))
            font = name_cell.font()
            font.setBold(True)
            name_cell.setFont(font)
            self.table.setItem(row, 2, name_cell)

            # Col 3: 类别
            self.table.setItem(row, 3, QtWidgets.QTableWidgetItem(item.get("group") or ""))

            # Col 4: 规格数（若按指定元件库查看，显示该库内真实规格数；否则优先显示库内最大规格数或脚本规格数）
            if scope and not scope.startswith("__"):
                scope_norm = os.path.normcase(os.path.abspath(scope))
                matched = [c for c in cats if os.path.normcase(os.path.abspath(c["catalog_path"])) == scope_norm]
                sz_cnt = matched[0]["size_count"] if matched else item.get("script_sizes", 0)
            elif cats:
                sz_cnt = max(c["size_count"] for c in cats)
            else:
                sz_cnt = item.get("script_sizes", 0)
            cnt_cell = QtWidgets.QTableWidgetItem(str(sz_cnt))
            cnt_cell.setTextAlignment(QtCore.Qt.AlignCenter)
            self.table.setItem(row, 4, cnt_cell)

            # Col 5: 已加入元件库（真实反映全部多库归属）
            if has_err and not cats:
                cat_text = f"[脚本异常] {item['error']}"
                cat_cell = QtWidgets.QTableWidgetItem(cat_text)
                cat_cell.setForeground(QtGui.QColor("#B91C1C"))
                cat_cell.setToolTip(cat_text)
            elif cats:
                parts = [f"{c['catalog_file']} ({c['size_count']})" for c in cats]
                cat_text = "; ".join(parts)
                cat_cell = QtWidgets.QTableWidgetItem(cat_text)
                cat_cell.setForeground(QtGui.QColor("#0F6A4A"))
                cat_cell.setToolTip("已加入以下元件库:\n" + "\n".join(
                    f"• {c['catalog_file']}（{c['size_count']} 条规格）\n  {c['catalog_path']}"
                    for c in cats
                ))
            else:
                cat_text = "未入库 (已部署 CustomScripts)" if in_cs else "未加入元件库"
                cat_cell = QtWidgets.QTableWidgetItem(cat_text)
                cat_cell.setForeground(QtGui.QColor("#6B7280"))
            self.table.setItem(row, 5, cat_cell)

        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self._filling_table = False

        self.lbl_count.setText(
            f"显示 {len(visible)} / 共 {len(self._items)} 项 · 已入库 {in_catalog_cnt}"
        )
        self._update_checked_label()

    def _on_table_item_changed(self, item):
        if self._filling_table or item.column() != 0:
            return
        stem = item.data(QtCore.Qt.UserRole)
        if not stem:
            return
        su = str(stem).upper()
        if item.checkState() == QtCore.Qt.Checked:
            self._checked_stems.add(su)
        else:
            self._checked_stems.discard(su)
        self._update_checked_label()

    def _update_checked_label(self):
        checked = self._checked_visible_items()
        cnt = len(checked)
        self.lbl_checked.setText(f"已勾选 {cnt} 项" if cnt else "")

    def _check_all_visible(self):
        self._filling_table = True
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0)
            if cell and (cell.flags() & QtCore.Qt.ItemIsUserCheckable):
                cell.setCheckState(QtCore.Qt.Checked)
                stem = cell.data(QtCore.Qt.UserRole)
                if stem:
                    self._checked_stems.add(str(stem).upper())
        self.table.blockSignals(False)
        self._filling_table = False
        self._update_checked_label()

    def _check_none(self):
        self._filling_table = True
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0)
            if cell and (cell.flags() & QtCore.Qt.ItemIsUserCheckable):
                cell.setCheckState(QtCore.Qt.Unchecked)
                stem = cell.data(QtCore.Qt.UserRole)
                if stem:
                    self._checked_stems.discard(str(stem).upper())
        self.table.blockSignals(False)
        self._filling_table = False
        self._update_checked_label()

    def _check_invert(self):
        self._filling_table = True
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0)
            if cell and (cell.flags() & QtCore.Qt.ItemIsUserCheckable):
                new_state = (
                    QtCore.Qt.Unchecked
                    if cell.checkState() == QtCore.Qt.Checked
                    else QtCore.Qt.Checked
                )
                cell.setCheckState(new_state)
                stem = cell.data(QtCore.Qt.UserRole)
                if stem:
                    if new_state == QtCore.Qt.Checked:
                        self._checked_stems.add(str(stem).upper())
                    else:
                        self._checked_stems.discard(str(stem).upper())
        self.table.blockSignals(False)
        self._filling_table = False
        self._update_checked_label()

    def _check_unpublished(self):
        """勾选当前列表中尚未加入所选「目标元件库」的构件（若未选目标库则勾选未入任何库的构件）。"""
        has_target = bool(self.combo_catalog.currentData())
        self._filling_table = True
        self.table.blockSignals(True)
        for row, item in enumerate(self._visible_items):
            cell = self.table.item(row, 0)
            if not cell or not (cell.flags() & QtCore.Qt.ItemIsUserCheckable):
                continue
            su = item["stem"].upper()
            already_in = self._is_in_target_catalog(su) if has_target else bool(self._catalog_index.get(su))
            if not already_in and not item.get("error"):
                cell.setCheckState(QtCore.Qt.Checked)
                self._checked_stems.add(su)
            else:
                cell.setCheckState(QtCore.Qt.Unchecked)
                self._checked_stems.discard(su)
        self.table.blockSignals(False)
        self._filling_table = False
        self._update_checked_label()

    def _checked_visible_items(self) -> List[dict]:
        picked = []
        for row, item in enumerate(self._visible_items):
            cell = self.table.item(row, 0)
            if cell and cell.checkState() == QtCore.Qt.Checked:
                picked.append(item)
        return picked

    def _selected_visible_items(self) -> List[dict]:
        sm = self.table.selectionModel()
        if sm is None:
            return []
        rows = sorted({ix.row() for ix in sm.selectedRows()})
        return [self._visible_items[r] for r in rows if 0 <= r < len(self._visible_items)]

    def _target_items(self) -> List[dict]:
        return self._checked_visible_items() or self._selected_visible_items()

    # ---- 右键菜单：查看规格 / 打开文件编辑 / 定位目录 ----

    def _on_table_cell_clicked(self, row: int, col: int):
        """点击图标列时弹出高清大图预览，方便查看 640 标注图。"""
        if col != 1 or row < 0:
            return
        icon_item = self.table.item(row, 1)
        if icon_item is None:
            return
        img_path = icon_item.data(QtCore.Qt.UserRole)
        name_item = self.table.item(row, 2)
        title = name_item.text() if name_item is not None else ""
        if img_path:
            show_image_preview_dialog(self, img_path, title=title)

    def _on_table_double_clicked(self, row: int, col: int):
        if col == 1:
            return
        if 0 <= row < len(self._visible_items):
            self._show_sizes_dialog(self._visible_items[row])

    def _on_table_context_menu(self, pos: QtCore.QPoint):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        row = index.row()
        if not (0 <= row < len(self._visible_items)):
            return
        self.table.selectRow(row)
        item = self._visible_items[row]
        py_path = item.get("path") or ""
        csv_path = os.path.splitext(py_path)[0] + ".csv" if py_path else ""

        menu = QtWidgets.QMenu(self)
        act_sizes = menu.addAction("查看规格明细...")
        menu.addSeparator()
        act_design = menu.addAction("在「构件设计」页打开编辑")
        act_open_py = menu.addAction("用系统默认程序打开脚本 (.py)")
        act_open_csv = menu.addAction("用系统默认程序打开规格表 (.csv)")
        act_reveal = menu.addAction("在资源管理器中定位文件")

        has_py = bool(py_path and os.path.isfile(py_path))
        has_csv = bool(csv_path and os.path.isfile(csv_path))
        act_design.setEnabled(has_py)
        act_open_py.setEnabled(has_py)
        act_open_csv.setEnabled(has_csv)
        act_reveal.setEnabled(has_py)

        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == act_sizes:
            self._show_sizes_dialog(item)
        elif chosen == act_design:
            self._open_in_design_tab(py_path)
        elif chosen == act_open_py:
            self._open_with_default_app(py_path)
        elif chosen == act_open_csv:
            self._open_with_default_app(csv_path)
        elif chosen == act_reveal:
            self._reveal_in_explorer(py_path)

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
        """展示构件规格明细：支持按已入库元件库查看真实 SQLite 规格行，也支持查看脚本/CSV 规格。"""
        stem = item.get("stem") or ""
        py_path = item.get("path") or ""
        csv_path = os.path.splitext(py_path)[0] + ".csv" if py_path else ""
        cats = self._catalog_index.get(stem.upper()) or []

        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(f"规格明细 — {item.get('display_name') or stem} ({stem})")
        dlg.resize(860, 520)

        lay = QtWidgets.QVBoxLayout(dlg)
        lay.setSpacing(6)

        top = QtWidgets.QHBoxLayout()
        top.addWidget(QtWidgets.QLabel("数据来源:", dlg))
        combo_src = QtWidgets.QComboBox(dlg)
        combo_src.setMinimumWidth(280)
        for c in cats:
            combo_src.addItem(f"元件库: {c['catalog_file']} ({c['size_count']} 条)", ("catalog", c["catalog_path"]))
        if py_path and os.path.isfile(py_path):
            src_label = f"脚本规格表: {os.path.basename(csv_path)}" if os.path.isfile(csv_path) else "脚本默认参数"
            combo_src.addItem(src_label, ("script", py_path))
        top.addWidget(combo_src, stretch=1)

        if os.path.isfile(csv_path):
            btn_edit_csv = QtWidgets.QPushButton("编辑规格表 (.csv)", dlg)
            btn_edit_csv.clicked.connect(lambda: self._open_with_default_app(csv_path))
            top.addWidget(btn_edit_csv)
        if py_path and os.path.isfile(py_path):
            btn_edit_py = QtWidgets.QPushButton("编辑脚本 (.py)", dlg)
            btn_edit_py.clicked.connect(lambda: self._open_with_default_app(py_path))
            top.addWidget(btn_edit_py)
        lay.addLayout(top)

        tbl = QtWidgets.QTableWidget(0, 6, dlg)
        tbl.setHorizontalHeaderLabels(["序号/PnPID", "公称通径 DN", "匹配外径 OD", "物料码 ItemCode", "规格说明", "几何参数定义"])
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        tbl.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        tbl.setAlternatingRowColors(True)
        hdr = tbl.horizontalHeader()
        for col in (0, 1, 2, 3):
            hdr.setSectionResizeMode(col, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(4, QtWidgets.QHeaderView.Interactive)
        tbl.setColumnWidth(4, 220)
        hdr.setSectionResizeMode(5, QtWidgets.QHeaderView.Stretch)
        lay.addWidget(tbl, stretch=1)

        lbl_info = QtWidgets.QLabel("", dlg)
        lay.addWidget(lbl_info)

        def _populate_rows():
            data = combo_src.currentData()
            rows_out = []
            if data and data[0] == "catalog":
                rows_out = query_item_sizes_detail(data[1], stem)
            elif data and data[0] == "script":
                job = inspect_script(data[1], auto_generate_sizes=True)
                for idx_s, sz in enumerate(job.get("sizes") or [], 1):
                    noms = sz.get("nominals") or []
                    ods = sz.get("ods") or []
                    rows_out.append({
                        "PnPID": idx_s,
                        "NominalDiameter": noms[0] if noms else "",
                        "MatchingPipeOd": ods[0] if ods else "",
                        "ItemCode": sz.get("part_number") or sz.get("preset") or "",
                        "PartSizeLongDesc": sz.get("long_desc") or sz.get("short_desc") or "",
                        "ContentGeometryParamDefinition": sz.get("param_def") or "",
                    })
            tbl.setRowCount(0)
            tbl.setRowCount(len(rows_out))
            for r_i, r in enumerate(rows_out):
                vals = [
                    str(r.get("PnPID", "")),
                    str(r.get("NominalDiameter", "")),
                    str(r.get("MatchingPipeOd", "")),
                    str(r.get("ItemCode", "")),
                    str(r.get("PartSizeLongDesc", "")),
                    str(r.get("ContentGeometryParamDefinition", "")),
                ]
                for c_i, val in enumerate(vals):
                    cell = QtWidgets.QTableWidgetItem(val)
                    if c_i in (0, 1, 2):
                        cell.setTextAlignment(QtCore.Qt.AlignCenter)
                    cell.setToolTip(val)
                    tbl.setItem(r_i, c_i, cell)
            lbl_info.setText(f"共 {len(rows_out)} 条规格记录")

        combo_src.currentIndexChanged.connect(_populate_rows)
        _populate_rows()

        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Close, dlg)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        dlg.exec()

    def _open_metadata_overrides_dialog(self):
        """弹出工程属性设置窗口：支持人工填写/批量覆盖 Spec Editor 零件族与端口关键特性，留空沿用 CSV 原值。"""
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("发布工程属性设置（留空则沿用各脚本 CSV 原值）")
        dlg.resize(560, 560)
        lay = QtWidgets.QVBoxLayout(dlg)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        hint = QtWidgets.QLabel(
            "在此填写的字段将在点击「发布并加入所选元件库」时批量写入目标元件库（含 EngineeringItems 与 Port 表）；"
            "留空的字段自动保留各脚本 CSV 中的原始值。",
            dlg,
        )
        hint.setWordWrap(True)
        hint.setObjectName("actionHint")
        lay.addWidget(hint)

        editors = {}

        def _add_group(title: str, fields):
            grp = QtWidgets.QGroupBox(title, dlg)
            form = QtWidgets.QFormLayout(grp)
            form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            form.setHorizontalSpacing(10)
            form.setVerticalSpacing(6)
            for key, label, placeholder, choices in fields:
                cur = self._metadata_overrides.get(key, "")
                if choices:
                    w = QtWidgets.QComboBox(grp)
                    w.setEditable(True)
                    w.addItem("")
                    for ch in choices:
                        w.addItem(ch)
                    w.setCurrentText(cur)
                    if w.lineEdit() is not None:
                        w.lineEdit().setPlaceholderText(placeholder)
                else:
                    w = QtWidgets.QLineEdit(cur, grp)
                    w.setPlaceholderText(placeholder)
                editors[key] = w
                form.addRow(label + ":", w)
            lay.addWidget(grp)

        _add_group(
            "零件族特性（Spec Editor 左侧面板）",
            [
                ("manufacturer", "制造商 (Manufacturer)", "例如：纽威 / 吴忠 / Emerson", None),
                ("material", "材质 (Material)", "例如：CS / SS304 / SS316L / UPVC / WCB", ["CS", "SS304", "SS316L", "WCB", "CF8", "CF8M", "UPVC", "CPVC"]),
                ("material_code", "材质代码 (MaterialCode)", "例如：ASTM A105 / 20# / 06Cr19Ni10", None),
                ("standard", "兼容的标准 (CompatibleStandard)", "例如：HG/T 20592-2009 / ASME B16.5 / API 609", None),
                ("design_std", "设计标准 (DesignStd)", "留空自动同兼容标准，例如：GB/T 12238", None),
                ("design_pressure_factor", "设计压力系数", "数值，例如：1.0", None),
                ("weight_unit", "重量单位 (WeightUnit)", "例如：kg / LB", ["kg", "LB", "g"]),
                ("short", "简短描述 / 元件名称", "留空保留脚本默认名称（批量发布不同元件时建议留空）", None),
            ],
        )

        _add_group(
            "连接端口特性（法兰 / 垫片 / 压力等级）",
            [
                ("flange_std", "法兰标准 (FlangeStd)", "例如：HG/T 20592 / ASME B16.5", None),
                ("gasket_std", "垫片标准 (GasketStd)", "例如：HG/T 20606 / ASME B16.20", None),
                ("pressure", "压力等级 (PressureClass)", "例如：PN16 / PN25 / PN40 / CL150 / CL300", ["PN10", "PN16", "PN25", "PN40", "CL150", "CL300", "CL600"]),
                ("facing", "密封面 (Facing)", "例如：RF / FF / MFM / RTJ", ["RF", "FF", "MFM", "TG", "RTJ"]),
                ("schedule", "壁厚等级 (Schedule)", "例如：SCH40 / SCH80 / STD / XS", ["SCH20", "SCH40", "SCH80", "STD", "XS", "XXS"]),
                ("flange_thickness", "法兰厚度 (mm)", "留空自动从脚本几何参数推导，例如：22", None),
            ],
        )

        btn_row = QtWidgets.QHBoxLayout()
        btn_clear = QtWidgets.QPushButton("清空全部", dlg)

        def _clear_all():
            for w in editors.values():
                if isinstance(w, QtWidgets.QComboBox):
                    w.setCurrentText("")
                else:
                    w.clear()

        btn_clear.clicked.connect(_clear_all)
        btn_row.addWidget(btn_clear)
        btn_row.addStretch()

        btns = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel, dlg)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        btn_row.addWidget(btns)
        lay.addLayout(btn_row)

        if dlg.exec() != QtWidgets.QDialog.Accepted:
            return

        new_overrides: Dict[str, str] = {}
        for key, w in editors.items():
            val = (w.currentText() if isinstance(w, QtWidgets.QComboBox) else w.text()).strip()
            if val:
                new_overrides[key] = val
        self._metadata_overrides = new_overrides
        self._update_props_button_label()

    def _update_props_button_label(self):
        n = len(self._metadata_overrides)
        if hasattr(self, "btn_props"):
            self.btn_props.setText(f"工程属性 (已填 {n} 项)" if n > 0 else "工程属性设置...")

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
        if self._publish_task is not None and self._publish_task.is_running():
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

        save_catalog_config({
            "content_dir": content,
            "auto_generate_sizes": True,
            "write_preview": True,
            "piping_catalog": catalog_file,
        })

        self._set_actions_enabled(False)
        self.log.clear()
        self.log.appendPlainText(f"开始发布 {len(paths)} 个构件到 CustomScripts 并加入元件库 {catalog_file}...")
        win = self.window()
        if hasattr(win, "_begin_loading"):
            win._begin_loading(f"正在发布 {len(paths)} 个构件到 {catalog_file}...")

        # 发布 + 预览渲染放到独立子进程，不传等级库参数（纯 CustomScripts + 指定元件库）
        self._publish_task = PublishProcess(
            paths, content, include_equipment=False,
            auto_generate_sizes=True, write_preview=True, parent=self,
            catalog_file=catalog_file, catalog_name=catalog_name,
            project_spec="", project_spec_dir="",
            metadata_overrides=self._metadata_overrides)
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
        self._fill_table()

    def shutdown(self):
        """窗口关闭前停止可取消的后台任务，避免 QThread/QProcess 析构时异常。"""
        for attr in ("_scan_task", "_remove_task"):
            task = getattr(self, attr, None)
            if task is not None:
                task.stop(5000)
                setattr(self, attr, None)
        if self._publish_task is not None:
            if not self._publish_task.wait(60000):
                self._publish_task.stop(3000)
            self._publish_task = None
        if self._preview_task is not None:
            if not self._preview_task.wait(60000):
                self._preview_task.stop(3000)
            self._preview_task = None
