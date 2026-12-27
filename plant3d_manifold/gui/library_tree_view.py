# -*- coding: utf-8 -*-
"""元件库 / 等级库共用树表组件：

- ThumbnailIconProvider: 后台线程解码缩略图，主线程仅做缓存命中查询；
- LibraryTreeModel: QAbstractItemModel 虚拟化树模型，支持分组/勾选/排序，
  构件节点展开时按需异步加载真实规格行（来自 SQLite 元件库/等级库或脚本 CSV）；
- LibraryTreeView: 统一列宽与交互的树视图；
- LibraryFilterTree: 左侧导航筛选树（全部 / 类别 / 元件库 / 等级库 / 状态）；
- LibraryDetailPanel: 右侧详情面板（大图、归属库、真实规格行预览）。
"""

import os

from PySide6 import QtCore, QtGui, QtWidgets

from . import theme
from .i18n import tr, group_label
from .thumbnails import show_image_preview_dialog


# ---------------------------------------------------------------------------
# 树表模型
# ---------------------------------------------------------------------------

class _Node(object):
    __slots__ = (
        "kind", "parent", "children", "row", "item", "data", "label",
        "subtitle", "key", "rows_loaded", "generation",
    )

    def __init__(self, kind, parent=None, item=None, data=None,
                 label="", subtitle="", key=""):
        self.kind = kind          # root / group / item / row / placeholder
        self.parent = parent
        self.children = []
        self.row = 0
        self.item = item
        self.data = data
        self.label = label
        self.subtitle = subtitle
        self.key = key
        self.rows_loaded = False
        self.generation = 0


class _RowFetchSignals(QtCore.QObject):
    done = QtCore.Signal(object, int, object)


class _RowWorker(QtCore.QRunnable):
    def __init__(self, loader, item, node, gen, signals):
        super(_RowWorker, self).__init__()
        self._loader = loader
        self._item = item
        self._node = node
        self._gen = gen
        self._signals = signals

    def run(self):
        rows = []
        try:
            rows = self._loader(self._item) or []
        except Exception:
            rows = []
        try:
            self._signals.done.emit(self._node, self._gen, rows)
        except RuntimeError:
            pass


