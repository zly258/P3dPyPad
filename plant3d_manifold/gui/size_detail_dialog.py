# -*- coding: utf-8 -*-
"""构件真实规格明细弹窗：按来源（元件库 / 等级库 / 脚本 CSV）展示真实数据。"""

import os

from PySide6 import QtCore, QtGui, QtWidgets

from ..catalog import inventory
from .progress import ThreadTask


class SizeDetailDialog(QtWidgets.QDialog):
    def __init__(self, parent=None, item=None, content_dir=""):
        super(SizeDetailDialog, self).__init__(parent)
        self._item = item or {}
        self._content_dir = content_dir
        self._task = None
        self._gen = 0
        stem = self._item.get("stem") or ""
        title = self._item.get("display_name") or self._item.get("_name") or stem
        self.setWindowTitle("真实规格明细 — %s (%s)" % (title, stem))
        self.resize(1020, 560)
        self._setup_ui()

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(6)

        top = QtWidgets.QHBoxLayout()
        top.addWidget(QtWidgets.QLabel("数据来源:", self))
        self.combo_src = QtWidgets.QComboBox(self)
        self.combo_src.setMinimumWidth(320)
        self._sources = self._collect_sources()
        for src in self._sources:
            self.combo_src.addItem("%s（%s）" % (src["label"], os.path.basename(src["path"])), src["path"])
        top.addWidget(self.combo_src, stretch=1)

        py_path = self._item.get("path") or ""
        csv_path = os.path.splitext(py_path)[0] + ".csv" if py_path else ""
        if os.path.isfile(csv_path):
            btn_csv = QtWidgets.QPushButton("打开规格表 (.csv)", self)
            btn_csv.clicked.connect(lambda: self._open_file(csv_path))
            top.addWidget(btn_csv)
        if os.path.isfile(py_path):
            btn_py = QtWidgets.QPushButton("编辑脚本 (.py)", self)
            btn_py.clicked.connect(lambda: self._open_file(py_path))
            top.addWidget(btn_py)
        layout.addLayout(top)

        self.table = QtWidgets.QTableWidget(0, 9, self)
        self.table.setHorizontalHeaderLabels([
            "PnPID", "公称通径 DN", "匹配外径 OD", "端部", "物料码 ItemCode",
            "规格说明", "工程数据（材质/标准/压力等级等）", "ISO 符号 / SKEY", "几何参数定义",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        hdr = self.table.horizontalHeader()
        for col in (0, 1, 2, 3):
            hdr.setSectionResizeMode(col, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(5, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(6, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(7, QtWidgets.QHeaderView.Interactive)
        hdr.setSectionResizeMode(8, QtWidgets.QHeaderView.Stretch)
        self.table.setColumnWidth(5, 220)
        self.table.setColumnWidth(6, 200)
        self.table.setColumnWidth(7, 180)
        layout.addWidget(self.table, stretch=1)

        self.lbl_info = QtWidgets.QLabel("", self)
        layout.addWidget(self.lbl_info)

        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Close, self)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.combo_src.currentIndexChanged.connect(self._reload)
        self._reload()

    def _collect_sources(self):
        item = self._item
        preferred = []
        if item.get("_row_source"):
            preferred.append(item["_row_source"])
        sources = inventory.item_row_sources(self._content_dir, item, preferred_paths=preferred)
        # 若 item 只含部分归属信息（例如等级库页只带当前库），补充扫描当前等级库归属
        if not sources and item.get("path"):
            sources = inventory.item_row_sources(self._content_dir, item)
        return sources

    def _reload(self):
        self._gen += 1
        gen = self._gen
        if self._task is not None:
            self._task.cancel()
            self._task = None
        source_path = self.combo_src.currentData() or ""
        stem = self._item.get("stem") or ""
        self.table.setRowCount(0)
        if not source_path:
            self.lbl_info.setText("没有可用的真实数据源（未入库且缺少脚本/CSV）。")
            return
        self.lbl_info.setText("正在读取真实规格数据...")

        def _work(progress, token):
            rows = inventory.query_item_rows(source_path, stem, limit=5000)
            token.check()
            return rows

        task = ThreadTask(_work, parent=self, name="size-detail-rows")
        task.finished.connect(lambda rows, g=gen: self._fill(rows, g))
        task.failed.connect(lambda detail, g=gen: self._failed(detail, g))
        self._task = task
        task.start()

    def _fill(self, rows, gen):
        if gen != self._gen:
            return
        self._task = None
        rows = rows or []
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(rows))
        for r_i, row in enumerate(rows):
            material = row.get("Material") or ""
            mat_code = row.get("MaterialCode") or ""
            standard = row.get("CompatibleStandard") or ""
            pressure = row.get("PressureClass") or ""
            facing = row.get("Facing") or ""
            schedule = row.get("Schedule") or ""
            weight = row.get("Weight")
            eng_parts = []
            if material or mat_code:
                eng_parts.append(material or mat_code)
            if standard:
                eng_parts.append(standard)
            if pressure:
                eng_parts.append(pressure)
            if facing:
                eng_parts.append(facing)
            if schedule:
                eng_parts.append(schedule)
            if weight not in (None, ""):
                eng_parts.append("W=%s%s" % (weight, row.get("WeightUnit") or ""))
            vals = [
                str(row.get("PnPID", "")),
                "" if row.get("NominalDiameter") is None else str(row.get("NominalDiameter")),
                "" if row.get("MatchingPipeOd") is None else str(row.get("MatchingPipeOd")),
                str(row.get("EndType") or ""),
                str(row.get("ItemCode") or ""),
                str(row.get("PartSizeLongDesc") or row.get("ShortDescription") or ""),
                " · ".join(eng_parts),
                str(row.get("ContentIsoSymbolDefinition") or ""),
                str(row.get("ContentGeometryParamDefinition") or ""),
            ]
            for c_i, val in enumerate(vals):
                cell = QtWidgets.QTableWidgetItem(val)
                if c_i in (0, 1, 2, 3):
                    cell.setTextAlignment(QtCore.Qt.AlignCenter)
                cell.setToolTip(val)
                self.table.setItem(r_i, c_i, cell)
        self.table.setUpdatesEnabled(True)
        self.lbl_info.setText("共 %d 条真实规格记录（来源：%s）" % (len(rows), self.combo_src.currentText()))

    def _failed(self, detail, gen):
        if gen != self._gen:
            return
        self._task = None
        self.lbl_info.setText("读取失败: " + str(detail).strip().splitlines()[-1])

    @staticmethod
    def _open_file(path):
        if path and os.path.isfile(path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(os.path.abspath(path)))

    @staticmethod
    def show_for(parent, item, content_dir=""):
        dlg = SizeDetailDialog(parent, item=item, content_dir=content_dir)
        dlg.exec()

    def shutdown(self):
        self._gen += 1
        if self._task is not None:
            self._task.stop(5000)
            self._task = None
