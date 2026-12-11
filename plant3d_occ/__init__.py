# -*- coding: utf-8 -*-
"""P3dPyPad Python OCC 后端与目录工具包。

2026-12 解耦改造（A8）：
- 导入纯 Python 子模块（如 ``plant3d_occ.catalog.model``、``pyc_version``、
  ``destinations``）时不再顶层强制加载 OpenCASCADE（OCC.Core）；
- 首次访问几何符号（``OccSession``、``OccBody``、``run_script_in_sandbox`` 等）时
  按需惰性初始化后端；若环境未安装 ``pythonocc-core``，抛出明确错误提示。
"""

__version__ = "1.5.0"

__all__ = [
    "OccSession",
    "OccBody",
    "run_script_in_sandbox",
    "inject_mock_environment",
    "install_backend",
    "USING_PYTHON_BACKEND",
    "ensure_backend",
]

_BACKEND_READY = False


def ensure_backend():
    """按需惰性安装 OCC 几何后端；无 pythonocc-core 时抛出明确 ImportError。"""
    global _BACKEND_READY
    if _BACKEND_READY:
        return True
    try:
        from .core.backend import install_backend as _install
    except ImportError as exc:
        raise ImportError(
            "plant3d_occ 几何能力依赖 pythonocc-core (OCC.Core)，当前环境未安装。"
            "请先安装 pythonocc-core（例如: conda install -c conda-forge pythonocc-core）。"
        ) from exc
    _install()
    _BACKEND_READY = True
    return True


def __getattr__(name):
    if name in ("install_backend", "USING_PYTHON_BACKEND"):
        from .core import backend as _b
        return getattr(_b, name)
    if name in ("OccSession", "OccBody"):
        ensure_backend()
        from . import core as _c
        return getattr(_c, name)
    if name in ("run_script_in_sandbox", "inject_mock_environment"):
        ensure_backend()
        from . import runner as _r
        return getattr(_r, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
