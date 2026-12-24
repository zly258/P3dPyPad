# -*- coding: utf-8 -*-
"""Qt viewport backed by the pure-Python software renderer."""

from PySide6 import QtCore, QtGui, QtWidgets


def _raster_warming() -> bool:
    """True while the rasterizer JIT is still warming up in the background."""
    from ..core import backend

    return backend._RASTER_NUMBA_STATE is None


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
        # 后台 JIT 预热完成前，NumPy 全质量一帧约 0.5s；先出快帧保交互，
        # 预热结束再自动补一张全质量图。
        warming = (not fast) and _raster_warming()
        dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
        if fast or warming:
            render_w, render_h = self._fit_render_size(width, height, 900, 700, dpr)
            self._viewer.SetFastMode(True)
            self._viewer.SetSize(render_w, render_h)
        else:
            render_w, render_h = self._fit_render_size(width, height, 1200, 1000, dpr)
            self._viewer.SetFastMode(False)
            self._viewer.SetSize(render_w, render_h)
        image = self._viewer._render_image(self._viewer.View._bg_top, self._viewer.View._bg_bot)
        buf = getattr(image, "_p3d_rgb_array", None)
        if buf is not None:
            # 渲染器已经产出 C 连续 RGB 缓冲，直接包一层 QImage，
            # 由 fromImage 复制进 QPixmap，省掉每帧一次 tobytes 全图拷贝。
            self._last_rgb_buf = buf  # QImage 不持有 Python 缓冲，这里保活
            qimage = QtGui.QImage(
                buf.data,
                image.width,
                image.height,
                int(buf.strides[0]),
                QtGui.QImage.Format_RGB888,
            )
        else:
            data = image.convert("RGB").tobytes("raw", "RGB")
            qimage = QtGui.QImage(
                data,
                image.width,
                image.height,
                image.width * 3,
                QtGui.QImage.Format_RGB888,
            )
        self._pixmap = QtGui.QPixmap.fromImage(qimage)
        self.update()
        if warming:
            QtCore.QTimer.singleShot(150, self._upgrade_when_ready)
        elif fast and not self._idle_timer.isActive() and self._last_mouse is None:
            self._idle_timer.start(160)

    @staticmethod
    def _fit_render_size(width, height, max_w, max_h, dpr=1.0):
        """Clamp to the render budget without ever changing the widget aspect ratio.

        The pixmap is stretched to the widget rect in paintEvent; clamping width and
        height independently used to squash/stretch the model while orbiting. Also
        render at the device pixel ratio so high-DPI screens do not upscale a
        logical-resolution frame (which looks blurry).
        """
        target_w = max(64.0, float(width) * dpr)
        target_h = max(64.0, float(height) * dpr)
        budget_w = float(max_w) * dpr
        budget_h = float(max_h) * dpr
        scale = min(1.0, budget_w / target_w, budget_h / target_h)
        return max(64, int(round(target_w * scale))), max(64, int(round(target_h * scale)))

    def _upgrade_when_ready(self):
        """预热完成后补一张全质量帧；预热期间只轮询状态，不重复渲染。"""
        if _raster_warming():
            QtCore.QTimer.singleShot(150, self._upgrade_when_ready)
            return
        # 拖拽中先不打断：松手时本就会请求全质量重绘。
        self._render_full()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor(245, 247, 250))
        if self._pixmap is not None and not self._pixmap.isNull():
            painter.drawPixmap(self.rect(), self._pixmap)
        self._paint_axis_gizmo(painter)

    def _paint_axis_gizmo(self, painter):
        """Draw bottom-left XYZ triad (Z up; X red, Y green, Z blue with white outline)."""
        if self._viewer is None or self.width() < 80 or self.height() < 80:
            return
        try:
            r_vec, u_vec, v_vec = self._viewer.get_projection_basis()
        except Exception:
            return
        painter.save()
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        arm = max(24.0, min(42.0, min(self.width(), self.height()) * 0.075))
        ox = 20.0 + arm
        oy = float(self.height()) - 20.0 - arm
        axes = [
            ("X", (1.0, 0.0, 0.0), QtGui.QColor(214, 69, 69)),
            ("Y", (0.0, 1.0, 0.0), QtGui.QColor(58, 157, 58)),
            ("Z", (0.0, 0.0, 1.0), QtGui.QColor(58, 111, 214)),
        ]
        # Painter's algorithm: draw furthest axis first
        ordered = sorted(
            axes,
            key=lambda item: float(item[1][0] * v_vec[0] + item[1][1] * v_vec[1] + item[1][2] * v_vec[2]),
        )
        font = painter.font()
        font.setBold(True)
        font.setPixelSize(11)
        painter.setFont(font)
        for label, vec, col in ordered:
            sx = float(vec[0] * r_vec[0] + vec[1] * r_vec[1] + vec[2] * r_vec[2])
            sy = float(vec[0] * u_vec[0] + vec[1] * u_vec[1] + vec[2] * u_vec[2])
            ex = ox + sx * arm
            ey = oy - sy * arm
            # White halo outline for legibility on any background
            halo_pen = QtGui.QPen(QtGui.QColor(255, 255, 255, 220), 4.0, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(halo_pen)
            painter.drawLine(QtCore.QPointF(ox, oy), QtCore.QPointF(ex, ey))
            axis_pen = QtGui.QPen(col, 2.0, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(axis_pen)
            painter.drawLine(QtCore.QPointF(ox, oy), QtCore.QPointF(ex, ey))
            lx = ox + sx * (arm + 11.0)
            ly = oy - sy * (arm + 11.0)
            rect = QtCore.QRectF(lx - 8.0, ly - 8.0, 16.0, 16.0)
            painter.setPen(QtGui.QColor(255, 255, 255, 230))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                painter.drawText(rect.translated(dx, dy), QtCore.Qt.AlignmentFlag.AlignCenter, label)
            painter.setPen(col)
            painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, label)
        painter.setBrush(QtGui.QColor(255, 255, 255))
        painter.setPen(QtGui.QPen(QtGui.QColor(60, 70, 85), 1.2))
        painter.drawEllipse(QtCore.QPointF(ox, oy), 2.8, 2.8)
        painter.restore()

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
