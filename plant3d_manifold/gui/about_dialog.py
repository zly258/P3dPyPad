# -*- coding: utf-8 -*-
"""关于对话框：与 AutoCAD 插件端 PYABOUT 保持一致的信息口径。

包含项目地址、开源许可证、作者、邮箱与赞助（打赏）入口。
"""

from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets

from .i18n import current_language

APP_NAME = "P3dPyPad"
PROJECT_URL = "https://github.com/zly258/P3dPyPad"
AUTHOR_NAME = "zly258 (zhangly1403)"
AUTHOR_URL = "https://github.com/zly258"
EMAIL = "zhangly1403@gmail.com"
LICENSE_NAME = "GPL-3.0 License"
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"
SPONSOR_URL = "https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377"


def _app_version() -> str:
    try:
        from plant3d_manifold import __version__

        return __version__
    except Exception:  # noqa: BLE001
        return "1.7.0"


def _link(url: str, text: str = "") -> QtWidgets.QLabel:
    label = QtWidgets.QLabel()
    label.setTextFormat(QtCore.Qt.RichText)
    label.setOpenExternalLinks(True)
    label.setText('<a href="%s">%s</a>' % (url, text or url))
    label.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
    label.setWordWrap(True)
    return label


class AboutDialog(QtWidgets.QDialog):
    """项目信息 / 许可证 / 作者 / 邮箱 / 打赏。"""

    def __init__(self, parent=None):
        super(AboutDialog, self).__init__(parent)
        self.setWindowTitle("关于 P3dPyPad" if current_language() == "zh" else "About P3dPyPad")
        self.setMinimumWidth(460)
        self.setSizeGripEnabled(False)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 16)
        root.setSpacing(10)

        title = QtWidgets.QLabel(APP_NAME)
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        root.addWidget(title)

        subtitle = QtWidgets.QLabel(
            "Plant 3D 参数化构件工具集 · 版本 v%s" % _app_version()
            if current_language() == "zh"
            else "Plant 3D parametric component toolset · version v%s" % _app_version())
        subtitle.setStyleSheet("color: palette(mid);")
        root.addWidget(subtitle)

        desc = QtWidgets.QLabel(
            "面向 AutoCAD Plant 3D 2019–2027 的参数化构件设计、热更新调试、"
            "Manifold-3D 离线建模与 WebAssembly 三维工作台。"
            if current_language() == "zh"
            else "Parametric component authoring, hot-reload debugging, Manifold-3D "
                 "offline modelling and a WebAssembly 3D workbench for AutoCAD Plant 3D 2019–2027.")
        desc.setWordWrap(True)
        root.addWidget(desc)

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(8)

        form.addRow(self._label("作者 / Author"), self._value(AUTHOR_NAME))
        form.addRow(self._label("项目 / Project"), _link(PROJECT_URL))
        form.addRow(self._label("邮箱 / Email"), _link("mailto:%s" % EMAIL, EMAIL))
        form.addRow(self._label("许可证 / License"), _link(LICENSE_URL, LICENSE_NAME))
        form.addRow(self._label("打赏 / Sponsor"), _link(SPONSOR_URL, "爱发电 · ifdian.net"))

        root.addLayout(form)

        hint = QtWidgets.QLabel(
            "打赏完全自愿，不影响任何功能。"
            if current_language() == "zh"
            else "Sponsorship is entirely optional and never gates any feature.")
        hint.setStyleSheet("color: palette(mid); font-size: 12px;")
        hint.setWordWrap(True)
        root.addWidget(hint)

        root.addStretch(1)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        btn_close = QtWidgets.QPushButton("关闭" if current_language() == "zh" else "Close", self)
        btn_close.setDefault(True)
        btn_close.clicked.connect(self.accept)
        buttons.addWidget(btn_close)
        root.addLayout(buttons)

    @staticmethod
    def _label(text: str) -> QtWidgets.QLabel:
        label = QtWidgets.QLabel(text)
        label.setStyleSheet("color: palette(mid);")
        return label

    @staticmethod
    def _value(text: str) -> QtWidgets.QLabel:
        label = QtWidgets.QLabel(text)
        label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        label.setWordWrap(True)
        return label


def show_about_dialog(parent=None):
    dialog = AboutDialog(parent)
    return dialog.exec()
