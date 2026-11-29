# -*- coding: utf-8 -*-
"""Right-hand viewport: native OCC OpenGL viewer with software fallback."""

from PySide6 import QtWidgets

from .fallback_viewer import FallbackQtViewer3d


def _load_native_viewer_class():
    """Import OCC.Display.qtDisplay after selecting the PySide6 backend."""
    from OCC.Display.backend import load_backend

    load_backend("pyside6")
    from OCC.Display.qtDisplay import qtViewer3d

    return qtViewer3d


def _rgb_color(rgb):
    from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB

    return Quantity_Color(
        float(rgb[0]) / 255.0,
        float(rgb[1]) / 255.0,
        float(rgb[2]) / 255.0,
        Quantity_TOC_RGB,
    )


class SafeQtViewer3d(QtWidgets.QWidget):
    """Container that prefers the native OCC viewer and falls back to Qt raster."""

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
