# -*- coding: utf-8 -*-
"""Native OCCT (cadquery-ocp / OCP) OpenGL 3D viewport & display adapter.

Follows the pure PySide6 + cadquery-ocp architecture:
- Plain QWidget (WA_PaintOnScreen, WA_NoSystemBackground, WA_NativeWindow,
  WA_DontCreateNativeAncestors, paintEngine() -> None) — never QOpenGLWidget.
- Aspect_NeutralWindow + PyCapsule(int(winId())) (with int fallback on Linux X11).
- HiDPI physical pixel synchronization + Orthographic projection + MSAA.
- Bottom-left XYZ Triedron (V3d_ZBUFFER); no ViewCube.
- QTimer(0) frame coalescing via ViewportRefreshScheduler for smooth interaction.
"""

from __future__ import annotations

import ctypes
import math
import sys
import time
from typing import Any, Callable, List, Optional, Tuple

import numpy as np
from PySide6 import QtCore, QtWidgets


def _make_win_capsule(win_id: int) -> Any:
    py_capsule_new = ctypes.pythonapi.PyCapsule_New
    py_capsule_new.restype = ctypes.py_object
    py_capsule_new.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p]
    return py_capsule_new(ctypes.c_void_p(int(win_id)), None, None)


def _bind_native_handle(win: Any, win_id: int) -> None:
    """Bind Qt native window handle across Windows (PyCapsule) and Linux X11 (int)."""
    try:
        win.SetNativeHandle(_make_win_capsule(int(win_id)))
    except TypeError:
        win.SetNativeHandle(int(win_id))


def _enum_attr(cls: Any, flat_name: str, enum_cls_name: str) -> Any:
    """Resolve OCCT 7.x flat enum or OCCT 8.x scoped enum safely."""
    if hasattr(cls, flat_name):
        return getattr(cls, flat_name)
    enum_cls = getattr(cls, enum_cls_name, None)
    if enum_cls is not None and hasattr(enum_cls, flat_name):
        return getattr(enum_cls, flat_name)
    raise AttributeError(f"Cannot resolve enum {cls.__name__}.{flat_name}")


def _to_quantity_color(color: Any, default_rgb: Tuple[float, float, float] = (0.55, 0.58, 0.62)):
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB

    if color is None:
        return Quantity_Color(default_rgb[0], default_rgb[1], default_rgb[2], Quantity_TOC_RGB)
    if isinstance(color, Quantity_Color):
        return color
    if hasattr(color, "Red") and hasattr(color, "Green") and hasattr(color, "Blue"):
        return Quantity_Color(float(color.Red()), float(color.Green()), float(color.Blue()), Quantity_TOC_RGB)
    if isinstance(color, (list, tuple)) and len(color) >= 3:
        r, g, b = float(color[0]), float(color[1]), float(color[2])
        if max(r, g, b) > 1.0:
            r, g, b = r / 255.0, g / 255.0, b / 255.0
        r = min(1.0, max(0.0, r))
        g = min(1.0, max(0.0, g))
        b = min(1.0, max(0.0, b))
        return Quantity_Color(r, g, b, Quantity_TOC_RGB)
    if isinstance(color, str):
        named = {
            "white": (1.0, 1.0, 1.0),
            "black": (0.0, 0.0, 0.0),
            "red": (0.85, 0.22, 0.22),
            "green": (0.20, 0.65, 0.30),
            "blue": (0.22, 0.45, 0.85),
            "gray": (0.55, 0.58, 0.62),
            "grey": (0.55, 0.58, 0.62),
        }
        rgb = named.get(color.strip().lower(), default_rgb)
        return Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_RGB)
    return Quantity_Color(default_rgb[0], default_rgb[1], default_rgb[2], Quantity_TOC_RGB)


