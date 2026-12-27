# -*- coding: utf-8 -*-
"""等级库管理：选择元件库 + 等级库，批量加入/移除 CustomScripts 构件。

页面以统一库存索引 layer（catalog.inventory）为数据源，使用共享树表：
- 左侧筛选导航：全部 / 类别 / 当前等级库状态 / 等级库归属；
- 中间树表：类别分组 -> 构件 -> 展开显示真实规格行（来自当前等级库/元件库/CSV）；
- 右侧详情：预览图、所在元件库/等级库、真实规格行预览。
所有数据库读写与扫描仍在后台线程执行，缓存按文件指纹自动失效。
"""

import os
from typing import List

from PySide6 import QtCore, QtGui, QtWidgets

from ..catalog import inventory
from ..catalog.destinations import clean_library_stem
from ..catalog.manager import (
    add_catalog_item_to_spec,
    clear_catalog_caches,
    create_project_spec,
    list_spec_files,
    load_catalog_config,
    remove_item_from_spec,
    resolve_project_and_spec_dir,
    save_catalog_config,
)
from .content_dir_box import ContentDirBox
from .i18n import tr, group_label
from .library_tree_view import (
    LibraryDetailPanel,
    LibraryFilterTree,
    LibraryTreeModel,
    LibraryTreeView,
)
from .new_spec_dialog import ask_new_spec
from .page_layout import make_action_bar, make_action_button
from .progress import InlineProgressBar, ThreadTask


