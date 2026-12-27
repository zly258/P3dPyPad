# -*- coding: utf-8 -*-
"""发布前数据缺失提示与自动补全对话框。

展示本次勾选构件的发布数据审计结果：
- 已自动补全的字段（ISO/SKEY、ItemCode、描述等）；
- 仍缺失的必要数据 / 建议填写的工程数据；
- 可编辑的工程属性表单（材质、标准、压力等级、密封面等），支持一键自动补全保守默认值。
"""

from PySide6 import QtCore, QtGui, QtWidgets

from ..catalog.audit import _META_CHOICES_BY_KEY, _META_LABEL_BY_KEY
from ..catalog.model import PLANT3D_META_FIELD_DEFS
from . import theme


class PublishAuditDialog(QtWidgets.QDialog):
    def __init__(self, aggregate, overrides=None, parent=None):
        super(PublishAuditDialog, self).__init__(parent)
        self._aggregate = aggregate or {}
        self._overrides = dict(overrides or {})
        self._edits = {}
        self._suggested = dict(self._aggregate.get("suggested") or {})
        self.setWindowTitle("发布前数据检查")
        self.setMinimumSize(720, 620)
        self._setup_ui()
        self._fill_missing_tree()

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(8)

        auto_filled = list((self._aggregate.get("auto_filled") or {}).values())
        required = list((self._aggregate.get("required") or {}).values())
        recommended = list((self._aggregate.get("recommended") or {}).values())

        summary = ("共检查 %d 个构件。" % int(self._aggregate.get("scripts") or 0))
        if auto_filled:
            summary += " 已可自动补全 %d 项。" % len(auto_filled)
        if required:
            summary += " 缺少必要数据 %d 项（红色，可能影响 Plant 3D 显示/ISO 出图）。" % len(required)
        if recommended:
            summary += " 缺少建议工程数据 %d 项（橙色，可人工确认或一键补全）。" % len(recommended)
        lbl_summary = QtWidgets.QLabel(summary, self)
        lbl_summary.setWordWrap(True)
        theme.style_widget(lbl_summary, theme.STYLE_CARD_TITLE)
        layout.addWidget(lbl_summary)

        if auto_filled:
            auto_texts = ["%s × %d 行" % (f.get("label", ""), int(f.get("count") or 0))
                          for f in auto_filled]
            lbl_auto = QtWidgets.QLabel("自动补全: " + "；".join(auto_texts), self)
            lbl_auto.setWordWrap(True)
            theme.style_widget(lbl_auto, theme.STYLE_OK_TEXT)
            layout.addWidget(lbl_auto)

        self.tree_missing = QtWidgets.QTreeWidget(self)
        self.tree_missing.setHeaderLabels(["级别", "缺失数据", "影响规格行", "涉及构件"])
        self.tree_missing.setRootIsDecorated(False)
        self.tree_missing.setAlternatingRowColors(True)
        self.tree_missing.setUniformRowHeights(True)
        self.tree_missing.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        hdr = self.tree_missing.header()
        hdr.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(3, QtWidgets.QHeaderView.Stretch)
        self.tree_missing.setMaximumHeight(150)
        layout.addWidget(self.tree_missing)

        self.lbl_eng_hint = QtWidgets.QLabel(
            "工程数据（留空沿用 CSV 原值；可点击下方「一键自动补全」填入保守默认值后再核对）：", self)
        self.lbl_eng_hint.setWordWrap(True)
        self.lbl_eng_hint.setObjectName("actionHint")
        layout.addWidget(self.lbl_eng_hint)

        scroll = QtWidgets.QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        form_host = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(form_host)
        form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        form.setSpacing(4)

        for key, _group, _col, label, placeholder, choices in PLANT3D_META_FIELD_DEFS:
            value = self._overrides.get(key, "")
            if choices:
                box = QtWidgets.QComboBox(form_host)
                box.setEditable(True)
                box.addItem("")
                for choice in choices:
                    box.addItem(choice)
                box.setCurrentText(str(value or ""))
                if placeholder:
                    box.lineEdit().setPlaceholderText(placeholder)
            else:
                box = QtWidgets.QLineEdit(form_host)
                box.setText(str(value or ""))
                box.setPlaceholderText(placeholder or "")
            box.setToolTip("%s（%s）" % (label, _col))
            self._edits[key] = box
            row_label = QtWidgets.QLabel(label, form_host)
            row_label.setToolTip("%s → %s" % (label, _col))
            form.addRow(row_label, box)

        scroll.setWidget(form_host)
        layout.addWidget(scroll, stretch=1)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_auto = QtWidgets.QPushButton("一键自动补全工程数据", self)
        self.btn_auto.setToolTip("用保守默认值填充当前为空的工程数据，补全后仍可逐项修改")
        self.btn_auto.clicked.connect(self._auto_fill)
        btn_row.addWidget(self.btn_auto)
        btn_row.addStretch()

        self.btn_continue = QtWidgets.QPushButton("继续发布", self)
        self.btn_continue.setDefault(True)
        self.btn_continue.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_continue)

        self.btn_cancel = QtWidgets.QPushButton("取消", self)
        self.btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_cancel)
        layout.addLayout(btn_row)

        if self._suggested:
            # 将建议值作为占位提示，用户可直接点一键补全
            for key, value in self._suggested.items():
                box = self._edits.get(key)
                if box is None:
                    continue
                if isinstance(box, QtWidgets.QComboBox):
                    if not box.currentText().strip():
                        box.lineEdit().setPlaceholderText("建议: %s" % value)
                elif not box.text().strip():
                    box.setPlaceholderText("建议: %s" % value)

    def _fill_missing_tree(self):
        self.tree_missing.clear()
        required = list((self._aggregate.get("required") or {}).values())
        recommended = list((self._aggregate.get("recommended") or {}).values())
        for level, bucket, color in (
            ("必要", required, "#B91C1C"),
            ("建议", recommended, "#B54708"),
        ):
            for miss in sorted(bucket, key=lambda m: (-int(m.get("count") or 0), m.get("label", ""))):
                stems = miss.get("script_stems") or []
                shown = "、".join(stems[:6]) + (" 等 %d 个" % len(stems) if len(stems) > 6 else "")
                it = QtWidgets.QTreeWidgetItem([
                    level,
                    "%s%s" % (miss.get("label", ""), "" if miss.get("fixable") else "（需手工处理）"),
                    str(int(miss.get("count") or 0)),
                    shown,
                ])
                it.setForeground(0, QtGui.QColor(color))
                it.setForeground(1, QtGui.QColor(color))
                self.tree_missing.addTopLevelItem(it)

    def _auto_fill(self):
        for key, value in self._suggested.items():
            box = self._edits.get(key)
            if box is None or value in (None, ""):
                continue
            if isinstance(box, QtWidgets.QComboBox):
                if not box.currentText().strip():
                    box.setCurrentText(str(value))
            elif not box.text().strip():
                box.setText(str(value))
        # 补全后再按当前内容推导一次
        self.btn_auto.setText("已自动补全（可继续修改）")

    def values(self):
        result = {}
        for key, box in self._edits.items():
            if isinstance(box, QtWidgets.QComboBox):
                val = box.currentText().strip()
            else:
                val = box.text().strip()
            if val:
                result[key] = val
        return result

    @staticmethod
    def ask(parent, aggregate, overrides=None):
        dlg = PublishAuditDialog(aggregate, overrides=overrides, parent=parent)
        if dlg.exec() != QtWidgets.QDialog.Accepted:
            return None
        return dlg.values()


def has_audit_findings(aggregate):
    if not aggregate:
        return False
    return bool(
        aggregate.get("auto_filled")
        or aggregate.get("required")
        or aggregate.get("recommended")
    )