# Camera directions matching core.backend.Viewer3d.get_projection_basis() (eye direction, up)
_VIEW_DIRECTIONS = {
    "iso": ((1.0, -1.15, 0.82), (0.0, 0.0, 1.0)),
    "front": ((0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
    "rear": ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "left": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "right": ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "top": ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "bottom": ((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)),
}


class ViewportRefreshScheduler:
    """Coalesces camera/redraw requests per Qt event-loop tick to prevent GUI drag lag."""

    _LEVEL_NONE = 0
    _LEVEL_IMMEDIATE = 1
    _LEVEL_REDRAW = 2
    _LEVEL_FULL = 3

    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget],
        *,
        on_immediate: Callable[[], None],
        on_redraw: Callable[[], None],
        on_full: Callable[[], None],
        on_pan: Optional[Callable[[int, int], None]] = None,
        on_orbit: Optional[Callable[[int, int], None]] = None,
        deadband_px: float = 2.0,
        throttle_ms: float = 16.0,
    ) -> None:
        self._on_immediate = on_immediate
        self._on_redraw = on_redraw
        self._on_full = on_full
        self._on_pan = on_pan
        self._on_orbit = on_orbit
        self._deadband_px = float(deadband_px)
        self._throttle_s = float(throttle_ms) / 1000.0
        self._pending_level = self._LEVEL_NONE
        self._pending_pan: Tuple[int, int] = (0, 0)
        self._pending_orbit: Optional[Tuple[int, int]] = None
        self._last_hover_pos: Optional[Tuple[int, int]] = None
        self._last_hover_ts = 0.0
        self.flush_count = 0

        self._timer: Optional[QtCore.QTimer] = None
        if parent is not None:
            self._timer = QtCore.QTimer(parent)
            self._timer.setSingleShot(True)
            self._timer.setInterval(0)
            self._timer.timeout.connect(self.flush)

    def _arm(self) -> None:
        if self._timer is not None and not self._timer.isActive():
            self._timer.start(0)

    def request_immediate(self) -> None:
        if self._pending_level < self._LEVEL_IMMEDIATE:
            self._pending_level = self._LEVEL_IMMEDIATE
        self._arm()

    def request_redraw(self) -> None:
        if self._pending_level < self._LEVEL_REDRAW:
            self._pending_level = self._LEVEL_REDRAW
        self._arm()

    def request_full(self) -> None:
        self._pending_level = self._LEVEL_FULL
        self._arm()

    def queue_pan(self, dx: int, dy: int) -> None:
        if dx == 0 and dy == 0:
            return
        self._pending_pan = (self._pending_pan[0] + int(dx), self._pending_pan[1] + int(dy))
        self._arm()

    def queue_orbit(self, px: int, py: int) -> None:
        self._pending_orbit = (int(px), int(py))
        self._arm()

    def flush(self) -> None:
        pan_dx, pan_dy = self._pending_pan
        self._pending_pan = (0, 0)
        orbit_pt = self._pending_orbit
        self._pending_orbit = None
        level = self._pending_level
        self._pending_level = self._LEVEL_NONE

        cam_moved = False
        if (pan_dx != 0 or pan_dy != 0) and self._on_pan is not None:
            self._on_pan(pan_dx, pan_dy)
            cam_moved = True
        if orbit_pt is not None and self._on_orbit is not None:
            self._on_orbit(orbit_pt[0], orbit_pt[1])
            cam_moved = True

        if level >= self._LEVEL_FULL:
            self._on_full()
            self.flush_count += 1
        elif level >= self._LEVEL_REDRAW:
            self._on_redraw()
            self.flush_count += 1
        elif level >= self._LEVEL_IMMEDIATE and not cam_moved:
            self._on_immediate()
            self.flush_count += 1
        elif cam_moved:
            self._on_immediate()
            self.flush_count += 1