class LibraryTreeModel(QtCore.QAbstractItemModel):
    """支持分组、三态勾选、排序与按需加载真实规格行的树模型。"""

    COL_CHECK = 0
    COL_NAME = 1
    COL_CATEGORY = 2
    COL_COUNT = 3
    COL_LIBS = 4
    COL_STATUS = 5

    @staticmethod
    def _default_headers():
        return [
            tr("lib_th_check", "勾选"),
            tr("lib_th_name", "构件名称 / 规格说明"),
            tr("lib_th_cat", "类别 / 规格"),
            tr("lib_th_count", "规格数 / 物料码"),
            tr("lib_th_libs", "所在库 / 工程数据"),
            tr("lib_th_status", "状态 / ISO·参数"),
        ]

    def retranslate_headers(self):
        self.HEADERS = self._default_headers()
        self.headerDataChanged.emit(QtCore.Qt.Horizontal, 0, len(self.HEADERS) - 1)

    checked_changed = QtCore.Signal()

    def __init__(self, checked_stems=None, row_loader=None, parent=None):
        super(LibraryTreeModel, self).__init__(parent)
        self._root = _Node("root")
        self._checked = checked_stems if checked_stems is not None else set()
        self._checked_ref = checked_stems is not None
        self._row_loader = row_loader
        self._generation = 0
        self._groups = []
        self._item_nodes = []
        self._item_nodes_by_stem = {}
        self.HEADERS = self._default_headers()
        self._fetch_signals = _RowFetchSignals(self)
        self._fetch_signals.done.connect(self._on_rows_loaded)

    # ---- 数据装载 ----

    def set_row_loader(self, loader):
        self._row_loader = loader

    def set_groups(self, groups):
        """groups: [{"key":..., "label":..., "subtitle":..., "items":[item,...]}]"""
        self.beginResetModel()
        self._generation += 1
        gen = self._generation
        self._root = _Node("root")
        self._groups = groups or []
        self._item_nodes = []
        self._item_nodes_by_stem = {}
        for gi, group in enumerate(self._groups):
            gnode = _Node(
                "group", parent=self._root, key=group.get("key") or str(gi),
                label=group.get("label") or "", subtitle=group.get("subtitle") or "",
            )
            gnode.row = gi
            gnode.generation = gen
            for item in group.get("items") or []:
                inode = _Node("item", parent=gnode, item=item, key=(item.get("stem") or "").upper())
                inode.row = len(gnode.children)
                inode.generation = gen
                gnode.children.append(inode)
                self._item_nodes.append(inode)
                self._item_nodes_by_stem.setdefault(inode.key, inode)
            self._root.children.append(gnode)
        self.endResetModel()

    def refresh_checked_state(self):
        """外部修改共享勾选集合后刷新模型显示。"""
        self._emit_all_check_data_changed()
        self.checked_changed.emit()

    def item_nodes(self):
        return list(self._item_nodes)

    def visible_items(self):
        return [node.item for node in self._item_nodes if node.item is not None]

    def checked_items(self):
        picked = []
        for node in self._item_nodes:
            item = node.item
            if item is None or item.get("_checkable") is False:
                continue
            if (item.get("stem") or "").upper() in self._checked:
                picked.append(item)
        return picked

    def item_for_index(self, index):
        if not index.isValid():
            return None
        node = index.internalPointer()
        while node is not None and node.kind not in ("item", "row"):
            node = node.parent
        if node is None:
            return None
        if node.kind == "item":
            return node.item
        if node.kind == "row" and node.parent is not None:
            return node.parent.item
        return None

    def node_for_index(self, index):
        if not index.isValid():
            return None
        return index.internalPointer()

    # ---- 勾选 ----

    def _is_checkable(self, item):
        return bool(item) and item.get("_checkable") is not False

    def _group_check_state(self, gnode):
        total = 0
        checked = 0
        for child in gnode.children:
            if child.kind != "item":
                continue
            item = child.item or {}
            if not self._is_checkable(item):
                continue
            total += 1
            if (item.get("stem") or "").upper() in self._checked:
                checked += 1
        if total == 0 or checked == 0:
            return QtCore.Qt.Unchecked
        if checked == total:
            return QtCore.Qt.Checked
        return QtCore.Qt.PartiallyChecked

    def set_all_checked(self, checked, predicate=None):
        for node in self._item_nodes:
            item = node.item
            if item is None or not self._is_checkable(item):
                continue
            if predicate is not None and not predicate(item):
                continue
            stem = (item.get("stem") or "").upper()
            if checked:
                self._checked.add(stem)
            else:
                self._checked.discard(stem)
        self._emit_all_check_data_changed()
        self.checked_changed.emit()

    def invert_checked(self, predicate=None):
        for node in self._item_nodes:
            item = node.item
            if item is None or not self._is_checkable(item):
                continue
            if predicate is not None and not predicate(item):
                continue
            stem = (item.get("stem") or "").upper()
            if stem in self._checked:
                self._checked.discard(stem)
            else:
                self._checked.add(stem)
        self._emit_all_check_data_changed()
        self.checked_changed.emit()

    def _emit_all_check_data_changed(self):
        if not self._root.children:
            return
        for gnode in self._root.children:
            gidx = self.createIndex(gnode.row, self.COL_CHECK, gnode)
            self.dataChanged.emit(gidx, gidx, [QtCore.Qt.CheckStateRole])
            if gnode.children:
                first = self.createIndex(0, self.COL_CHECK, gnode.children[0])
                last = self.createIndex(len(gnode.children) - 1, self.COL_CHECK, gnode.children[-1])
                self.dataChanged.emit(first, last, [QtCore.Qt.CheckStateRole])

    # ---- QAbstractItemModel 接口 ----

    def index(self, row, column, parent=QtCore.QModelIndex()):
        if row < 0 or column < 0 or column >= len(self.HEADERS):
            return QtCore.QModelIndex()
        parent_node = parent.internalPointer() if parent.isValid() else self._root
        if parent_node is None or row >= len(parent_node.children):
            return QtCore.QModelIndex()
        return self.createIndex(row, column, parent_node.children[row])

    def parent(self, index):
        if not index.isValid():
            return QtCore.QModelIndex()
        node = index.internalPointer()
        parent_node = node.parent if node is not None else None
        if parent_node is None or parent_node is self._root:
            return QtCore.QModelIndex()
        return self.createIndex(parent_node.row, 0, parent_node)

    def rowCount(self, parent=QtCore.QModelIndex()):
        if parent.column() > 0:
            return 0
        parent_node = parent.internalPointer() if parent.isValid() else self._root
        return len(parent_node.children) if parent_node is not None else 0

    def columnCount(self, parent=QtCore.QModelIndex()):
        return len(self.HEADERS)

    def hasChildren(self, parent=QtCore.QModelIndex()):
        if not parent.isValid():
            return bool(self._root.children)
        node = parent.internalPointer()
        if node is None:
            return False
        if node.kind == "group":
            return bool(node.children)
        if node.kind == "item":
            item = node.item or {}
            return bool(
                item.get("_row_source")
                or item.get("catalogs")
                or item.get("specs")
                or item.get("path")
            )
        return False

    def canFetchMore(self, parent):
        if not parent.isValid():
            return False
        node = parent.internalPointer()
        if node is None or node.kind != "item" or node.rows_loaded:
            return False
        item = node.item or {}
        return bool(
            item.get("_row_source")
            or item.get("catalogs")
            or item.get("specs")
            or item.get("path")
        )

    def fetchMore(self, parent):
        if not parent.isValid():
            return
        node = parent.internalPointer()
        if node is None or node.kind != "item" or node.rows_loaded:
            return
        node.rows_loaded = True
        parent_index = self._index_for_node(node)
        self.beginInsertRows(parent_index, 0, 0)
        placeholder = _Node(
            "placeholder", parent=node, label="正在读取真实规格数据...")
        placeholder.row = 0
        placeholder.generation = self._generation
        node.children = [placeholder]
        self.endInsertRows()

        loader = self._row_loader
        if not callable(loader):
            self._replace_placeholder(node, [])
            return
        QtCore.QThreadPool.globalInstance().start(
            _RowWorker(loader, node.item, node, self._generation, self._fetch_signals))

    def _on_rows_loaded(self, node, gen, rows):
        if gen != self._generation or node is None or node.generation != self._generation:
            return
        if node.parent is None:
            return
        self._replace_placeholder(node, rows or [])

    def _replace_placeholder(self, node, rows):
        parent_index = self._index_for_node(node)
        if node.children and node.children[0].kind == "placeholder":
            self.beginRemoveRows(parent_index, 0, 0)
            node.children.pop(0)
            self.endRemoveRows()
        if not rows:
            self.beginInsertRows(parent_index, 0, 0)
            ph = _Node("placeholder", parent=node, label="没有可显示的真实规格行")
            ph.row = 0
            ph.generation = self._generation
            node.children = [ph]
            self.endInsertRows()
            return
        self.beginInsertRows(parent_index, 0, len(rows) - 1)
        for idx, row in enumerate(rows):
            child = _Node("row", parent=node, data=row)
            child.row = idx
            child.generation = self._generation
            node.children.append(child)
        self.endInsertRows()

    def data(self, index, role=QtCore.Qt.DisplayRole):
        if not index.isValid():
            return None
        node = index.internalPointer()
        if node is None:
            return None
        col = index.column()

        if node.kind == "group":
            if role == QtCore.Qt.CheckStateRole and col == self.COL_CHECK:
                return self._group_check_state(node)
            if role == QtCore.Qt.DisplayRole:
                if col == self.COL_NAME:
                    return node.label
                if col == self.COL_COUNT:
                    return "%d 项" % sum(1 for c in node.children if c.kind == "item")
                if col == self.COL_LIBS:
                    return node.subtitle
                return ""
            if role == QtCore.Qt.FontRole and col in (self.COL_NAME,):
                font = QtGui.QFont()
                font.setBold(True)
                return font
            if role == QtCore.Qt.TextAlignmentRole and col == self.COL_COUNT:
                return int(QtCore.Qt.AlignCenter)
            if role == QtCore.Qt.ToolTipRole and col == self.COL_LIBS:
                return node.subtitle or node.label
            if role == QtCore.Qt.UserRole:
                return node
            return None

        if node.kind == "item":
            item = node.item or {}
            if role == QtCore.Qt.CheckStateRole and col == self.COL_CHECK:
                if not self._is_checkable(item):
                    return None
                stem = (item.get("stem") or "").upper()
                return QtCore.Qt.Checked if stem in self._checked else QtCore.Qt.Unchecked
            if role == QtCore.Qt.DisplayRole:
                if col == self.COL_NAME:
                    return item.get("_name") or item.get("display_name") or item.get("stem") or ""
                if col == self.COL_CATEGORY:
                    return item.get("_category") or item.get("group") or ""
                if col == self.COL_COUNT:
                    return str(item.get("_count") if item.get("_count") is not None else "")
                if col == self.COL_LIBS:
                    return item.get("_libs") or ""
                if col == self.COL_STATUS:
                    return item.get("_status") or ""
                return ""
            if role == QtCore.Qt.ToolTipRole:
                return item.get("_tip") or item.get("path") or ""
            if role == QtCore.Qt.FontRole and col == self.COL_NAME:
                font = QtGui.QFont()
                font.setBold(True)
                return font
            if role == QtCore.Qt.TextAlignmentRole and col == self.COL_COUNT:
                return int(QtCore.Qt.AlignCenter)
            if role == QtCore.Qt.ForegroundRole and col in (self.COL_STATUS, self.COL_LIBS):
                fg = item.get("_fg")
                if fg:
                    return QtGui.QColor(fg)
            if role == QtCore.Qt.UserRole:
                return node
            return None

        if node.kind == "row":
            row = node.data or {}
            if role == QtCore.Qt.DisplayRole:
                if col == self.COL_NAME:
                    return row.get("name") or ""
                if col == self.COL_CATEGORY:
                    return row.get("category") or ""
                if col == self.COL_COUNT:
                    return str(row.get("count") or "")
                if col == self.COL_LIBS:
                    return row.get("libraries") or ""
                if col == self.COL_STATUS:
                    return row.get("status") or ""
                return ""
            if role == QtCore.Qt.ToolTipRole:
                return row.get("tip") or ""
            if role == QtCore.Qt.ForegroundRole and col == self.COL_STATUS:
                fg = row.get("fg")
                if fg:
                    return QtGui.QColor(fg)
            if role == QtCore.Qt.TextAlignmentRole and col == self.COL_COUNT:
                return int(QtCore.Qt.AlignCenter)
            if role == QtCore.Qt.UserRole:
                return node
            return None

        if node.kind == "placeholder":
            if role == QtCore.Qt.DisplayRole and col == self.COL_NAME:
                return node.label
            if role == QtCore.Qt.ForegroundRole:
                return QtGui.QColor("#7A869A")
            if role == QtCore.Qt.UserRole:
                return node
            return None
        return None

    def setData(self, index, value, role=QtCore.Qt.EditRole):
        if not index.isValid() or role != QtCore.Qt.CheckStateRole or index.column() != self.COL_CHECK:
            return False
        node = index.internalPointer()
        if node is None or node.kind not in ("item", "group"):
            return False
        checked = value in (QtCore.Qt.Checked, True, 2)
        if node.kind == "item":
            item = node.item or {}
            if not self._is_checkable(item):
                return False
            stem = (item.get("stem") or "").upper()
            if checked:
                self._checked.add(stem)
            else:
                self._checked.discard(stem)
            self.dataChanged.emit(index, index, [QtCore.Qt.CheckStateRole])
            if node.parent is not None and node.parent.kind == "group":
                gidx = self.createIndex(node.parent.row, self.COL_CHECK, node.parent)
                self.dataChanged.emit(gidx, gidx, [QtCore.Qt.CheckStateRole])
            self.checked_changed.emit()
            return True
        # group：批量设置子项
        changed = False
        for child in node.children:
            if child.kind != "item":
                continue
            item = child.item or {}
            if not self._is_checkable(item):
                continue
            stem = (item.get("stem") or "").upper()
            if checked:
                self._checked.add(stem)
            else:
                self._checked.discard(stem)
            changed = True
        self.dataChanged.emit(index, index, [QtCore.Qt.CheckStateRole])
        if node.children:
            first = self.createIndex(0, self.COL_CHECK, node.children[0])
            last = self.createIndex(len(node.children) - 1, self.COL_CHECK, node.children[-1])
            self.dataChanged.emit(first, last, [QtCore.Qt.CheckStateRole])
        if changed:
            self.checked_changed.emit()
        return True

    def flags(self, index):
        if not index.isValid():
            return QtCore.Qt.NoItemFlags
        node = index.internalPointer()
        if node is None:
            return QtCore.Qt.NoItemFlags
        base = QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable
        if node.kind == "group":
            return base | QtCore.Qt.ItemIsUserCheckable
        if node.kind == "item":
            if self._is_checkable(node.item or {}):
                return base | QtCore.Qt.ItemIsUserCheckable
            return base
        return base

    def headerData(self, section, orientation, role=QtCore.Qt.DisplayRole):
        if orientation == QtCore.Qt.Horizontal and role == QtCore.Qt.DisplayRole:
            if 0 <= section < len(self.HEADERS):
                return self.HEADERS[section]
        return None

    def sort(self, column, order=QtCore.Qt.AscendingOrder):
        if column < 0 or not self._groups:
            return
        reverse = order == QtCore.Qt.DescendingOrder

        def _item_key(node):
            item = node.item or {}
            if column == self.COL_NAME:
                val = item.get("_name") or item.get("stem") or ""
            elif column == self.COL_CATEGORY:
                val = item.get("_category") or item.get("group") or ""
            elif column == self.COL_COUNT:
                val = item.get("_count_value")
                if val is None:
                    val = item.get("_count") or 0
                try:
                    return (0, float(val))
                except (TypeError, ValueError):
                    return (1, str(val))
            elif column == self.COL_LIBS:
                val = item.get("_libs") or ""
            elif column == self.COL_STATUS:
                val = item.get("_status") or ""
            else:
                val = item.get("stem") or ""
            return (0, str(val).lower())

        self.layoutAboutToBeChanged.emit()
        self._root.children.sort(
            key=lambda gn: str(gn.label or "").lower(), reverse=reverse)
        for gi, gnode in enumerate(self._root.children):
            gnode.row = gi
            gnode.children.sort(key=_item_key, reverse=reverse)
            for ii, child in enumerate(gnode.children):
                child.row = ii
        self.layoutChanged.emit()

    # ---- 图标回调 ----

    def clear_icon_cache(self):
        """兼容旧调用：树表不再显示图标列，图标缓存已移除。"""
        return

    def _index_for_node(self, node, column=0):
        if node is None or node is self._root:
            return QtCore.QModelIndex()
        parent_node = node.parent
        if parent_node is None or parent_node is self._root:
            return self.createIndex(node.row, column, node)
        return self.createIndex(node.row, column, node)