class SpecManagerPage(QtWidgets.QWidget):
    """元件库 -> 等级库批量成员管理（树表版）。"""

    status_message = QtCore.Signal(str)

    def __init__(self, parent=None, scripts_root="", lazy_load=True):
        super(SpecManagerPage, self).__init__(parent)
        self._scripts_root = scripts_root or ""
        self._config = load_catalog_config()
        self._project_dir = self._config.get("project_dir", "")
        self._project_spec_dir = self._config.get("project_spec_dir", "")
        self._rows = []
        self._visible_rows = []
        self._checked_stems = set()
        self._scan_task = None
        self._write_task = None
        self._scan_gen = 0
        self._loaded = False
        self._active_filter = ("all", None)
        self._search_timer = QtCore.QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(self._apply_filter)
        self._setup_ui()
        if not lazy_load:
            self.ensure_loaded()

    def ensure_loaded(self):
        if self._loaded:
            return
        self._loaded = True
        self._populate_selectors()
        self.reload_items()

    def _setup_ui(self):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)

        cfg = QtWidgets.QHBoxLayout()
        cfg.setSpacing(6)
        self.lbl_content_dir = QtWidgets.QLabel(tr("cat_lbl_content_dir"), self)
        self.lbl_content_dir.setFixedWidth(135)
        self.lbl_content_dir.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        cfg.addWidget(self.lbl_content_dir)
        self.txt_content_dir = ContentDirBox(self._config.get("content_dir", ""), self)
        self.txt_content_dir.editingFinished.connect(self._on_content_dir_changed)
        cfg.addWidget(self.txt_content_dir, stretch=1)
        self.btn_browse = QtWidgets.QPushButton(tr("tree_btn_browse"), self)
        self.btn_browse.setFixedSize(65, 26)
        self.btn_browse.clicked.connect(self._on_browse_content_dir)
        cfg.addWidget(self.btn_browse)
        root.addLayout(cfg)

        project_row = QtWidgets.QHBoxLayout()
        project_row.setSpacing(6)
        self.lbl_project_dir = QtWidgets.QLabel(
            tr("spec_lbl_project_dir", "项目路径:"), self)
        self.lbl_project_dir.setFixedWidth(135)
        self.lbl_project_dir.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        project_row.addWidget(self.lbl_project_dir)
        self.txt_project_dir = QtWidgets.QLineEdit(self._project_dir, self)
        self.txt_project_dir.setFixedHeight(26)
        self.txt_project_dir.setPlaceholderText(
            tr("spec_project_placeholder", "选择 Plant 3D 项目根目录或等级库工作表目录..."))
        self.txt_project_dir.setToolTip(
            "设置后，等级库列表会优先显示该项目的 Spec Sheets / 等级库工作表")
        self.txt_project_dir.editingFinished.connect(self._on_project_dir_changed)
        project_row.addWidget(self.txt_project_dir, stretch=1)
        self.btn_project_browse = QtWidgets.QPushButton(tr("tree_btn_browse"), self)
        self.btn_project_browse.setFixedSize(65, 26)
        self.btn_project_browse.clicked.connect(self._on_browse_project_dir)
        project_row.addWidget(self.btn_project_browse)
        root.addLayout(project_row)

        tools = QtWidgets.QHBoxLayout()
        tools.setSpacing(6)
        self.lbl_catalog = QtWidgets.QLabel(tr("spec_lbl_catalog", "元件库:"), self)
        tools.addWidget(self.lbl_catalog)
        self.combo_catalog = QtWidgets.QComboBox(self)
        self.combo_catalog.setFixedHeight(26)
        self.combo_catalog.setMinimumWidth(230)
        self.combo_catalog.currentIndexChanged.connect(self._on_selector_changed)
        tools.addWidget(self.combo_catalog)

        self.lbl_spec = QtWidgets.QLabel(tr("spec_lbl_spec", "等级库:"), self)
        tools.addWidget(self.lbl_spec)
        self.combo_spec = QtWidgets.QComboBox(self)
        self.combo_spec.setFixedHeight(26)
        self.combo_spec.setMinimumWidth(230)
        self.combo_spec.currentIndexChanged.connect(self._on_selector_changed)
        tools.addWidget(self.combo_spec)
        self.btn_new_spec = QtWidgets.QPushButton("新建等级库", self)
        self.btn_new_spec.setFixedHeight(26)
        self.btn_new_spec.clicked.connect(self._new_spec)
        tools.addWidget(self.btn_new_spec)

        self.btn_select_all = QtWidgets.QPushButton("全选", self)
        self.btn_select_all.setFixedHeight(26)
        self.btn_select_all.clicked.connect(self._select_all)
        tools.addWidget(self.btn_select_all)
        self.btn_select_none = QtWidgets.QPushButton("全不选", self)
        self.btn_select_none.setFixedHeight(26)
        self.btn_select_none.clicked.connect(self._select_none)
        tools.addWidget(self.btn_select_none)
        self.btn_select_invert = QtWidgets.QPushButton("反选", self)
        self.btn_select_invert.setFixedHeight(26)
        self.btn_select_invert.clicked.connect(self._select_invert)
        tools.addWidget(self.btn_select_invert)

        tools.addStretch()
        self.txt_search = QtWidgets.QLineEdit(self)
        self.txt_search.setFixedHeight(26)
        self.txt_search.setPlaceholderText(tr("spec_search_placeholder", "搜索脚本名称、类别或所在等级库..."))
        self.txt_search.textChanged.connect(lambda _text: self._search_timer.start())
        tools.addWidget(self.txt_search, stretch=1)
        self.btn_refresh = QtWidgets.QPushButton(tr("cat_btn_refresh"), self)
        self.btn_refresh.setFixedHeight(26)
        self.btn_refresh.clicked.connect(self.reload_items)
        tools.addWidget(self.btn_refresh)
        self.lbl_count = QtWidgets.QLabel("", self)
        tools.addWidget(self.lbl_count)
        root.addLayout(tools)

        self.lbl_rule = QtWidgets.QLabel("", self)
        self.lbl_rule.setWordWrap(True)
        self.lbl_rule.setObjectName("actionHint")
        root.addWidget(self.lbl_rule)

        action_bar = make_action_bar()
        self.lbl_action_hint = QtWidgets.QLabel(
            "勾选后加入当前等级，或从当前等级移除。元件库里的记录不动；展开构件可查看真实规格行。", self)
        self.lbl_action_hint.setObjectName("actionHint")
        action_bar.addWidget(self.lbl_action_hint)
        self.lbl_checked = QtWidgets.QLabel("", self)
        action_bar.addWidget(self.lbl_checked)
        action_bar.addStretch()
        self.btn_add = make_action_button(
            tr("spec_btn_add", "批量添加到等级库"), primary=True, min_width=160)
        self.btn_add.clicked.connect(self._batch_add)
        action_bar.addWidget(self.btn_add)
        self.btn_remove = make_action_button(
            tr("spec_btn_remove", "从等级库移除"), danger=True, min_width=140)
        self.btn_remove.clicked.connect(self._batch_remove)
        action_bar.addWidget(self.btn_remove)
        root.addLayout(action_bar)

        # 主区域：左侧筛选树 + 中间树表 + 右侧详情
        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal, self)
        self.filter_tree = LibraryFilterTree(splitter)
        self.filter_tree.setMinimumWidth(180)
        self.filter_tree.setMaximumWidth(280)
        self.filter_tree.filter_changed.connect(self._on_filter_changed)

        self.model = LibraryTreeModel(checked_stems=self._checked_stems, parent=self)
        self.model.set_row_loader(self._row_loader)
        self.model.checked_changed.connect(self._update_checked_label)
        self.tree_view = LibraryTreeView(self.model, splitter)
        self.tree_view.selectionModel().currentRowChanged.connect(self._on_current_changed)
        self.tree_view.customContextMenuRequested.connect(self._on_context_menu)

        self.detail_panel = LibraryDetailPanel(splitter)
        self.detail_panel.set_row_loader(self._row_loader)
        self.detail_panel.setMinimumWidth(260)
        splitter.addWidget(self.filter_tree)
        splitter.addWidget(self.tree_view)
        splitter.addWidget(self.detail_panel)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 760, 300])
        root.addWidget(splitter, stretch=1)

        self.log = QtWidgets.QPlainTextEdit(self)
        self.log.setFixedHeight(85)
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("本页操作日志")
        root.addWidget(self.log)

        self.progress_bar_widget = InlineProgressBar(self)
        root.addWidget(self.progress_bar_widget)
        self._apply_headers()

    def _apply_headers(self):
        if hasattr(self, "model"):
            self.model.retranslate_headers()

    def retranslate_ui(self):
        if hasattr(self, "lbl_content_dir"):
            self.lbl_content_dir.setText(tr("cat_lbl_content_dir"))
        if hasattr(self, "btn_browse"):
            self.btn_browse.setText(tr("tree_btn_browse"))
        if hasattr(self, "lbl_project_dir"):
            self.lbl_project_dir.setText(tr("spec_lbl_project_dir", "项目路径:"))
        if hasattr(self, "btn_project_browse"):
            self.btn_project_browse.setText(tr("tree_btn_browse"))
        if hasattr(self, "txt_project_dir"):
            self.txt_project_dir.setPlaceholderText(
                tr("spec_project_placeholder", "选择 Plant 3D 项目根目录或等级库工作表目录..."))
        if hasattr(self, "lbl_catalog"):
            self.lbl_catalog.setText(tr("spec_lbl_catalog", "元件库:"))
        if hasattr(self, "lbl_spec"):
            self.lbl_spec.setText(tr("spec_lbl_spec", "等级库:"))
        if hasattr(self, "btn_refresh"):
            self.btn_refresh.setText(tr("cat_btn_refresh"))
        if hasattr(self, "btn_add"):
            self.btn_add.setText(tr("spec_btn_add", "批量添加到等级库"))
        if hasattr(self, "btn_remove"):
            self.btn_remove.setText(tr("spec_btn_remove", "从等级库移除"))
        if hasattr(self, "txt_search"):
            self.txt_search.setPlaceholderText(
                tr("spec_search_placeholder", "搜索脚本名称、类别或所在等级库..."))
        if hasattr(self, "model"):
            self._apply_headers()
        if hasattr(self, "filter_tree") and self._rows:
            self._rebuild_filter_tree()
        if getattr(self, "_loaded", False):
            self._apply_filter()
        if hasattr(self, "detail_panel"):
            self.detail_panel.retranslate_ui()

    def _content_dir(self):
        return self.txt_content_dir.text().strip()

    def _on_browse_content_dir(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "选择 CPak Common", self._content_dir())
        if folder:
            self.txt_content_dir.setText(folder)
            self._on_content_dir_changed()

    def _on_content_dir_changed(self):
        folder = self._content_dir()
        if not folder:
            return
        save_catalog_config({"content_dir": folder})
        self._populate_selectors()
        self.reload_items()

    def _on_browse_project_dir(self):
        start = self.txt_project_dir.text().strip() or self._project_dir
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "选择 Plant 3D 项目目录", start)
        if folder:
            self.txt_project_dir.setText(folder)
            self._on_project_dir_changed()

    def _on_project_dir_changed(self):
        value = self.txt_project_dir.text().strip()
        if not value:
            self._project_dir = ""
            self._project_spec_dir = ""
        else:
            self._project_dir, self._project_spec_dir = resolve_project_and_spec_dir(value)
            self.txt_project_dir.setText(self._project_dir or value)
        self._config["project_dir"] = self._project_dir
        self._config["project_spec_dir"] = self._project_spec_dir
        save_catalog_config({
            "project_dir": self._project_dir,
            "project_spec_dir": self._project_spec_dir,
        })
        self._populate_selectors()
        self.reload_items()

    def _populate_selectors(self):
        content = self._content_dir()
        catalogs = inventory.list_catalog_files(content)
        prev_catalog = self.combo_catalog.currentData()
        self.combo_catalog.blockSignals(True)
        self.combo_catalog.clear()
        for item in catalogs:
            self.combo_catalog.addItem(item["file"], item["path"])
        if prev_catalog:
            idx = self.combo_catalog.findData(prev_catalog)
            if idx >= 0:
                self.combo_catalog.setCurrentIndex(idx)
        self.combo_catalog.blockSignals(False)

        specs = list_spec_files(
            content_dir=content,
            project_spec_dir=self._project_spec_dir,
            include_content_dir=False)
        prev_spec = self.combo_spec.currentData()
        self.combo_spec.blockSignals(True)
        self.combo_spec.clear()
        for item in specs:
            self.combo_spec.addItem(item["file"], item["path"])
        if prev_spec:
            idx = self.combo_spec.findData(prev_spec)
            if idx >= 0:
                self.combo_spec.setCurrentIndex(idx)
        self.combo_spec.blockSignals(False)
        self._apply_destination_lock()

    def _apply_destination_lock(self):
        self.combo_spec.setEnabled(True)
        if hasattr(self, "btn_new_spec"):
            self.btn_new_spec.setEnabled(True)
        where = self._project_spec_dir or "尚未指定项目目录"
        self.lbl_rule.setText(
            "选择任意元件库与项目等级库（%s），勾选构件即可加入或移出；新建元件库请到「发布与元件库」页。"
            % where
        )

    def _note(self, message, to_log=True):
        text = str(message or "").strip()
        if not text:
            return
        if to_log and hasattr(self, "log"):
            self.log.appendPlainText(text)
        self.status_message.emit(text)

    def _new_spec(self):
        if not self._project_spec_dir or not os.path.isdir(self._project_spec_dir):
            QtWidgets.QMessageBox.information(
                self, "新建等级库", "请先指定项目根目录或等级库工作表目录。")
            return
        asked = ask_new_spec(self)
        if not asked:
            return
        name, include_pipe = asked
        try:
            clean_library_stem(name)
            info = create_project_spec(
                self._project_spec_dir, name, include_pipe=include_pipe)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "新建等级库", str(exc))
            return
        inventory.clear_inventory_caches()
        self._populate_selectors()
        idx = self.combo_spec.findData(info["spec_path"])
        if idx >= 0:
            self.combo_spec.setCurrentIndex(idx)
        note = "已新建等级库 " + info["spec_file"]
        if info.get("pipe_note"):
            note += "。" + info["pipe_note"]
        dcf_info = info.get("dcf_register") or {}
        if dcf_info.get("message"):
            note += "。" + dcf_info["message"]
        self._note(note)

    def _on_selector_changed(self, _index):
        self._apply_destination_lock()
        if self._loaded:
            self.reload_items()

    # ---- 后台扫描 ----

    def reload_items(self):
        content = self._content_dir()
        catalog_path = self.combo_catalog.currentData() or ""
        spec_path = self.combo_spec.currentData() or ""
        if not content or not os.path.isdir(content):
            self._rows = []
            self._apply_filter()
            self.lbl_count.setText("请先选择 CPak Common 目录")
            return

        if self._scan_task is not None and self._scan_task.is_running():
            self._scan_task.cancel()
        self._scan_gen += 1
        gen = self._scan_gen
        self.btn_refresh.setEnabled(False)
        self.lbl_count.setText("正在检索...")
        self._show_progress("正在检索 CustomScripts 与所选元件库/等级库...")

        self._scan_task = ThreadTask(
            lambda progress, token: self._scan_worker(
                content, catalog_path, spec_path, gen, progress, token),
            parent=self, name="spec-scan")
        self._scan_task.finished.connect(self._on_scan_finished)
        self._scan_task.failed.connect(self._on_scan_failed)
        self._scan_task.start()

    def _scan_worker(self, content, catalog_path, spec_path, gen, progress, token):
        progress("正在读取元件库构件模板...")
        templates = inventory.read_catalog_templates(catalog_path)
        token.check()

        progress("正在索引 CustomScripts 脚本...")
        script_index = inventory.custom_script_paths(content, scripts_root=self._scripts_root)
        token.check()

        progress("正在检索全部等级库归属...")
        spec_dirs = inventory.spec_dirs_for(content, self._project_spec_dir)
        spec_index = inventory.build_spec_index(spec_dirs)
        token.check()

        rows = []
        total = len(templates)
        for index, (key, meta) in enumerate(templates.items(), 1):
            token.check()
            path = script_index.get(key, "")
            stem = meta["stem"]
            title = meta.get("title") or ""
            group = meta.get("group") or ""
            if path:
                job = inventory.inspect_script_cached(path, auto_generate_sizes=False)
                if (job.get("domain") or "") == "equipment":
                    continue
                stem = job.get("stem") or stem
                title = job.get("tooltip_short") or title
                group = job.get("group") or group
            spec_map = spec_index.get(key) or {}
            specs = []
            for sp_path, sp_meta in sorted(spec_map.items(), key=lambda kv: (kv[1].get("file") or "").lower()):
                specs.append({
                    "path": sp_path,
                    "file": sp_meta.get("file") or os.path.basename(sp_path),
                    "count": int(sp_meta.get("count") or 0),
                    "unit": sp_meta.get("unit") or "",
                })
            cur_spec_rows = 0
            if spec_path:
                for sp in specs:
                    if inventory._norm(sp["path"]) == inventory._norm(spec_path):
                        cur_spec_rows = sp["count"]
                        break
            thumb = meta.get("thumb") or ""
            if not thumb and path:
                thumb = inventory.local_preview_for_script(path)
            if not thumb:
                thumb = inventory.find_script_thumbnail_cached(content, stem)
            rows.append({
                "stem": stem,
                "title": title,
                "path": path,
                "group": group,
                "catalog_rows": int(meta.get("count") or 0),
                "spec_rows": cur_spec_rows,
                "specs": specs,
                "catalogs": [{
                    "script_name": stem,
                    "catalog_file": os.path.basename(catalog_path),
                    "catalog_path": catalog_path,
                    "size_count": int(meta.get("count") or 0),
                    "description": meta.get("title") or stem,
                    "domain": meta.get("group") or "",
                }] if catalog_path else [],
                "thumb": thumb,
            })
            if index % 40 == 0:
                progress("正在检索元件库构件... 已处理 %d / %d" % (index, total))
        rows.sort(key=lambda r: ((r["group"] or "ZZZ").upper(), r["stem"].upper()))
        return gen, rows

    def _on_scan_finished(self, result):
        gen, rows = result
        if gen != self._scan_gen:
            return
        self._scan_task = None
        self.btn_refresh.setEnabled(True)
        self._hide_progress()
        self._rows = rows
        self._active_filter = ("all", None)
        self._rebuild_filter_tree()
        self._apply_filter()

    def _on_scan_failed(self, detail):
        self._scan_task = None
        self.btn_refresh.setEnabled(True)
        self._hide_progress()
        self.lbl_count.setText("检索失败")
        self._note("等级库检索失败: " + detail.strip().splitlines()[-1])

    # ---- 筛选与树表渲染 ----

    def _row_loader(self, item):
        source = item.get("_row_source") or ""
        if source:
            return inventory.rows_for_tree(source, item.get("stem") or "", limit=500)
        return []

    def _on_filter_changed(self, key, value):
        self._active_filter = (key or "all", value)
        self._apply_filter()

    def _rebuild_filter_tree(self):
        content = self._content_dir()
        spec_path = self.combo_spec.currentData() or ""
        rows = self._rows
        # 类别
        cats = {}
        for r in rows:
            g = (r.get("group") or "Other").strip() or "Other"
            cats[g] = cats.get(g, 0) + 1
        cat_items = [
            {"key": "category", "value": g, "label": group_label(g), "count": cats[g]}
            for g in sorted(cats, key=lambda x: x.upper())
        ]
        in_cur = sum(1 for r in rows if r.get("spec_rows", 0) > 0)
        not_cur = len(rows) - in_cur
        multi_spec = sum(1 for r in rows if len(r.get("specs") or []) > 1)
        no_spec = sum(1 for r in rows if len(r.get("specs") or []) == 0)
        status_items = [
            {"key": "status", "value": "in_current", "label": tr("lib_status_in_current", "已加入当前等级库"), "count": in_cur},
            {"key": "status", "value": "not_in_current", "label": tr("lib_status_not_in_current", "未加入当前等级库"), "count": not_cur},
            {"key": "status", "value": "multi_spec", "label": tr("lib_status_multi_spec", "已加入多个等级库"), "count": multi_spec},
            {"key": "status", "value": "not_in_spec", "label": tr("lib_status_not_in_spec", "未加入任何等级库"), "count": no_spec},
        ]
        # 各等级库归属计数
        spec_counts = {}
        for r in rows:
            for s in r.get("specs") or []:
                p = s.get("path") or ""
                spec_counts[p] = spec_counts.get(p, 0) + 1
        spec_items = []
        for item in list_spec_files(
                content_dir=content, project_spec_dir=self._project_spec_dir,
                include_content_dir=False):
            p = item["path"]
            cnt = spec_counts.get(p)
            if not cnt:
                # 其他目录的等级库（如 CPak Common）也可能有归属
                continue
            spec_items.append({"key": "spec", "value": p, "label": item["file"], "count": cnt})
        # 补充不在当前项目目录但在 spec 归属中出现的等级库
        known = {i["value"] for i in spec_items}
        for p, cnt in sorted(spec_counts.items(), key=lambda kv: os.path.basename(kv[0]).lower()):
            if p and p not in known:
                spec_items.append({"key": "spec", "value": p,
                                   "label": os.path.basename(p), "count": cnt})

        sections = [
            {"title": tr("lib_section_category", "类别"), "items": cat_items},
            {"title": tr("lib_section_status", "当前等级库状态"), "items": status_items},
            {"title": tr("lib_section_spec", "等级库归属"), "items": spec_items},
        ]
        selected_label = "%s (%d)" % (tr("lib_filter_all", "全部构件"), len(rows))
        self.filter_tree.set_filters(selected_label, sections)

    def _match_filter(self, row, key, value):
        if not key or key == "all":
            return True
        if key == "category":
            return ((row.get("group") or "Other").strip() or "Other") == value
        if key == "status":
            if value == "in_current":
                return row.get("spec_rows", 0) > 0
            if value == "not_in_current":
                return row.get("spec_rows", 0) <= 0
            if value == "multi_spec":
                return len(row.get("specs") or []) > 1
            if value == "not_in_spec":
                return len(row.get("specs") or []) == 0
            return True
        if key == "spec":
            norm = inventory._norm(str(value or ""))
            return any(inventory._norm(s.get("path") or "") == norm for s in (row.get("specs") or []))
        return True

    def _apply_filter(self):
        q = self.txt_search.text().strip().lower()
        key, value = self._active_filter
        filtered = []
        for r in self._rows:
            if not self._match_filter(r, key, value):
                continue
            if q:
                hay = " ".join([
                    r.get("stem") or "", r.get("title") or "", r.get("group") or "",
                    " ".join(s.get("file", "") for s in (r.get("specs") or [])),
                ]).lower()
                if q not in hay:
                    continue
            filtered.append(r)
        self._visible_rows = filtered
        self._fill_model()

    def _make_display_item(self, row):
        stem = row["stem"]
        title = (row.get("title") or "").strip()
        display_name = f"{title} ({stem})" if title and title != stem else stem
        spec_path = self.combo_spec.currentData() or ""
        catalog_path = self.combo_catalog.currentData() or ""
        specs = row.get("specs") or []
        if specs:
            parts = [f"{s['file']}({s['count']})" for s in specs]
            specs_text = " + ".join(parts[:2])
            if len(parts) > 2:
                specs_text = f"{specs[0]['file']} 等 {len(parts)} 库"
        else:
            specs_text = "未加入任何等级库"

        if row["spec_rows"] > 0:
            status = "已加入当前等级（%d 行）" % row["spec_rows"]
            fg = "#2A704E"
        elif row["catalog_rows"] > 0:
            status = "未加入当前等级（可从元件库添加）"
            fg = "#B54708"
        else:
            status = "元件库中无此构件"
            fg = "#667085"

        # 树表展开真实规格行的数据源：优先当前等级库，其次当前元件库，最后脚本 CSV
        if row["spec_rows"] > 0 and spec_path:
            row_source = spec_path
        elif row["catalog_rows"] > 0 and catalog_path:
            row_source = catalog_path
        else:
            row_source = row.get("path") or ""

        tip_lines = [f"构件: {display_name}", f"脚本名: {stem}", f"类别: {row.get('group') or '-'}"]
        if row.get("path"):
            tip_lines.append(f"脚本路径: {row['path']}")
        cats = row.get("catalogs") or []
        if cats:
            tip_lines.append("所在元件库: " + "；".join(
                f"{c.get('catalog_file')}（{c.get('size_count')} 条）" for c in cats))
        if specs:
            tip_lines.append("所在等级库: " + "；".join(
                f"{s['file']}（{s['count']} 行）" for s in specs))
        else:
            tip_lines.append("所在等级库: 未加入任何等级库")

        item = dict(row)
        item.update({
            "display_name": title or stem,
            "_name": display_name,
            "_category": group_label(row.get("group") or ""),
            "_count": str(row.get("catalog_rows", 0)),
            "_count_value": row.get("catalog_rows", 0),
            "_libs": specs_text,
            "_status": status,
            "_fg": fg,
            "_thumb": row.get("thumb") or "",
            "_preview": row.get("thumb") or "",
            "_tip": "\n".join(tip_lines),
            "_row_source": row_source,
            "_checkable": True,
        })
        return item

    def _fill_model(self):
        display_items = [self._make_display_item(r) for r in self._visible_rows]
        groups = {}
        order = []
        for item in display_items:
            g = (item.get("group") or "Other").strip() or "Other"
            if g not in groups:
                groups[g] = []
                order.append(g)
            groups[g].append(item)
        order.sort(key=lambda x: x.upper())
        grouped = []
        for g in order:
            items = groups[g]
            in_cur = sum(1 for it in items if it.get("spec_rows", 0) > 0)
            grouped.append({
                "key": g,
                "label": group_label(g),
                "subtitle": tr("lib_group_subtitle_count", "{n} 项").format(n=len(items))
                            + " · " + (
                                "已加入当前等级 %d" % in_cur
                                if tr("lib_th_check", "勾选") == "勾选"
                                else "In current spec %d" % in_cur),
                "items": items,
            })
        self.model.set_groups(grouped)
        self.tree_view.expandToDepth(0)
        if hasattr(self, "detail_panel"):
            self.detail_panel.clear()
        self.lbl_count.setText("共 %d 个自定义构件" % len(display_items))
        self._update_checked_label()

    def _on_current_changed(self, current, _previous):
        item = self.model.item_for_index(current) if current.isValid() else None
        if item:
            self.detail_panel.set_item(item, content_dir=self._content_dir())
        else:
            self.detail_panel.clear()

    def _on_context_menu(self, pos):
        index = self.tree_view.indexAt(pos)
        if not index.isValid():
            return
        item = self.model.item_for_index(index)
        if not item:
            return
        menu = QtWidgets.QMenu(self)
        act_details = menu.addAction("在右侧查看详情")
        act_expand = menu.addAction("展开查看真实规格行")
        act_sizes = menu.addAction("查看完整规格明细...")
        py_path = item.get("path") or ""
        act_open_py = menu.addAction("用系统默认程序打开脚本 (.py)")
        act_open_py.setEnabled(bool(py_path and os.path.isfile(py_path)))
        chosen = menu.exec(self.tree_view.viewport().mapToGlobal(pos))
        if chosen == act_details:
            self.tree_view.setCurrentIndex(index)
        elif chosen == act_expand:
            self.tree_view.expand(index)
        elif chosen == act_sizes:
            self._show_size_dialog(item)
        elif chosen == act_open_py:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(os.path.abspath(py_path)))

    def _show_size_dialog(self, item):
        from .size_detail_dialog import SizeDetailDialog
        SizeDetailDialog.show_for(self, item, content_dir=self._content_dir())

    # ---- 勾选操作 ----

    def _select_all(self):
        self.model.set_all_checked(True)

    def _select_none(self):
        self.model.set_all_checked(False)

    def _select_invert(self):
        self.model.invert_checked()

    def _checked_rows(self):
        return [r for r in self._visible_rows if r["stem"].upper() in self._checked_stems]

    def _update_checked_label(self):
        cnt = len(self._checked_rows())
        self.lbl_checked.setText("已勾选 %d 项" % cnt if cnt else "")

    def _selector_error(self, need_catalog=True):
        if not self._content_dir() or not os.path.isdir(self._content_dir()):
            return "请先选择有效的 CPak Common 目录。"
        if need_catalog and not (self.combo_catalog.currentData() or ""):
            return "请先选择一个元件库 (.acat/.pcat)。"
        if not (self.combo_spec.currentData() or ""):
            return "请先选择一个等级库 (.pspc)。"
        return ""

    # ---- 批量加入 / 移除 ----

    def _batch_add(self):
        error = self._selector_error(need_catalog=True)
        if error:
            QtWidgets.QMessageBox.information(self, "批量添加到等级库", error)
            return
        rows = self._checked_rows()
        if not rows:
            QtWidgets.QMessageBox.information(self, "批量添加到等级库", "请先勾选要添加的构件。")
            return
        if self._write_task is not None and self._write_task.is_running():
            QtWidgets.QMessageBox.information(self, "正在处理", "上一个写入任务尚未完成，请稍候。")
            return

        catalog_path = self.combo_catalog.currentData()
        spec_path = self.combo_spec.currentData()
        ans = QtWidgets.QMessageBox.question(
            self, "确认批量添加到等级库",
            "将 %d 个勾选构件写入等级库：\n%s\n\n元件库：%s" % (
                len(rows), os.path.basename(spec_path), os.path.basename(catalog_path)),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No)
        if ans != QtWidgets.QMessageBox.Yes:
            return

        def _work(progress, token):
            ok = skipped = 0
            rows_written = 0
            errors = []
            dcf_notes = []
            for i, item in enumerate(rows, 1):
                token.check()
                progress((i, len(rows), item["stem"]))
                if item["catalog_rows"] <= 0:
                    skipped += 1
                    continue
                try:
                    out = add_catalog_item_to_spec(
                        catalog_path, spec_path, item["stem"])
                    ok += 1
                    rows_written += int(out.get("added_rows") or 0)
                    dcf_msg = (out.get("dcf_register") or {}).get("message") or ""
                    if dcf_msg and dcf_msg not in dcf_notes:
                        dcf_notes.append(dcf_msg)
                except Exception as exc:
                    errors.append("%s: %s" % (item["stem"], exc))
            return ok, skipped, rows_written, errors, dcf_notes

        self._start_write(_work, "正在写入等级库...")

    def _batch_remove(self):
        error = self._selector_error(need_catalog=False)
        if error:
            QtWidgets.QMessageBox.information(self, "从等级库移除", error)
            return
        rows = [r for r in self._checked_rows() if r["spec_rows"] > 0]
        if not rows:
            QtWidgets.QMessageBox.information(
                self, "从等级库移除", "请勾选已加入当前等级库的构件。")
            return
        if self._write_task is not None and self._write_task.is_running():
            QtWidgets.QMessageBox.information(self, "正在处理", "上一个写入任务尚未完成，请稍候。")
            return

        spec_path = self.combo_spec.currentData()
        names = "、".join(r["stem"] for r in rows[:8])
        if len(rows) > 8:
            names += " 等共 %d 个构件" % len(rows)
        ans = QtWidgets.QMessageBox.question(
            self, "确认从等级库移除",
            "确定要从等级库 %s 中移除以下 %d 个构件吗？\n\n【%s】\n\n"
            "元件库中的记录不会受影响。" % (os.path.basename(spec_path), len(rows), names),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No)
        if ans != QtWidgets.QMessageBox.Yes:
            return

        def _work(progress, token):
            ok = 0
            removed_rows = 0
            errors = []
            for i, item in enumerate(rows, 1):
                token.check()
                progress((i, len(rows), item["stem"]))
                try:
                    out = remove_item_from_spec(spec_path, item["stem"])
                    if out.get("ok"):
                        ok += 1
                        removed_rows += int(out.get("removed_rows") or 0)
                except Exception as exc:
                    errors.append("%s: %s" % (item["stem"], exc))
            return ok, 0, removed_rows, errors

        self._start_write(_work, "正在从等级库移除...")

    def _start_write(self, work, text):
        self.btn_add.setEnabled(False)
        self.btn_remove.setEnabled(False)
        self.btn_refresh.setEnabled(False)
        self._show_progress(text, 0, 0)

        def _wrapped(progress, token):
            return work(progress, token)

        self._write_task = ThreadTask(_wrapped, parent=self, name="spec-write")
        self._write_task.progress.connect(self._on_write_progress)
        self._write_task.finished.connect(self._on_write_finished)
        self._write_task.failed.connect(self._on_write_failed)
        self._write_task.start()

    def _on_write_progress(self, payload):
        i, total, stem = payload
        self._show_progress("正在处理 %d/%d: %s" % (i, total, stem), i, total)

    def _on_write_finished(self, result):
        self._write_task = None
        self.btn_add.setEnabled(True)
        self.btn_remove.setEnabled(True)
        self.btn_refresh.setEnabled(True)
        self._hide_progress()
        if len(result) == 5:
            ok, skipped, rows, errors, dcf_notes = result
        else:
            ok, skipped, rows, errors = result
            dcf_notes = []
        msg = "完成：成功 %d 个构件，共 %d 行" % (ok, rows)
        if skipped:
            msg += "，跳过 %d 个" % skipped
        if dcf_notes:
            msg += "。" + "；".join(dcf_notes[:2])
        self._note(msg)
        if errors:
            self._note("部分失败: " + "；".join(errors[:5]))
            QtWidgets.QMessageBox.warning(
                self, "部分操作失败", "\n".join(errors[:10]))
        self._checked_stems.clear()
        clear_catalog_caches()
        inventory.clear_inventory_caches()
        self.reload_items()

    def _on_write_failed(self, detail):
        self._write_task = None
        self.btn_add.setEnabled(True)
        self.btn_remove.setEnabled(True)
        self.btn_refresh.setEnabled(True)
        self._hide_progress()
        self._note("等级库写入失败: " + detail.strip().splitlines()[-1])
        QtWidgets.QMessageBox.critical(
            self, "操作失败", "等级库写入失败:\n" + detail[-1200:])

    def _show_progress(self, text, done=0, total=0):
        self.status_message.emit(text)
        if total and total > 0:
            self.progress_bar_widget.set_progress(text, done, total)
        else:
            self.progress_bar_widget.set_busy(text)

    def _hide_progress(self):
        self.progress_bar_widget.hide_bar()

    def shutdown(self):
        if self._scan_task is not None:
            self._scan_task.stop(5000)
            self._scan_task = None
        if self._write_task is not None:
            self._write_task.stop(5000)
            self._write_task = None
        if hasattr(self, "detail_panel"):
            self.detail_panel.shutdown()
