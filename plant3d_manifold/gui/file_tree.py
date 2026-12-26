# -*- coding: utf-8 -*-
import os
import re
from PySide6 import QtCore, QtGui, QtWidgets

class FileTreeWidget(QtWidgets.QWidget):
    """支持递归扫描、模糊搜索与单击即时预览的脚本目录浏览器组件。"""

    script_selected = QtCore.Signal(str) # 发射当前选中的 .py 物理全路径
    directory_changed = QtCore.Signal(str) # 发射当前浏览的根目录物理全路径
    batch_run_requested = QtCore.Signal() # 发射一键批量测试请求
    batch_stop_requested = QtCore.Signal() # 发射停止批量测试/生图请求
    batch_images_requested = QtCore.Signal() # 发射批量生成四档预览图请求
    subset_test_requested = QtCore.Signal(list) # 发射指定子集（文件夹/单脚本）测试请求
    subset_images_requested = QtCore.Signal(list) # 发射指定子集（文件夹/单脚本）生成四档图请求
    open_output_requested = QtCore.Signal() # 发射打开上次四档图输出目录请求
    export_failed_requested = QtCore.Signal() # 发射导出失败清单请求

    _ROLE_PATH = QtCore.Qt.UserRole
    _ROLE_BASE_TEXT = QtCore.Qt.UserRole + 1
    _ROLE_STATUS = QtCore.Qt.UserRole + 2
    _ROLE_DETAIL = QtCore.Qt.UserRole + 3

    def __init__(self, default_dir=None, parent=None):
        super(FileTreeWidget, self).__init__(parent)
        self._root_dir = default_dir or ""
        self._only_failed = False
        self._batch_running = False
        self._batch_kind = "test"
        self._path_items = {}
        self._setup_ui()

        if self._root_dir and os.path.exists(self._root_dir):
            self.load_directory(self._root_dir)

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # 1. 顶部目录选择条
        dir_box = QtWidgets.QWidget(self)
        dir_layout = QtWidgets.QHBoxLayout(dir_box)
        dir_layout.setContentsMargins(0, 0, 0, 0)
        dir_layout.setSpacing(4)

        self.txt_dir = QtWidgets.QLineEdit(self._root_dir, dir_box)
        self.txt_dir.setFixedHeight(26)
        self.txt_dir.setReadOnly(True)
        self.txt_dir.setToolTip(self._root_dir)
        dir_layout.addWidget(self.txt_dir, stretch=1)

        from .i18n import tr
        self.btn_browse = QtWidgets.QPushButton(tr("tree_btn_browse"), dir_box)
        self.btn_browse.setFixedHeight(26)
        self.btn_browse.clicked.connect(self._on_browse_dir)
        dir_layout.addWidget(self.btn_browse)

        layout.addWidget(dir_box)

        # 2. 批量测试操作条（一键测试全部 / 生成四档图 / 仅看失败）
        batch_box = QtWidgets.QWidget(self)
        batch_layout = QtWidgets.QHBoxLayout(batch_box)
        batch_layout.setContentsMargins(0, 0, 0, 0)
        batch_layout.setSpacing(4)

        self.btn_batch_run = QtWidgets.QPushButton(tr("btn_batch_run", "一键测试全部"), batch_box)
        self.btn_batch_run.setFixedHeight(26)
        self.btn_batch_run.setProperty("primary", "true")
        self.btn_batch_run.clicked.connect(self._on_batch_btn_clicked)
        batch_layout.addWidget(self.btn_batch_run, stretch=1)

        self.btn_batch_images = QtWidgets.QPushButton(tr("btn_batch_images", "生成四档图..."), batch_box)
        self.btn_batch_images.setFixedHeight(26)
        self.btn_batch_images.setToolTip(
            tr("btn_batch_images_tip", "选择输出目录，按原相对子目录批量生成 _640/_200/_64/_32 规范预览图")
        )
        self.btn_batch_images.clicked.connect(self._on_batch_images_clicked)
        batch_layout.addWidget(self.btn_batch_images)

        layout.addWidget(batch_box)

        # 3. 搜索过滤框（单独一行占满，输入空间更宽敞）
        self.txt_search = QtWidgets.QLineEdit(self)
        self.txt_search.setFixedHeight(26)
        self.txt_search.setPlaceholderText(tr("tree_search_placeholder"))
        self.txt_search.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.txt_search)

        # 4. 选项与快捷操作条（仅看失败 / 跳过已有 / 打开输出 / 导出失败）
        opt_box = QtWidgets.QWidget(self)
        opt_layout = QtWidgets.QHBoxLayout(opt_box)
        opt_layout.setContentsMargins(0, 0, 0, 0)
        opt_layout.setSpacing(6)

        self.chk_only_failed = QtWidgets.QCheckBox(tr("chk_only_failed", "仅看失败"), opt_box)
        self.chk_only_failed.toggled.connect(self._on_only_failed_toggled)
        opt_layout.addWidget(self.chk_only_failed)

        self.chk_skip_existing = QtWidgets.QCheckBox(tr("chk_skip_existing", "跳过已有"), opt_box)
        self.chk_skip_existing.setToolTip(
            tr("chk_skip_existing_tip", "若输出目录已存在该脚本全部 4 张非空预览图则直接跳过")
        )
        opt_layout.addWidget(self.chk_skip_existing)
        opt_layout.addStretch(1)

        self.btn_open_output = QtWidgets.QPushButton(tr("btn_open_output", "打开输出"), opt_box)
        self.btn_open_output.setFixedHeight(22)
        self.btn_open_output.setVisible(False)
        self.btn_open_output.clicked.connect(lambda: self.open_output_requested.emit())
        opt_layout.addWidget(self.btn_open_output)

        self.btn_export_failed = QtWidgets.QPushButton(tr("btn_export_failed", "导出失败"), opt_box)
        self.btn_export_failed.setFixedHeight(22)
        self.btn_export_failed.setVisible(False)
        self.btn_export_failed.clicked.connect(lambda: self.export_failed_requested.emit())
        opt_layout.addWidget(self.btn_export_failed)

        layout.addWidget(opt_box)

        # 4. 目录树形控件（支持右键对单个文件夹/单脚本操作）
        self.tree = QtWidgets.QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setAnimated(True)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.currentItemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree, stretch=1)

        # 5. 底部统计与批量测试结果摘要
        self.lbl_count = QtWidgets.QLabel("未加载目录", self)
        layout.addWidget(self.lbl_count)

        self.lbl_batch_summary = QtWidgets.QLabel("", self)
        self.lbl_batch_summary.setVisible(False)
        layout.addWidget(self.lbl_batch_summary)

    def load_directory(self, folder_path):
        """递归加载指定目录中的所有 Python 构件脚本。"""
        if not os.path.exists(folder_path):
            return

        self._root_dir = folder_path
        self.txt_dir.setText(os.path.basename(folder_path) or folder_path)
        self.txt_dir.setToolTip(folder_path)
        self.directory_changed.emit(folder_path)

        self.tree.blockSignals(True)
        self.tree.clear()
        self._path_items.clear()

        total_py_count = [0]
        self._populate_tree(self.tree.invisibleRootItem(), folder_path, total_py_count)
        self.tree.blockSignals(False)

        self._total_count = total_py_count[0]
        self.lbl_batch_summary.setVisible(False)
        self.lbl_batch_summary.setText("")
        self.retranslate_ui()
        if self.txt_search.text().strip() or self._only_failed:
            self._apply_filters()

        # 默认不自动打开任何脚本，保持空白起点，方便直接粘贴代码测试。

    def retranslate_ui(self):
        from .i18n import tr, current_language
        if hasattr(self, "btn_browse"):
            self.btn_browse.setText(tr("tree_btn_browse"))
            self.btn_browse.setEnabled(not self._batch_running)
        if hasattr(self, "txt_search"):
            self.txt_search.setPlaceholderText(tr("tree_search_placeholder"))
        if hasattr(self, "btn_batch_run"):
            if self._batch_running:
                stop_key = "btn_batch_stop_images" if self._batch_kind == "images" else "btn_batch_stop"
                stop_fallback = "停止生成" if self._batch_kind == "images" else "停止测试"
                self.btn_batch_run.setText(tr(stop_key, stop_fallback))
            else:
                self.btn_batch_run.setText(tr("btn_batch_run", "一键测试全部"))
        if hasattr(self, "btn_batch_images"):
            self.btn_batch_images.setText(tr("btn_batch_images", "生成四档图..."))
            self.btn_batch_images.setToolTip(
                tr("btn_batch_images_tip", "选择输出目录，按原相对子目录批量生成 _640/_200/_64/_32 规范预览图")
            )
            self.btn_batch_images.setEnabled(not self._batch_running)
        if hasattr(self, "chk_only_failed"):
            self.chk_only_failed.setText(tr("chk_only_failed", "仅看失败"))
        if hasattr(self, "chk_skip_existing"):
            self.chk_skip_existing.setText(tr("chk_skip_existing", "跳过已有"))
            self.chk_skip_existing.setToolTip(
                tr("chk_skip_existing_tip", "若输出目录已存在该脚本全部 4 张非空预览图则直接跳过")
            )
            self.chk_skip_existing.setEnabled(not self._batch_running)
        if hasattr(self, "btn_open_output"):
            self.btn_open_output.setText(tr("btn_open_output", "打开输出"))
        if hasattr(self, "btn_export_failed"):
            self.btn_export_failed.setText(tr("btn_export_failed", "导出失败"))
        cnt = getattr(self, "_total_count", 0)
        if current_language() == "zh":
            self.lbl_count.setText(f"共 {cnt} 个构件脚本")
        else:
            self.lbl_count.setText(f"{cnt} scripts")

    def _on_batch_btn_clicked(self):
        if self._batch_running:
            self.batch_stop_requested.emit()
        else:
            self.batch_run_requested.emit()

    def _on_batch_images_clicked(self):
        if not self._batch_running:
            self.batch_images_requested.emit()

    def set_batch_running(self, running: bool, kind: str = "test"):
        """切换批量任务按钮状态（运行中区分“停止测试/停止生成”并禁用目录切换）。"""
        self._batch_running = bool(running)
        if running:
            self._batch_kind = kind or "test"
        self.retranslate_ui()

    def set_action_buttons(self, show_open_output: bool = False, show_export_failed: bool = False):
        """按需显示「打开输出」和「导出失败」快捷按钮。"""
        if hasattr(self, "btn_open_output"):
            self.btn_open_output.setVisible(bool(show_open_output))
        if hasattr(self, "btn_export_failed"):
            self.btn_export_failed.setVisible(bool(show_export_failed))

    def collect_item_scripts(self, item):
        """收集某个树节点下的所有脚本路径（单文件或文件夹递归）。"""
        if item is None:
            return []
        path = item.data(0, self._ROLE_PATH)
        if path and path.endswith(".py"):
            return [path]
        result = []

        def _walk(node):
            for i in range(node.childCount()):
                child = node.child(i)
                p = child.data(0, self._ROLE_PATH)
                if p and p.endswith(".py"):
                    result.append(p)
                else:
                    _walk(child)

        _walk(item)
        return result

    def _on_tree_context_menu(self, pos):
        """右键菜单：支持对单个文件夹或单个脚本测试或生成四档规范预览图。"""
        item = self.tree.itemAt(pos)
        if item is None or self._batch_running:
            return
        scripts = self.collect_item_scripts(item)
        if not scripts:
            return
        is_single = (len(scripts) == 1 and bool(item.data(0, self._ROLE_PATH)))
        menu = QtWidgets.QMenu(self)
        act_test = menu.addAction("测试该脚本" if is_single else f"测试该目录 ({len(scripts)} 个)")
        act_images = menu.addAction("生成四档图..." if is_single else f"生成该目录四档图 ({len(scripts)} 个)...")
        chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if chosen == act_test:
            self.subset_test_requested.emit(scripts)
        elif chosen == act_images:
            self.subset_images_requested.emit(scripts)

    def get_failed_results(self):
        """返回当前所有失败项列表：[(py_path, detail), ...]。"""
        failed = []
        for path in self.iter_script_paths(visible_only=False):
            status, detail = self.get_script_test_result(path)
            if status == "fail":
                failed.append((path, detail))
        return failed

    def set_batch_summary(self, text: str):
        """在目录树底部展示批量测试统计摘要。"""
        clean = (text or "").strip()
        self.lbl_batch_summary.setText(clean)
        self.lbl_batch_summary.setVisible(bool(clean))

    def iter_script_paths(self, visible_only: bool = True):
        """按树顺序返回当前目录下所有（或当前可见的）脚本路径。"""
        result = []

        def _walk(item):
            for i in range(item.childCount()):
                child = item.child(i)
                if visible_only and child.isHidden():
                    continue
                path = child.data(0, self._ROLE_PATH)
                if path and path.endswith(".py"):
                    result.append(path)
                else:
                    _walk(child)

        _walk(self.tree.invisibleRootItem())
        return result

    def reset_test_statuses(self):
        """清除所有脚本项的批量测试状态标记。"""
        for path in list(self._path_items.keys()):
            self.set_script_test_status(path, "clear", "")

    def set_script_test_status(self, py_path: str, status: str, detail: str = ""):
        """更新目录树中指定脚本的测试状态图标、颜色与悬浮提示。"""
        item = self._path_items.get(os.path.normcase(os.path.abspath(py_path)))
        if item is None:
            return
        base_text = item.data(0, self._ROLE_BASE_TEXT) or item.text(0)
        item.setData(0, self._ROLE_STATUS, status)
        item.setData(0, self._ROLE_DETAIL, detail or "")

        if status == "pass":
            item.setText(0, f"✓ {base_text}")
            item.setForeground(0, QtGui.QBrush(QtGui.QColor("#15803D")))
        elif status == "fail":
            item.setText(0, f"✗ {base_text}")
            item.setForeground(0, QtGui.QBrush(QtGui.QColor("#B91C1C")))
        elif status == "running":
            item.setText(0, f"⏳ {base_text}")
            item.setForeground(0, QtGui.QBrush(QtGui.QColor("#1D4ED8")))
        else:
            item.setText(0, base_text)
            item.setData(0, QtCore.Qt.ForegroundRole, None)

        tip = f"{base_text}\n{py_path}"
        if detail:
            tip += f"\n{detail}"
        item.setToolTip(0, tip)

        if self._only_failed:
            self._apply_filters()

    def get_script_test_result(self, py_path: str):
        """读取某脚本最近一次批量测试的 (status, detail)。"""
        if not py_path:
            return "", ""
        item = self._path_items.get(os.path.normcase(os.path.abspath(py_path)))
        if item is None:
            return "", ""
        return (
            item.data(0, self._ROLE_STATUS) or "",
            item.data(0, self._ROLE_DETAIL) or "",
        )

    def _on_only_failed_toggled(self, checked: bool):
        self._only_failed = bool(checked)
        self._apply_filters()

    def _populate_tree(self, parent_item, dir_path, counter, parent_name=""):
        try:
            entries = sorted(os.listdir(dir_path))
        except Exception:
            return

        dirs = []
        files = []
        for name in entries:
            # 下划线目录（如 _benchmarks）是内核基准/测试夹具，不进构件树。
            if name.startswith(('.', '__', '_')):
                continue
            full_path = os.path.join(dir_path, name)
            if os.path.isdir(full_path):
                dirs.append((name, full_path))
            elif name.endswith('.py') and not name.startswith('dev_') and name != 'setup.py':
                files.append((name, full_path))

        # 添加子目录
        for name, full_path in dirs:
            dir_item = QtWidgets.QTreeWidgetItem(parent_item)
            zh_dir = self._dir_label(name, parent_name)
            dir_item.setText(0, f"{zh_dir} ({name})" if zh_dir else name)
            dir_item.setToolTip(0, f"{zh_dir}\n{full_path}" if zh_dir else full_path)
            dir_item.setData(0, QtCore.Qt.UserRole, "") # 空表示文件夹
            dir_item.setExpanded(True)
            self._populate_tree(dir_item, full_path, counter, name)

        # 添加脚本文件
        for name, full_path in files:
            file_item = QtWidgets.QTreeWidgetItem(parent_item)
            # 嗅探中文名称，优先显示在左侧避免长英文文件名截断中文
            short_title = self._quick_sniff_title(full_path)
            display_text = f"{short_title} ({name})" if short_title else name
            file_item.setText(0, display_text)
            file_item.setData(0, self._ROLE_PATH, full_path)
            file_item.setData(0, self._ROLE_BASE_TEXT, display_text)
            file_item.setData(0, self._ROLE_STATUS, "")
            file_item.setData(0, self._ROLE_DETAIL, "")
            file_item.setToolTip(0, f"{short_title}\n{full_path}" if short_title else full_path)
            self._path_items[os.path.normcase(os.path.abspath(full_path))] = file_item
            counter[0] += 1

    _DIR_LABELS = {
        "custom_scripts": "自定义构件库",
        "supports": "标准支吊架库",
        "system_defaults": "系统默认脚本（本地）",
        "01_flanges": "法兰",
        "02_pipe_fittings": "管件",
        "03_valves": "阀门",
        "04_instruments": "仪器仪表",
        "05_supports": "支吊架",
        "06_equipment": "工艺设备",
        "07_specialty": "特种设备/专用件",
        "08_shxi_lok": "SHXI-LOK 卡套件",
        "09_cable_tray": "电缆桥架",
        "10_PE_socket_fusion": "PE 承插热熔管件",
        "11_PE_pipe_rack": "管骨架 PE 管件",
        "12_FRP_HGT21633": "玻璃钢管件 HG/T 21633",
        "cd_zd2010": "CD-ZD2010 电力管架图集",
        "hgt_21629": "HG/T 21629 管架标准",
        "vol1_non_integral_pipes": "第一卷 非整体式管架",
        "vol2_integral_pipes": "第二卷 整体式管架",
        "vol3_intermediate_connectors": "第三卷 中间连接件",
        "vol4_structural_connectors": "第四卷 结构连接件",
        "vol5_variable_springs": "第五卷 可变弹簧",
        "vol6_constant_springs": "第六卷 恒力弹簧",
        "vol7_dynamic_load": "第七卷 动荷载",
        "vol8_structural_steel": "第八卷 钢结构",
        "a_parts": "A 零部件",
        "b_rigid_hangers": "B 刚性吊架",
        "c_springs": "C 弹簧",
        "d_steel_embed": "D 预埋钢结构",
        "e_guides": "E 导向支架",
        "f_trunnions": "F 耳轴",
        "g_steel_grade": "G 钢结构等级",
        "h_adjustable": "H 可调支架",
        "j_shoes": "J 管托",
        "k_limits": "K 限位装置",
        "l_cold": "L 冷管架",
        "m_nonmetal": "M 非金属支架",
        "n_equipment_steel": "N 设备钢结构",
        "p_ptfe": "P 聚四氟支架",
        "q_branch": "Q 支管连接",
        "r_struts": "R 支撑杆",
        "s_snubbers": "S 缓冲器",
        "t_hot": "T 热管架",
        "u_ubolts": "U U 型螺栓",
        "v_viscous": "V 粘滞阻尼器",
        "w_disc_springs": "W 碟簧",
        "x_spring_dampers": "X 弹簧阻尼器",
        "y_misc": "Y 杂项",
    }

    _SYSTEM_SUB_LABELS = {
        "01_支吊架_Supports": "原厂支吊架",
        "02_设备_Equipment": "原厂设备/泵",
        "03_管件_PipeFittings": "原厂管件",
        "04_阀门_Valves": "原厂阀门/执行机构",
        "05_仪表_Instruments": "原厂仪表",
    }

    def _dir_label(self, name, parent_name=""):
        if parent_name == "system_defaults":
            return self._SYSTEM_SUB_LABELS.get(name, "")
        return self._DIR_LABELS.get(name, "")

    def _quick_sniff_title(self, py_path):
        try:
            with open(py_path, 'r', encoding='utf-8', errors='ignore') as f:
                # 构件脚本普遍小于 16 KB，整读一次即可；旧实现只取前 40 行，
                # 导致 @activate 位于 40 行之后的设备脚本拿不到中文标题。
                text = f.read(262144)
            # 只在 @activate 块内取标题，避免误抓 @param 的参数提示。
            start = text.find("@activate")
            scope = text[start:start + 4096] if start >= 0 else text[:4096]
            m = re.search(r'TooltipShort\s*=\s*[uU]?["\']([^"\']+)["\']', scope)
            if m:
                return m.group(1).strip()
            # 兜底：匹配首部中文注释行（跳过 coding 声明）
            for line in text[:4096].splitlines():
                s = line.strip()
                if not s.startswith('#') or 'coding' in s:
                    continue
                comment = s.lstrip('#').strip()
                if re.search(r'[\u4e00-\u9fff]', comment):
                    # 去掉常见前缀如 "FLANGE_WN: "
                    comment = re.sub(r'^[A-Za-z0-9_]+\s*[:：]\s*', '', comment)
                    return comment[:28] + ('…' if len(comment) > 28 else '')
        except Exception:
            pass
        return ""

    def _on_item_changed(self, current, previous):
        if not current: return
        path = current.data(0, QtCore.Qt.UserRole)
        if path and path.endswith('.py'):
            self.script_selected.emit(path)

    def _on_search_changed(self, _query):
        self._apply_filters()

    def _apply_filters(self):
        q = self.txt_search.text().strip().lower()
        self._filter_tree(self.tree.invisibleRootItem(), q)

    def _filter_tree(self, item, q):
        has_visible_child = False
        for i in range(item.childCount()):
            child = item.child(i)
            path = child.data(0, self._ROLE_PATH)
            text = child.text(0).lower()

            if path and path.endswith('.py'):
                matches = not q or (q in text) or (q in os.path.basename(path).lower())
                if matches and self._only_failed:
                    matches = (child.data(0, self._ROLE_STATUS) == "fail")
                child.setHidden(not matches)
                if matches:
                    has_visible_child = True
            else:
                # 仅看失败开启时，文件夹必须按子项递归过滤，不能整棵放行
                if q and q in text and not self._only_failed:
                    self._set_subtree_hidden(child, False)
                    has_visible_child = True
                    continue
                # 否则按子项递归过滤
                sub_visible = self._filter_tree(child, q)
                child.setHidden(not sub_visible)
                if sub_visible:
                    has_visible_child = True

        return has_visible_child

    def _set_subtree_hidden(self, item, hidden):
        item.setHidden(hidden)
        for i in range(item.childCount()):
            self._set_subtree_hidden(item.child(i), hidden)

    def _on_browse_dir(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "选择脚本根目录", self._root_dir or "pyscripts")
        if folder:
            self.load_directory(folder)