# ---------------------------------------------------------------------------
# 树视图
# ---------------------------------------------------------------------------

class LibraryTreeView(QtWidgets.QTreeView):
    """统一配置的树表视图。"""

    def __init__(self, model=None, parent=None):
        super(LibraryTreeView, self).__init__(parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setUniformRowHeights(True)
        self.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.setSortingEnabled(True)
        self.setExpandsOnDoubleClick(False)
        hdr = self.header()
        hdr.setSectionsClickable(True)
        hdr.setSortIndicatorShown(True)
        hdr.setStretchLastSection(True)
        hdr.setSectionResizeMode(0, QtWidgets.QHeaderView.Fixed)
        hdr.setSectionResizeMode(1, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(2, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(3, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(4, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(5, QtWidgets.QHeaderView.Stretch)
        self.setColumnWidth(0, 46)
        self.setColumnWidth(1, 320)
        self.setColumnWidth(2, 180)
        self.setColumnWidth(3, 130)
        self.setColumnWidth(4, 260)
        if model is not None:
            self.setModel(model)

    def expand_all_groups(self):
        model = self.model()
        if model is None:
            return
        if model.rowCount() > 0:
            self.expandToDepth(0)


# ---------------------------------------------------------------------------
# 左侧筛选树
# ---------------------------------------------------------------------------

class LibraryFilterTree(QtWidgets.QTreeWidget):
    filter_changed = QtCore.Signal(str, object)

    def __init__(self, parent=None):
        super(LibraryFilterTree, self).__init__(parent)
        self._building = False
        self.setHeaderHidden(True)
        self.setIndentation(12)
        self.setUniformRowHeights(True)
        self.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setContextMenuPolicy(QtCore.Qt.NoContextMenu)
        self.itemSelectionChanged.connect(self._emit_current)

    def set_filters(self, root_label, sections):
        """sections: [{"title": str, "items": [{"key","value","label","count"}]}]"""
        self._building = True
        self.clear()
        root = QtWidgets.QTreeWidgetItem([root_label])
        root.setData(0, QtCore.Qt.UserRole, {"key": "all", "value": None})
        self.addTopLevelItem(root)
        for section in sections or []:
            title = section.get("title") or ""
            items = section.get("items") or []
            if not items:
                continue
            sec_item = QtWidgets.QTreeWidgetItem([title])
            sec_item.setFlags(QtCore.Qt.ItemIsEnabled)
            font = sec_item.font(0)
            font.setBold(True)
            sec_item.setFont(0, font)
            self.addTopLevelItem(sec_item)
            for entry in items:
                label = entry.get("label") or ""
                count = entry.get("count")
                text = "%s (%s)" % (label, count) if count is not None else label
                child = QtWidgets.QTreeWidgetItem([text])
                child.setData(0, QtCore.Qt.UserRole, {
                    "key": entry.get("key") or "",
                    "value": entry.get("value"),
                })
                sec_item.addChild(child)
            sec_item.setExpanded(True)
        self.expandAll()
        self.setCurrentItem(root)
        self._building = False

    def select_all(self):
        if self.topLevelItemCount() > 0:
            self.setCurrentItem(self.topLevelItem(0))

    def _emit_current(self):
        if self._building:
            return
        item = self.currentItem()
        if item is None:
            return
        data = item.data(0, QtCore.Qt.UserRole)
        if not data:
            return
        self.filter_changed.emit(data.get("key") or "all", data.get("value"))


# ---------------------------------------------------------------------------
# 右侧详情面板
# ---------------------------------------------------------------------------

class LibraryDetailPanel(QtWidgets.QWidget):
    """选中构件的详情面板：大图预览 + 归属摘要（树表负责规格行数据）。"""

    def __init__(self, parent=None):
        super(LibraryDetailPanel, self).__init__(parent)
        self._item = None
        self._image_path = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.lbl_image = QtWidgets.QLabel(tr("lib_detail_none", "未选择构件"), self)
        self.lbl_image.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_image.setFixedHeight(290)
        self.lbl_image.setCursor(QtCore.Qt.PointingHandCursor)
        theme.style_widget(self.lbl_image, theme.STYLE_DETAIL_IMAGE)
        self.lbl_image.mousePressEvent = self._on_image_clicked
        layout.addWidget(self.lbl_image)

        self.lbl_title = QtWidgets.QLabel("", self)
        self.lbl_title.setWordWrap(True)
        theme.style_widget(self.lbl_title, theme.STYLE_CARD_TITLE)
        layout.addWidget(self.lbl_title)

        self.lbl_meta = QtWidgets.QLabel("", self)
        self.lbl_meta.setWordWrap(True)
        self.lbl_meta.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        theme.style_widget(self.lbl_meta, theme.STYLE_DETAIL_META)
        layout.addWidget(self.lbl_meta)

        self.lbl_libs = QtWidgets.QLabel("", self)
        self.lbl_libs.setWordWrap(True)
        self.lbl_libs.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        theme.style_widget(self.lbl_libs, theme.STYLE_OK_TEXT)
        layout.addWidget(self.lbl_libs)

        self.lbl_hint = QtWidgets.QLabel(
            tr("lib_detail_hint",
               "展开中间树表中的构件可查看真实规格行；双击构件或右键可打开完整规格明细。"), self)
        self.lbl_hint.setWordWrap(True)
        theme.style_widget(self.lbl_hint, theme.STYLE_DETAIL_HEAD)
        layout.addWidget(self.lbl_hint)

        layout.addStretch(1)

    def set_row_loader(self, _loader):
        return

    def retranslate_ui(self):
        self.lbl_hint.setText(
            tr("lib_detail_hint",
               "展开中间树表中的构件可查看真实规格行；双击构件或右键可打开完整规格明细。"))
        if self._item is not None:
            self.set_item(self._item)
        else:
            self.lbl_image.setText(tr("lib_detail_none", "未选择构件"))

    def clear(self):
        self._item = None
        self._image_path = ""
        self.lbl_image.setPixmap(QtGui.QPixmap())
        self.lbl_image.setText(tr("lib_detail_none", "未选择构件"))
        self.lbl_title.setText("")
        self.lbl_meta.setText("")
        self.lbl_libs.setText("")

    def set_item(self, item, content_dir=""):
        self._item = item
        if not item:
            self.clear()
            return

        stem = item.get("stem") or ""
        name = item.get("_name") or item.get("display_name") or stem
        self.lbl_title.setText(name)
        self.lbl_image.setPixmap(QtGui.QPixmap())
        self.lbl_image.setText(tr("lib_detail_no_preview", "暂无预览图"))
        self._image_path = ""
        for candidate in (item.get("_preview"), item.get("_thumb"), item.get("thumb")):
            if candidate and os.path.isfile(candidate):
                self._image_path = candidate
                self._load_image(candidate, self.lbl_image)
                break

        path = item.get("path") or ""
        meta_lines = ["%s: %s" % (tr("lib_detail_script", "脚本"), stem)]
        raw_group = item.get("group") or ""
        if raw_group:
            meta_lines.append("%s: %s" % (
                tr("lib_detail_category", "类别"), group_label(raw_group)))
        if path:
            meta_lines.append("%s: %s" % (tr("lib_detail_path", "路径"), path))
        if item.get("_status"):
            meta_lines.append("%s: %s" % (
                tr("lib_detail_status", "状态"), item.get("_status")))
        self.lbl_meta.setText("\n".join(meta_lines))

        cats = item.get("catalogs") or []
        specs = item.get("specs") or []
        lib_lines = []
        if cats:
            lib_lines.append("%s: %s" % (
                tr("lib_detail_catalogs", "元件库"),
                "；".join("%s (%d)" % (c.get("catalog_file", ""), int(c.get("size_count") or 0))
                         for c in cats)))
        else:
            lib_lines.append("%s: %s" % (
                tr("lib_detail_catalogs", "元件库"),
                tr("lib_detail_no_catalog", "未加入任何元件库")))
        if specs:
            lib_lines.append("%s: %s" % (
                tr("lib_detail_specs", "等级库"),
                "；".join("%s (%d)" % (s.get("file", ""), int(s.get("count") or 0))
                         for s in specs)))
        else:
            lib_lines.append("%s: %s" % (
                tr("lib_detail_specs", "等级库"),
                tr("lib_detail_no_spec", "未加入任何等级库")))
        self.lbl_libs.setText("\n".join(lib_lines))

    @staticmethod
    def _load_image(path, label):
        try:
            reader = QtGui.QImageReader(path)
            reader.setAutoTransform(True)
            size = reader.size()
            target = QtCore.QSize(380, 270)
            if size.isValid() and (size.width() > target.width() or size.height() > target.height()):
                reader.setScaledSize(size.scaled(target, QtCore.Qt.KeepAspectRatio))
            img = reader.read()
            if not img.isNull():
                label.setPixmap(QtGui.QPixmap.fromImage(img))
                label.setText("")
        except Exception:
            pass

    def _on_image_clicked(self, _event):
        if self._image_path and os.path.isfile(self._image_path):
            title = self.lbl_title.text()
            show_image_preview_dialog(self, self._image_path, title=title)

    def shutdown(self):
        return
