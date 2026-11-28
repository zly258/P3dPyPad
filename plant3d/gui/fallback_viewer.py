# -*- coding: utf-8 -*-
"""Qt viewport backed by the pure-Python software renderer."""

from PySide6 import QtCore, QtGui, QtWidgets


class _QtFallbackDisplay:
    """Delegates rendering to Qt and keeps the Viewer3d API used by the window."""

    def __init__(self, widget, viewer):
        self._widget = widget
        self._viewer = viewer

    def __getattr__(self, name):
        return getattr(self._viewer, name)

    def Repaint(self):
        self._widget.request_render()


class FallbackQtViewer3d(QtWidgets.QWidget):
    """Interactive shaded CAD viewport backed by the built-in software rasterizer."""

    def __init__(self, parent=None):
        super(FallbackQtViewer3d, self).__init__(parent)
        self._display = None
        self._viewer = None
        self._inited = False
        self._last_mouse = None
        self._last_button = None
        self._pixmap = None
        self._fast_pending = False
        self._render_timer = QtCore.QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.timeout.connect(self._render_now)
        self._idle_timer = QtCore.QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._render_full)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.setMinimumSize(200, 160)
        self.setAttribute(QtCore.Qt.WA_OpaquePaintEvent, True)

    def InitDriver(self):
        if self._inited:
            return
        from ..core.backend import Viewer3d

        viewer = Viewer3d()
        viewer.Create()
        viewer.SetModeShaded()
        viewer.Context.DefaultDrawer().SetFaceBoundaryDraw(True)
        viewer.set_bg_gradient_color([245, 247, 250], [235, 238, 242])
        self._viewer = viewer
        self._display = _QtFallbackDisplay(self, viewer)
        self._inited = True
        self.request_render(fast=False)

    def request_render(self, fast=False):
        if not self._inited:
            return
        if fast:
            self._fast_pending = True
            self._idle_timer.start(180)
        else:
            self._fast_pending = False
            self._idle_timer.stop()
        if not self._render_timer.isActive():
            self._render_timer.start(0)

    def _render_full(self):
        if self._last_mouse is not None:
            return
        self.request_render(fast=False)

    def _render_now(self):
        if not self._inited or self._viewer is None:
            return
        fast = self._fast_pending
        self._fast_pending = False
        width = max(64, int(self.width()))
        height = max(64, int(self.height()))
        if fast:
            self._viewer.SetFastMode(True)
            self._viewer.SetSize(min(width, 900), min(height, 700))
        else:
            self._viewer.SetFastMode(False)
            self._viewer.SetSize(min(width, 1200), min(height, 1000))
        image = self._viewer._render_image(self._viewer.View._bg_top, self._viewer.View._bg_bot)
        data = image.convert("RGB").tobytes("raw", "RGB")
        qimage = QtGui.QImage(
            data,
            image.width,
            image.height,
            image.width * 3,
            QtGui.QImage.Format_RGB888,
        ).copy()
        self._pixmap = QtGui.QPixmap.fromImage(qimage)
        self.update()
        if fast and not self._idle_timer.isActive() and self._last_mouse is None:
            self._idle_timer.start(160)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor(245, 247, 250))
        if self._pixmap is not None and not self._pixmap.isNull():
            painter.drawPixmap(self.rect(), self._pixmap)

    def resizeEvent(self, event):
        super(FallbackQtViewer3d, self).resizeEvent(event)
        self.request_render(fast=False)

    def showEvent(self, event):
        super(FallbackQtViewer3d, self).showEvent(event)
        self.request_render(fast=False)

    def mousePressEvent(self, event):
        self._last_mouse = event.position()
        self._last_button = event.button()
        self.setFocus()
        event.accept()

    def mouseMoveEvent(self, event):
        if self._display is None or self._last_mouse is None:
            return
        dx = event.position().x() - self._last_mouse.x()
        dy = event.position().y() - self._last_mouse.y()
        if event.buttons() & QtCore.Qt.LeftButton:
            self._viewer.Orbit(dx, dy)
        elif event.buttons() & (QtCore.Qt.MiddleButton | QtCore.Qt.RightButton):
            self._viewer.Pan(dx, dy)
        self._last_mouse = event.position()
        if dx or dy:
            self.request_render(fast=True)
        event.accept()

    def mouseReleaseEvent(self, event):
        self._last_mouse = None
        self._last_button = None
        self.request_render(fast=False)
        event.accept()

    def mouseDoubleClickEvent(self, event):
        if self._viewer is not None:
            self._viewer.FitAll()
            self.request_render(fast=False)
        event.accept()

    def wheelEvent(self, event):
        if self._viewer is None:
            return
        steps = event.angleDelta().y() / 120.0
        self._viewer.Zoom(1.18 ** steps)
        self.request_render(fast=True)
        event.accept()
