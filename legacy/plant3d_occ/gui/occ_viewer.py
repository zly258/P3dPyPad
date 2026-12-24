# -*- coding: utf-8 -*-
"""Right-hand viewport: native OCP OpenGL viewport with automatic software fallback."""

import os
from PySide6 import QtWidgets

from .fallback_viewer import FallbackQtViewer3d


def _load_native_viewer_class():
    """Return OcpQtViewer3d when cadquery-ocp OpenGL viewport is available."""
    if os.environ.get("P3DPYPAD_FORCE_SOFTWARE_VIEWER", "").strip().lower() in ("1", "true", "yes"):
        return None
    try:
        import OCP.OpenGl  # noqa: F401
        import OCP.V3d  # noqa: F401
        from .ocp_viewer import OcpQtViewer3d
        return OcpQtViewer3d
    except Exception:
        return None


class SafeQtViewer3d(QtWidgets.QWidget):
    """Viewport container: tries native OcpQtViewer3d first, falls back to FallbackQtViewer3d."""

    def __init__(self, parent=None):
        super(SafeQtViewer3d, self).__init__(parent)
        self._layout = QtWidgets.QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._native_cls = None
        try:
            self._native_cls = _load_native_viewer_class()
        except Exception:
            self._native_cls = None
        self._use_native = self._native_cls is not None
        self._impl = self._create_impl(native=self._use_native)
        self.setMinimumSize(200, 160)

    def _create_impl(self, native):
        if native:
            widget = self._native_cls(self)
        else:
            widget = FallbackQtViewer3d(self)
        self._layout.addWidget(widget)
        return widget

    def _swap_to_fallback(self):
        old = self._impl
        self._layout.removeWidget(old)
        old.hide()
        old.setParent(None)
        old.deleteLater()
        self._use_native = False
        self._impl = self._create_impl(native=False)
        self._impl.show()

    def InitDriver(self):
        try:
            self._impl.InitDriver()
            if not getattr(self._impl, "_inited", False):
                raise RuntimeError("viewport did not initialize")
        except Exception:
            if not self._use_native:
                raise
            self._swap_to_fallback()
            self._impl.InitDriver()

    def __getattr__(self, name):
        impl = self.__dict__.get("_impl")
        if impl is None:
            raise AttributeError(name)
        return getattr(impl, name)
