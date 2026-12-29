# -*- coding: utf-8 -*-
"""关于对话框：统一使用通用关于 UI（柔和原生风格，含支付宝二维码与爱发电）。

保持 AboutDialog 类名与无参构造，兼容 app_window.py 的现有调用。
"""

from __future__ import annotations

from PySide6 import QtWidgets

from .i18n import current_language


def _app_version() -> str:
    try:
        from plant3d_manifold import __version__

        return __version__
    except Exception:  # noqa: BLE001
        return "1.9.3"


def make_notice_config():
    from .startup_notice import NoticeConfig

    lang = "zh" if current_language() == "zh" else "en"
    return NoticeConfig(
        app_name="P3dPyPad",
        product_slug="P3dPyPad",
        repo="zly258/P3dPyPad",
        current_version=_app_version(),
        subtitle=("AutoCAD Plant 3D 参数化构件工作台" if lang == "zh"
                  else "AutoCAD Plant 3D parametric component workbench"),
        description=(
            "AI Skills 驱动的 AutoCAD Plant 3D 参数化建库工具集：集成免重启热更新、"
            "独立 Python 三维外形复刻、WebAssembly 预览、一键部署回滚与槽式电缆桥架转换，"
            "内置 594 个开源构件脚本。"
            if lang == "zh" else
            "AI Skills-driven parametric library toolkit for AutoCAD Plant 3D 2019–2027: "
            "hot reload without restart, standalone Python 3D shape reproduction, WebAssembly "
            "preview, one-click deploy/rollback, and cable tray conversion, with 594 open-source scripts."
        ),
        language=lang,
        gitee_url="https://gitee.com/zhangly258/P3dPyPad",
        license_name="GPL-3.0 License",
    )


class AboutDialog(QtWidgets.QDialog):
    """兼容旧调用：直接构建通用关于对话框（含启动提示开关与手动检查更新）。"""

    def __new__(cls, parent=None, controller=None):
        from .startup_notice import create_about_dialog

        dlg = create_about_dialog(make_notice_config(), controller=controller, parent=parent)
        return dlg