class OcpViewer3d:
    """Native OCP OpenGL display adapter compatible with Plant 3D Viewer3d calls."""

    def __init__(self) -> None:
        self._is_native_occt = True
        self._inited = False
        self._display_conn: Any = None
        self._driver: Any = None
        self.Viewer: Any = None
        self.View: Any = None
        self.Context: Any = None
        self._win: Any = None
        self._ais_objects: List[Any] = []
        self._mode: str = "shaded"
        self._dpr: float = 1.0
        self._width: int = 800
        self._height: int = 600
        self._triedron_enabled: bool = False
        self._host_widget: Any = None
        self.step_warnings: List[str] = []

    def _warn(self, tag: str, exc: Exception) -> None:
        self.step_warnings.append(f"[{tag}] {type(exc).__name__}: {exc}")

    def Create(
        self,
        window_handle: Optional[int] = None,
        width: int = 800,
        height: int = 600,
        dpr: float = 1.0,
        show_triedron: bool = True,
    ) -> None:
        from OCP.AIS import AIS_InteractiveContext, AIS_Shaded
        from OCP.Aspect import (
            Aspect_DisplayConnection,
            Aspect_GFM_VER,
            Aspect_NeutralWindow,
            Aspect_POM_Fill,
            Aspect_TOL_SOLID,
            Aspect_TOTP_LEFT_LOWER,
        )
        from OCP.Graphic3d import (
            Graphic3d_Camera,
            Graphic3d_CLight,
            Graphic3d_PolygonOffset,
            Graphic3d_TypeOfLightSource_Directional,
        )
        from OCP.gp import gp_Dir
        from OCP.OpenGl import OpenGl_GraphicDriver
        from OCP.Prs3d import Prs3d_LineAspect
        from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
        from OCP.V3d import V3d_Viewer, V3d_ZBUFFER

        self._dpr = max(1.0, float(dpr))
        self._width = max(16, int(width))
        self._height = max(16, int(height))

        self._display_conn = Aspect_DisplayConnection()
        self._driver = OpenGl_GraphicDriver(self._display_conn)
        self.Viewer = V3d_Viewer(self._driver)
        self.Viewer.SetDefaultLights()
        try:
            key_light = Graphic3d_CLight(Graphic3d_TypeOfLightSource_Directional)
            key_light.SetDirection(gp_Dir(-1.0, -1.0, -1.6))
            key_light.SetIntensity(1.0)
            self.Viewer.AddLight(key_light)
        except Exception as exc:
            self._warn("DirectionalLight", exc)
        self.Viewer.SetLightOn()
        self.View = self.Viewer.CreateView()

        self._win = Aspect_NeutralWindow()
        if window_handle is not None:
            _bind_native_handle(self._win, int(window_handle))
            self._win.SetSize(self._width, self._height)
        else:
            self._win.SetVirtual(True)
            self._win.SetSize(self._width, self._height)
        self.View.SetWindow(self._win)
        if not self._win.IsMapped():
            self._win.Map()

        # Mandatory orthographic projection
        try:
            proj_ortho = _enum_attr(Graphic3d_Camera, "Projection_Orthographic", "Projection_e")
            self.View.Camera().SetProjectionType(proj_ortho)
        except Exception as exc:
            self._warn("OrthoProjection", exc)

        # Anti-aliasing & optional HiDPI resolution
        try:
            rp = self.View.ChangeRenderingParams()
            rp.NbMsaaSamples = 4
            rp.IsAntialiasingEnabled = True
            if hasattr(rp, "LineFeather"):
                rp.LineFeather = 1.0
            if hasattr(rp, "Resolution"):
                rp.Resolution = max(96, int(round(96.0 * self._dpr)))
        except Exception as exc:
            self._warn("RenderingParams", exc)

        # Cool-gray gradient background
        try:
            self.View.SetBgGradientColors(
                Quantity_Color(0.88, 0.90, 0.93, Quantity_TOC_RGB),
                Quantity_Color(0.96, 0.97, 0.98, Quantity_TOC_RGB),
                Aspect_GFM_VER,
                False,
            )
        except Exception as exc:
            self._warn("BgGradient", exc)

        # Bottom-left XYZ Triedron (no ViewCube)
        if show_triedron:
            try:
                self.View.TriedronDisplay(
                    Aspect_TOTP_LEFT_LOWER,
                    Quantity_Color(0.18, 0.24, 0.34, Quantity_TOC_RGB),
                    0.09,
                    V3d_ZBUFFER,
                )
                self._triedron_enabled = True
            except Exception as exc:
                self._warn("Triedron", exc)

        self.Context = AIS_InteractiveContext(self.Viewer)
        self.Context.SetDisplayMode(AIS_Shaded, False)

        # DefaultDrawer: 1.4px dark blue-gray face boundaries, UIso/VIso=0, polygon offset
        try:
            drawer = self.Context.DefaultDrawer()
            drawer.SetFaceBoundaryDraw(True)
            drawer.SetDeviationCoefficient(0.002)
            drawer.SetDeviationAngle(0.35)
            drawer.UIsoAspect().SetNumber(0)
            drawer.VIsoAspect().SetNumber(0)
            drawer.SetFaceBoundaryAspect(
                Prs3d_LineAspect(
                    Quantity_Color(0.10, 0.14, 0.20, Quantity_TOC_RGB),
                    Aspect_TOL_SOLID,
                    1.4,
                )
            )
            try:
                po = Graphic3d_PolygonOffset()
                po.Mode = Aspect_POM_Fill
                po.Factor = 1.0
                po.Units = 1.0
                drawer.ShadingAspect().Aspect().SetPolygonOffset(po)
            except Exception as exc:
                self._warn("PolygonOffset", exc)
        except Exception as exc:
            self._warn("DefaultDrawer", exc)

        self._inited = True
        self.View_Iso()
        try:
            self.View.MustBeResized()
            self.View.Redraw()
        except Exception as exc:
            self._warn("InitialRedraw", exc)

    def SetSize(self, w: int, h: int, dpr: Optional[float] = None) -> None:
        if dpr is not None:
            self._dpr = max(1.0, float(dpr))
        self._width = max(16, int(w))
        self._height = max(16, int(h))
        if not self._inited or self._win is None or self.View is None:
            return
        self._win.SetSize(self._width, self._height)
        try:
            rp = self.View.ChangeRenderingParams()
            if hasattr(rp, "Resolution"):
                rp.Resolution = max(96, int(round(96.0 * self._dpr)))
        except Exception:
            pass
        self.View.MustBeResized()

    def SetModeShaded(self) -> None:
        self._mode = "shaded"
        if not self._inited:
            return
        from OCP.AIS import AIS_Shaded

        try:
            self.View.SetComputedMode(False)
        except Exception:
            pass
        try:
            drawer = self.Context.DefaultDrawer()
            drawer.UIsoAspect().SetNumber(0)
            drawer.VIsoAspect().SetNumber(0)
        except Exception:
            pass
        self.Context.SetDisplayMode(AIS_Shaded, False)
        for ais in self._ais_objects:
            try:
                self.Context.SetDisplayMode(ais, AIS_Shaded, False)
            except Exception:
                pass
        self.Context.UpdateCurrentViewer()

    def SetModeWireFrame(self) -> None:
        self._mode = "wireframe"
        if not self._inited:
            return
        from OCP.AIS import AIS_WireFrame

        try:
            self.View.SetComputedMode(False)
        except Exception:
            pass
        try:
            drawer = self.Context.DefaultDrawer()
            drawer.UIsoAspect().SetNumber(4)
            drawer.VIsoAspect().SetNumber(0)
            drawer.SetIsoOnPlane(False)
        except Exception:
            pass
        self.Context.SetDisplayMode(AIS_WireFrame, False)
        for ais in self._ais_objects:
            try:
                self.Context.SetDisplayMode(ais, AIS_WireFrame, False)
            except Exception:
                pass
        self.Context.UpdateCurrentViewer()

    def SetModeHLR(self) -> None:
        self._mode = "hlr"
        if not self._inited:
            return
        from OCP.AIS import AIS_Shaded

        try:
            self.Context.SetDisplayMode(AIS_Shaded, False)
            self.View.SetComputedMode(True)
            self.View.Redraw()
        except Exception:
            try:
                self.Context.DefaultDrawer().SetFaceBoundaryDraw(True)
                self.Context.UpdateCurrentViewer()
            except Exception:
                pass

    def DisplayShape(
        self,
        shape: Any,
        color: Any = None,
        material: Any = None,
        transparency: float = 0.0,
        update: bool = True,
        **kwargs: Any,
    ) -> List[Any]:
        if not self._inited:
            return []
        from OCP.AIS import AIS_Shaded, AIS_Shape, AIS_WireFrame
        from OCP.Graphic3d import Graphic3d_MaterialAspect, Graphic3d_NOM_PLASTIC

        explicit_qcol = _to_quantity_color(color) if color is not None else None
        ais_list: List[Any] = []
        items = shape if isinstance(shape, (list, tuple)) else [shape]
        display_mode = AIS_WireFrame if self._mode == "wireframe" else AIS_Shaded

        for item in items:
            occ_shape = getattr(item, "shape", item)
            if occ_shape is None:
                continue
            try:
                if occ_shape.IsNull():
                    continue
            except Exception:
                continue

            item_qcol = explicit_qcol
            if item_qcol is None:
                item_qcol = _to_quantity_color(getattr(item, "color", None))
            ais = AIS_Shape(occ_shape)
            ais.SetColor(item_qcol)
            if material is not None:
                try:
                    if isinstance(material, Graphic3d_MaterialAspect):
                        mat_obj = material
                    else:
                        mat_obj = Graphic3d_MaterialAspect(material)
                    mat_obj.SetColor(item_qcol)
                    ais.SetMaterial(mat_obj)
                except Exception:
                    pass
            else:
                try:
                    mat_obj = Graphic3d_MaterialAspect(Graphic3d_NOM_PLASTIC)
                    mat_obj.SetColor(item_qcol)
                    ais.SetMaterial(mat_obj)
                except Exception:
                    pass

            if transparency and float(transparency) > 0.0:
                try:
                    ais.SetTransparency(min(0.95, max(0.0, float(transparency))))
                except Exception:
                    pass

            self.Context.Display(ais, display_mode, -1, False)
            self._ais_objects.append(ais)
            ais_list.append(ais)

        if update and ais_list:
            self.Context.UpdateCurrentViewer()
        return ais_list

    def EraseAll(self) -> None:
        if not self._inited or self.Context is None:
            self._ais_objects.clear()
            return
        try:
            self.Context.ClearDetected(False)
        except Exception:
            pass
        for ais in list(self._ais_objects):
            try:
                if self.Context.IsSelected(ais):
                    self.Context.AddOrRemoveSelected(ais, False)
            except Exception:
                pass
            try:
                self.Context.Remove(ais, False)
            except Exception:
                pass
        try:
            self.Context.RemoveAll(False)
        except Exception:
            pass
        self._ais_objects.clear()

    def FitAll(self, margin: float = 0.05) -> None:
        if not self._inited or self.View is None:
            return
        try:
            self.View.MustBeResized()
        except Exception:
            pass
        self.View.FitAll(float(margin), False)
        self.View.ZFitAll()

    def Repaint(self) -> None:
        if not self._inited or self.View is None:
            return
        self.View.Redraw()

    def _set_view_preset(self, name: str) -> None:
        if not self._inited or self.View is None:
            return
        proj, up = _VIEW_DIRECTIONS[name]
        self.View.SetProj(*proj)
        self.View.SetUp(*up)

    def View_Iso(self) -> None:
        self._set_view_preset("iso")

    def View_Front(self) -> None:
        self._set_view_preset("front")

    def View_Rear(self) -> None:
        self._set_view_preset("rear")

    def View_Left(self) -> None:
        self._set_view_preset("left")

    def View_Right(self) -> None:
        self._set_view_preset("right")

    def View_Top(self) -> None:
        self._set_view_preset("top")

    def View_Bottom(self) -> None:
        self._set_view_preset("bottom")

    def set_bg_gradient_color(self, top_rgb: Any, bottom_rgb: Any, *args: Any) -> None:
        if not self._inited or self.View is None:
            return
        from OCP.Aspect import Aspect_GFM_VER

        c1 = _to_quantity_color(top_rgb, (0.88, 0.90, 0.93))
        c2 = _to_quantity_color(bottom_rgb, (0.96, 0.97, 0.98))
        self.View.SetBgGradientColors(c1, c2, Aspect_GFM_VER, False)

    def get_projection_basis(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (right, up, view_towards_camera) matching core.backend.Viewer3d."""
        if self._inited and self.View is not None:
            try:
                cam = self.View.Camera()
                eye = cam.Eye()
                ctr = cam.Center()
                up_dir = cam.Up()
                v = np.array([eye.X() - ctr.X(), eye.Y() - ctr.Y(), eye.Z() - ctr.Z()], dtype=np.float64)
                nv = float(np.linalg.norm(v))
                if nv > 1e-9:
                    v /= nv
                    u = np.array([up_dir.X(), up_dir.Y(), up_dir.Z()], dtype=np.float64)
                    nu = float(np.linalg.norm(u))
                    if nu > 1e-9:
                        u /= nu
                        r = np.cross(u, v)
                        nr = float(np.linalg.norm(r))
                        if nr > 1e-9:
                            r /= nr
                            u = np.cross(v, r)
                            u /= max(float(np.linalg.norm(u)), 1e-9)
                            return r, u, v
            except Exception:
                pass
        v = np.array([1.0, -1.15, 0.82], dtype=np.float64)
        v /= np.linalg.norm(v)
        r = np.cross(np.array([0.0, 0.0, 1.0]), v)
        r /= np.linalg.norm(r)
        u = np.cross(v, r)
        u /= np.linalg.norm(u)
        return r, u, v

    def close(self) -> None:
        try:
            self.EraseAll()
        except Exception:
            pass
        if self._host_widget is not None:
            try:
                self._host_widget.close()
                self._host_widget.deleteLater()
            except Exception:
                pass
            self._host_widget = None


class OcpQtViewer3d(QtWidgets.QWidget):
    """Pure PySide6 + cadquery-ocp native OpenGL CAD viewport (no QOpenGLWidget)."""

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(parent)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_PaintOnScreen, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(200, 160)

        self._inited = False
        self._display: Optional[OcpViewer3d] = None
        self._drag_mode = ""
        self._last_pos = QtCore.QPoint()

        self._resize_timer = QtCore.QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self.sync_size)

        self._scheduler = ViewportRefreshScheduler(
            self,
            on_immediate=self._do_redraw_immediate,
            on_redraw=self._do_redraw,
            on_full=self._do_update_viewer,
            on_pan=self._do_pan,
            on_orbit=self._do_orbit,
        )

    def paintEngine(self) -> Any:
        return None

    def _dpr(self) -> float:
        try:
            return max(1.0, float(self.devicePixelRatioF() or 1.0))
        except Exception:
            return 1.0

    def _phys(self, lx: float, ly: float) -> Tuple[int, int]:
        d = self._dpr()
        return int(round(lx * d)), int(round(ly * d))

    def _phys_size(self) -> Tuple[int, int]:
        d = self._dpr()
        w = max(40, int(self.width()))
        h = max(40, int(self.height()))
        return max(1, int(round(w * d))), max(1, int(round(h * d)))

    def InitDriver(self) -> None:
        if self._inited:
            return
        w, h = self._phys_size()
        disp = OcpViewer3d()
        disp.Create(
            window_handle=int(self.winId()),
            width=w,
            height=h,
            dpr=self._dpr(),
            show_triedron=True,
        )
        self._display = disp
        self._inited = True

    def request_render(self, fast: bool = False) -> None:
        if not self._inited:
            return
        if fast:
            self._scheduler.request_immediate()
        else:
            self._scheduler.request_redraw()

    def _do_redraw_immediate(self) -> None:
        if self._inited and self._display is not None and self._display.View is not None:
            try:
                self._display.View.RedrawImmediate()
            except Exception:
                try:
                    self._display.View.Redraw()
                except Exception:
                    pass

    def _do_redraw(self) -> None:
        if self._inited and self._display is not None and self._display.View is not None:
            try:
                self._display.View.Redraw()
            except Exception:
                pass

    def _do_update_viewer(self) -> None:
        if self._inited and self._display is not None and self._display.Context is not None:
            try:
                self._display.Context.UpdateCurrentViewer()
            except Exception:
                pass

    def _do_pan(self, dx: int, dy: int) -> None:
        if self._inited and self._display is not None and self._display.View is not None:
            self._display.View.Pan(int(dx), int(dy))

    def _do_orbit(self, px: int, py: int) -> None:
        if self._inited and self._display is not None and self._display.View is not None:
            self._display.View.Rotation(int(px), int(py))

    def sync_size(self) -> None:
        if not self._inited or self._display is None:
            return
        if not self.isVisible() or self.width() < 20 or self.height() < 20:
            return
        w, h = self._phys_size()
        self._display.SetSize(w, h, dpr=self._dpr())
        self._scheduler.request_redraw()

    def paintEvent(self, event: Any) -> None:
        if self._inited and self.isVisible():
            self._scheduler.request_redraw()

    def showEvent(self, event: Any) -> None:
        super().showEvent(event)
        QtCore.QTimer.singleShot(0, self.sync_size)
        QtCore.QTimer.singleShot(60, self.sync_size)

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if self._inited and self.isVisible():
            self._resize_timer.start(25)

    @staticmethod
    def _event_pos(event: Any) -> QtCore.QPoint:
        return event.position().toPoint() if hasattr(event, "position") else event.pos()

    def mousePressEvent(self, event: Any) -> None:
        if not self._inited or self._display is None:
            return
        pos = self._event_pos(event)
        self._last_pos = pos
        px, py = self._phys(pos.x(), pos.y())
        self.setFocus()
        btn = event.button()
        mods = event.modifiers()
        if btn == QtCore.Qt.MouseButton.LeftButton:
            self._drag_mode = "orbit"
            self._display.View.StartRotation(px, py)
        elif btn == QtCore.Qt.MouseButton.MiddleButton:
            if mods & QtCore.Qt.KeyboardModifier.ShiftModifier:
                self._drag_mode = "pan"
            else:
                self._drag_mode = "orbit"
                self._display.View.StartRotation(px, py)
        elif btn == QtCore.Qt.MouseButton.RightButton:
            self._drag_mode = "pan"
        event.accept()

    def mouseMoveEvent(self, event: Any) -> None:
        if not self._inited or self._display is None or not self._drag_mode:
            return
        pos = self._event_pos(event)
        px, py = self._phys(pos.x(), pos.y())
        if self._drag_mode == "pan":
            dx = int(round((pos.x() - self._last_pos.x()) * self._dpr()))
            dy = int(round((pos.y() - self._last_pos.y()) * self._dpr()))
            self._last_pos = pos
            self._scheduler.queue_pan(dx, -dy)
        elif self._drag_mode == "orbit":
            self._last_pos = pos
            self._scheduler.queue_orbit(px, py)
        event.accept()

    def mouseReleaseEvent(self, event: Any) -> None:
        if self._inited:
            self._scheduler.flush()
            self._scheduler.request_redraw()
        self._drag_mode = ""
        event.accept()

    def mouseDoubleClickEvent(self, event: Any) -> None:
        if self._inited and self._display is not None:
            self._display.FitAll()
            self._display.Repaint()
        event.accept()

    def wheelEvent(self, event: Any) -> None:
        if not self._inited or self._display is None or self._display.View is None:
            return
        delta = event.angleDelta().y()
        if delta == 0:
            return
        steps = max(-3.0, min(3.0, delta / 120.0))
        factor = 1.09 ** steps
        pos = self._event_pos(event)
        px, py = self._phys(pos.x(), pos.y())
        try:
            self._display.View.StartZoomAtPoint(px, py)
            dx = int(round(120.0 * (factor - 1.0)))
            self._display.View.ZoomAtPoint(px, py, px + dx, py)
        except Exception:
            try:
                self._display.View.SetZoom(factor)
            except Exception:
                pass
        self._scheduler.request_redraw()
        event.accept()


def open_native_offscreen_display(
    width: int = 1024,
    height: int = 1024,
    show_triedron: bool = False,
) -> OcpViewer3d:
    """Create a native OCP OpenGL display backed by a minimal Qt native window.

    Keeps the host widget attached to ``display._host_widget`` so callers can
    clean it up via ``display.close()``.
    """
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv[:1])

    host = OcpQtViewer3d()
    host.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
    host.setWindowFlags(
        QtCore.Qt.WindowType.Tool
        | QtCore.Qt.WindowType.FramelessWindowHint
    )
    host.resize(int(width), int(height))
    host.move(-10000, -10000)
    host.show()
    app.processEvents()

    disp = OcpViewer3d()
    disp.Create(
        window_handle=int(host.winId()),
        width=int(width),
        height=int(height),
        dpr=1.0,
        show_triedron=show_triedron,
    )
    disp._host_widget = host
    app.processEvents()
    return disp
