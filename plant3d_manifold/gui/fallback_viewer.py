# -*- coding: utf-8 -*-
"""Qt viewport backed by the pure-Python software renderer."""

import threading
import time

from PySide6 import QtCore, QtGui, QtWidgets


def _raster_state():
    """None while JIT is warming up, True when numba is ready, False if unavailable."""
    from ..core import backend

    return backend._RASTER_NUMBA_STATE


def _raster_warming() -> bool:
    """True while the rasterizer JIT is still warming up in the background."""
    return _raster_state() is None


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

    _frame_ready = QtCore.Signal(int, object, bool, bool, int)

    def __init__(self, parent=None):
        super(FallbackQtViewer3d, self).__init__(parent)
        self._display = None
        self._viewer = None
        self._inited = False
        self._closing = False
        self._last_mouse = None
        self._last_button = None
        self._pixmap = None
        self._last_rgb_buf = None
        self._fast_frame = False
        self._frame_budget = 640
        self._fast_pending = False
        self._render_cond = threading.Condition()
        self._pending_job = None
        self._stop_worker = False
        self._worker_busy = False
        self._worker_thread = None
        self._frame_seq = 0
        self._latest_applied_seq = 0
        self._worker_zbuf_cache = {}
        self._worker_bg_cache = {}
        self._render_timer = QtCore.QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.timeout.connect(self._render_now)
        self._idle_timer = QtCore.QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._render_full)
        self._frame_ready.connect(self._on_frame_ready, QtCore.Qt.QueuedConnection)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.setMinimumSize(200, 160)
        self.setAttribute(QtCore.Qt.WA_OpaquePaintEvent, True)

    def _ensure_worker(self):
        with self._render_cond:
            if self._closing or self._stop_worker:
                return
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._worker_thread = threading.Thread(
                target=self._render_worker_loop,
                name="plant3d-fallback-renderer",
                daemon=True,
            )
            self._worker_thread.start()

    def _render_worker_loop(self):
        while True:
            with self._render_cond:
                while not self._stop_worker and self._pending_job is None:
                    self._render_cond.wait()
                if self._stop_worker:
                    return
                job = self._pending_job
                self._pending_job = None
                self._worker_busy = True
            seq, snapshot, fast, warming, low_power = job
            t0 = time.perf_counter()
            image = None
            try:
                image = snapshot._render_image(snapshot.View._bg_top, snapshot.View._bg_bot)
            except Exception:
                image = None
            elapsed_ms = int(round((time.perf_counter() - t0) * 1000.0))
            emit_ok = False
            with self._render_cond:
                self._worker_busy = False
                if not self._stop_worker:
                    emit_ok = True
                self._render_cond.notify_all()
            if emit_ok and image is not None:
                try:
                    self._frame_ready.emit(
                        seq,
                        image,
                        bool(fast or warming or low_power),
                        bool(warming),
                        elapsed_ms,
                    )
                except RuntimeError:
                    return

    def shutdown(self, timeout: float = 2.0):
        """Stop the background render thread cleanly before window teardown."""
        self._closing = True
        try:
            self._render_timer.stop()
            self._idle_timer.stop()
        except Exception:
            pass
        thread = None
        with self._render_cond:
            self._stop_worker = True
            self._pending_job = None
            thread = self._worker_thread
            self._render_cond.notify_all()
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=max(0.0, float(timeout)))
        self._worker_thread = None

    def wait_for_render(self, timeout_ms: int = 2000) -> bool:
        """Wait for queued/in-flight background render to finish and apply (tests/export)."""
        deadline = time.monotonic() + max(0.0, float(timeout_ms) / 1000.0)
        if self._render_timer.isActive():
            self._render_timer.stop()
            self._render_now()
        while time.monotonic() < deadline:
            with self._render_cond:
                idle = (self._pending_job is None) and (not self._worker_busy)
            if idle:
                QtWidgets.QApplication.processEvents()
                if self._latest_applied_seq >= self._frame_seq:
                    return True
            else:
                time.sleep(0.005)
                QtWidgets.QApplication.processEvents()
        return False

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
        self._ensure_worker()
        self.request_render(fast=False)

    def request_render(self, fast=False):
        if not self._inited or self._closing:
            return
        if fast:
            self._fast_pending = True
            self._idle_timer.start(180)
        else:
            self._fast_pending = False
            self._idle_timer.stop()
        if not self._render_timer.isActive():
            self._render_timer.start(8 if fast else 0)

    def _render_full(self):
        if self._closing or self._last_mouse is not None:
            return
        self.request_render(fast=False)

    def _render_now(self):
        if not self._inited or self._closing or self._viewer is None:
            return
        fast = self._fast_pending
        self._fast_pending = False
        width = max(64, int(self.width()))
        height = max(64, int(self.height()))
        # 后台 JIT 预热完成前，NumPy 全质量一帧约 0.5s；先出快帧保交互，
        # 预热结束再自动补一张全质量图。
        state = _raster_state()
        warming = (not fast) and state is None
        low_power = state is not True
        dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
        if fast or warming or low_power:
            budget = self._frame_budget
            if state is None:
                # JIT still compiling: NumPy fallback is ~50x slower per pixel,
                # so keep EVERY frame (drag included) tiny (<=360px) until ready.
                budget = min(budget, 360)
            elif low_power:
                # NumPy-only installs (no numba): keep interactive drag frames <=360px
                # and idle frames <=560px so orbiting stays responsive without freezing.
                budget = min(budget, 360 if fast else 560)
            # Do not scale low-power / warming budget by HiDPI dpr, keeping physical size <=360px.
            effective_dpr = 1.0 if (state is None or (low_power and fast)) else dpr
            render_w, render_h = self._fit_render_size(width, height, budget, budget, effective_dpr)
            fast_mode = True
        else:
            render_w, render_h = self._fit_render_size(width, height, 1200, 1000, dpr)
            fast_mode = False
        self._viewer.SetFastMode(fast_mode)
        self._viewer.SetSize(render_w, render_h)

        # Clone lightweight view snapshot on the GUI thread so background rendering
        # never races with Orbit/Pan/Zoom or buffer reuse.
        snapshot = self._viewer.clone_snapshot(
            width=render_w,
            height=render_h,
            fast_mode=fast_mode,
            zbuf_cache=self._worker_zbuf_cache,
            bg_cache=self._worker_bg_cache,
        )
        self._ensure_worker()
        with self._render_cond:
            if self._stop_worker:
                return
            self._frame_seq += 1
            seq = self._frame_seq
            self._pending_job = (seq, snapshot, fast, warming, low_power)
            self._render_cond.notify()

    @QtCore.Slot(int, object, bool, bool, int)
    def _on_frame_ready(self, seq: int, image, is_fast_frame: bool, warming: bool, elapsed_ms: int):
        if self._closing or seq < self._latest_applied_seq:
            return
        self._latest_applied_seq = seq
        # Adapt the next interaction frame only. Idle frames keep full resolution.
        if is_fast_frame and not warming:
            if elapsed_ms > 45:
                self._frame_budget = max(360, self._frame_budget - 80)
            elif elapsed_ms < 23:
                self._frame_budget = min(760, self._frame_budget + 40)
        self._fast_frame = bool(is_fast_frame)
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
        elif is_fast_frame and not self._idle_timer.isActive() and self._last_mouse is None:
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
        if self._closing:
            return
        if _raster_warming():
            QtCore.QTimer.singleShot(150, self._upgrade_when_ready)
            return
        # 拖拽中先不打断：松手时本就会请求全质量重绘。
        self._render_full()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor(245, 247, 250))
        if self._pixmap is not None and not self._pixmap.isNull():
            # 拖拽快帧本身分辨率低，直接用最近邻放大省掉整屏双线性插值开销；
            # 静止全质量帧才启用平滑缩放。
            if not self._fast_frame:
                painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
            painter.drawPixmap(self.rect(), self._pixmap)
        if self._viewer is not None:
            right, up, view = self._viewer.get_projection_basis()
            painter.setRenderHint(QtGui.QPainter.Antialiasing)
            origin = QtCore.QPointF(56, self.height() - 56)
            font = painter.font()
            font.setBold(True)
            font.setPixelSize(12)
            painter.setFont(font)
            for i in sorted(range(3), key=lambda k: view[k]):
                dx = float(right[i])
                dy = -float(up[i])
                direction = QtCore.QPointF(dx, dy)
                length = (dx * dx + dy * dy) ** 0.5
                color = QtGui.QColor(("#ce3443", "#188653", "#2865d7")[i])
                painter.setPen(QtGui.QPen(color, 2.2))
                if abs(view[i]) > 0.995 or length < 1e-4:
                    painter.setBrush(color)
                    painter.drawEllipse(origin, 3.0, 3.0)
                    painter.setBrush(QtCore.Qt.NoBrush)
                    label_pos = origin + QtCore.QPointF(-14, 14)
                else:
                    unit = QtCore.QPointF(dx / length, dy / length)
                    tip = origin + direction * 35.0
                    painter.drawLine(origin, tip)
                    if length * 35.0 >= 6.0:
                        perp = QtCore.QPointF(-unit.y(), unit.x())
                        for sign in (-1, 1):
                            painter.drawLine(tip, tip - unit * 6.0 + perp * (sign * 2.5))
                    label_pos = tip + unit * 11.0 + QtCore.QPointF(-4, 4)
                painter.drawText(label_pos, "XYZ"[i])

    def closeEvent(self, event):
        self.shutdown()
        super(FallbackQtViewer3d, self).closeEvent(event)

    def resizeEvent(self, event):
        super(FallbackQtViewer3d, self).resizeEvent(event)
        self.request_render(fast=True)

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
