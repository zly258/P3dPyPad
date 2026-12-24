# -*- coding: utf-8 -*-
"""CustomScripts 预览缩略图：元件库/等级库表格共用。"""

import os

from PySide6 import QtCore, QtGui, QtWidgets

THUMBNAIL_SIZE = 80
_ICON_CACHE = {}


def clear_thumbnail_cache():
    """清空内存缩略图缓存，确保覆盖写出的预览 PNG 能立即在表格中刷新。"""
    _ICON_CACHE.clear()


def find_script_thumbnail(content_dir, stem, explicit_path=""):
    """优先使用 CustomScripts 下最大尺寸的 640 图，保证表格里清晰直观。"""
    if not content_dir or not stem:
        return explicit_path if explicit_path and os.path.isfile(explicit_path) else ""
    for base in (content_dir, os.path.join(content_dir, "CPak Common")):
        cs_dir = os.path.join(base, "CustomScripts")
        if not os.path.isdir(cs_dir):
            continue
        for suffix in ("_640.png", "_200.png", "_64.png", "_32.png"):
            path = os.path.join(cs_dir, stem + suffix)
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                return path
    if explicit_path and os.path.isfile(explicit_path):
        return explicit_path
    return ""


def make_thumbnail_item(image_path, tooltip=""):
    """生成带居中缩略图的只读表格项，并在 UserRole 保存原图路径以支持点击查看大图。"""
    item = QtWidgets.QTableWidgetItem()
    item.setFlags(QtCore.Qt.ItemIsEnabled)
    if image_path and os.path.isfile(image_path):
        item.setData(QtCore.Qt.UserRole, image_path)
        icon = _ICON_CACHE.get(image_path)
        if icon is None:
            pix = QtGui.QPixmap(image_path)
            if not pix.isNull():
                scaled = pix.scaled(
                    THUMBNAIL_SIZE, THUMBNAIL_SIZE,
                    QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
                icon = QtGui.QIcon(scaled)
                if len(_ICON_CACHE) > 512:
                    _ICON_CACHE.clear()
                _ICON_CACHE[image_path] = icon
        if icon is not None:
            item.setIcon(icon)
    if tooltip:
        hint = f"{tooltip}（点击查看大图）" if (image_path and os.path.isfile(image_path)) else tooltip
        item.setToolTip(hint)
    elif image_path and os.path.isfile(image_path):
        item.setToolTip("点击查看大图")
    return item


def show_image_preview_dialog(parent, image_path, title=""):
    """点击表格图标时弹出高清大图预览窗口，支持滚轮/窗口缩放查看 640 标注图。"""
    if not image_path or not os.path.isfile(image_path):
        return
    pix = QtGui.QPixmap(image_path)
    if pix.isNull():
        return

    dlg = QtWidgets.QDialog(parent)
    dlg.setWindowTitle(f"预览大图 - {title}" if title else "预览大图")
    dlg.resize(680, 720)
    layout = QtWidgets.QVBoxLayout(dlg)
    layout.setContentsMargins(12, 12, 12, 12)
    layout.setSpacing(8)

    img_lbl = QtWidgets.QLabel(dlg)
    img_lbl.setAlignment(QtCore.Qt.AlignCenter)
    img_lbl.setStyleSheet("background: #FFFFFF; border: 1px solid #D9E2EC; border-radius: 4px;")
    img_lbl.setMinimumSize(480, 480)
    img_lbl.setPixmap(pix.scaled(640, 640, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
    layout.addWidget(img_lbl, stretch=1)

    path_lbl = QtWidgets.QLabel(image_path, dlg)
    path_lbl.setStyleSheet("color: #627D98; font-size: 11px;")
    path_lbl.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
    layout.addWidget(path_lbl)

    btn_row = QtWidgets.QHBoxLayout()
    btn_row.addStretch()
    btn_close = QtWidgets.QPushButton("关闭", dlg)
    btn_close.setFixedWidth(96)
    btn_close.clicked.connect(dlg.accept)
    btn_row.addWidget(btn_close)
    layout.addLayout(btn_row)

    dlg.exec()
