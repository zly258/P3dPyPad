# -*- coding: utf-8 -*-
import os
import re
from PySide6 import QtCore, QtGui, QtWidgets

class FileTreeWidget(QtWidgets.QWidget):
    """支持递归扫描、模糊搜索与单击即时预览的脚本目录浏览器组件。"""

    script_selected = QtCore.Signal(str) # 发射当前选中的 .py 物理全路径
    directory_changed = QtCore.Signal(str) # 发射当前浏览的根目录物理全路径

    def __init__(self, default_dir=None, parent=None):
        super(FileTreeWidget, self).__init__(parent)
        self._root_dir = default_dir or ""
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

        # 2. 搜索过滤框
        self.txt_search = QtWidgets.QLineEdit(self)
        self.txt_search.setFixedHeight(26)
        self.txt_search.setPlaceholderText(tr("tree_search_placeholder"))
        self.txt_search.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.txt_search)

        # 3. 目录树形控件
        self.tree = QtWidgets.QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setAnimated(True)
        self.tree.currentItemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree, stretch=1)

        # 4. 底部统计
        self.lbl_count = QtWidgets.QLabel("未加载目录", self)
        layout.addWidget(self.lbl_count)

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

        total_py_count = [0]
        self._populate_tree(self.tree.invisibleRootItem(), folder_path, total_py_count)
        self.tree.blockSignals(False)

        self._total_count = total_py_count[0]
        self.retranslate_ui()

        # 默认不自动打开任何脚本，保持空白起点，方便直接粘贴代码测试。

    def retranslate_ui(self):
        from .i18n import tr, current_language
        if hasattr(self, "btn_browse"):
            self.btn_browse.setText(tr("tree_btn_browse"))
        if hasattr(self, "txt_search"):
            self.txt_search.setPlaceholderText(tr("tree_search_placeholder"))
        cnt = getattr(self, "_total_count", 0)
        if current_language() == "zh":
            self.lbl_count.setText(f"共 {cnt} 个构件脚本")
        else:
            self.lbl_count.setText(f"{cnt} scripts")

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
            file_item.setData(0, QtCore.Qt.UserRole, full_path)
            file_item.setToolTip(0, f"{short_title}\n{full_path}" if short_title else full_path)
            counter[0] += 1

    _DIR_LABELS = {
        "custom_scripts": "自定义构件库",
        "supports": "标准支吊架库",
        "system_defaults": "原厂反编译脚本",
        "01_flanges": "法兰",
        "02_pipe_fittings": "管件",
        "03_valves": "阀门",
        "04_instruments": "仪器仪表",
        "05_supports": "支吊架",
        "06_equipment": "工艺设备",
        "07_specialty": "特种设备/专用件",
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
        "01_supports": "原厂支吊架",
        "02_fittings": "原厂管件",
        "03_flanges_gaskets_blinds": "原厂法兰/垫片/盲板",
        "04_pipes_nozzles_olets": "原厂管段/接管/支管台",
        "05_valves_actuators": "原厂阀门/执行机构",
        "06_instruments": "原厂仪表",
        "07_equipment_pumps": "原厂设备/泵",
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

    def _on_search_changed(self, query):
        q = query.strip().lower()
        self._filter_tree(self.tree.invisibleRootItem(), q)

    def _filter_tree(self, item, q):
        has_visible_child = False
        for i in range(item.childCount()):
            child = item.child(i)
            path = child.data(0, QtCore.Qt.UserRole)
            text = child.text(0).lower()

            if path and path.endswith('.py'):
                matches = not q or (q in text) or (q in os.path.basename(path).lower())
                child.setHidden(not matches)
                if matches:
                    has_visible_child = True
            else:
                # 文件夹自身命中（含中文别名/英文目录名）时整棵子树保留
                if q and q in text:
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
