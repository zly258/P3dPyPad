# -*- coding: utf-8 -*-
"""AutoCAD Plant 3D Shaded + Edges Isometric Preview & 3D CAD Dimension Renderer.

Reproduces the official AutoCAD Plant 3D Catalog / Spec Editor isometric preview style:
- Pure white background (`#FFFFFF`) with shaded solid faces and thin deep-gray feature edges.
- Isometric square pipe centerline origin marker (`□`) at `(0, 0, 0)`.
- Authentic 3D isometric black CAD dimensions:
  * 3D isometric extension (witness) lines projected along true CAD axes (`±X`, `±Y`, `±Z`)
    with standard gap and overshoot past the dimension line.
  * Automatic collinear chain grouping (e.g., `H` + `SH` + `OH`, or `b1` + `b2`) and
    baseline tier stacking (e.g., `D` -> `K` -> `H`) so dimension lines never collide.
  * Hollow acute CAD arrowheads (`ClosedBlank` style: white fill with black outline),
    automatically switching between internal arrows (wide spans) and external inward-pointing
    arrows with leader tails (narrow spans like `SH`, `OH`, `W`, `L`, `HD3`).
  * Isometric-aligned rotated bold black parameter labels (`D`, `K`, `H`, `W`, `L`, `HD3`, `SH`, `OH`, etc.)
    with enlarged, easy-to-read typography on both 640px and 200px catalog previews.
"""

from __future__ import annotations

import math
import os
import re
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PREVIEW_EDGE_RGB = (58, 66, 78)
PREVIEW_NATIVE_EDGE_RGB = (38, 43, 51)
PREVIEW_NATIVE_EDGE_WIDTH = 1.2
PREVIEW_RENDER_SIZE = 1280
# 软件回退光栅器按 2x 超采样渲染再降采样，线宽取 1.6 保证深灰边线可见
PREVIEW_EDGE_WIDTH = 1.6


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    windir = os.environ.get("WINDIR", r"C:\Windows")
    win_fonts = os.path.join(windir, "Fonts")
    candidates = [
        # 优先覆盖中文参数名，避免脚本里的中文标签渲染成方框。
        # 微软雅黑同时覆盖中英文，整张图观感也统一。
        os.path.join(win_fonts, "msyhbd.ttc" if bold else "msyh.ttc"),
        os.path.join(win_fonts, "msyhbd.ttf" if bold else "msyh.ttf"),
        os.path.join(win_fonts, "simhei.ttf"),
        os.path.join(win_fonts, "simsun.ttc"),
        os.path.join(win_fonts, "arialbd.ttf" if bold else "arial.ttf"),
        os.path.join(win_fonts, "calibrib.ttf" if bold else "calibri.ttf"),
        os.path.join(win_fonts, "segoeuib.ttf" if bold else "segoeui.ttf"),
        os.path.join(win_fonts, "tahomabd.ttf" if bold else "tahoma.ttf"),
        os.path.join(win_fonts, "msyhbd.ttc" if bold else "msyh.ttc"),
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def _make_occ_color(r: float, g: float, b: float):
    try:
        from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
        return Quantity_Color(float(r), float(g), float(b), Quantity_TOC_RGB)
    except Exception:
        from ..core.backend import Quantity_Color
        return Quantity_Color((float(r), float(g), float(b)))


def _configure_native_occt_display(display, size: int = PREVIEW_RENDER_SIZE) -> None:
    """配置原生 OCCT OpenGL 离屏视口：纯白背景、8x MSAA、主方向光与高精度面边界线。"""
    display.SetSize(int(size), int(size))
    display.SetModeShaded()
    try:
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])
    except Exception:
        pass
    try:
        rp = display.View.ChangeRenderingParams()
        rp.NbMsaaSamples = 8
        rp.IsAntialiasingEnabled = True
    except Exception:
        pass
    try:
        from OCP.Graphic3d import Graphic3d_TypeOfShadingModel_Phong
        display.View.SetShadingModel(Graphic3d_TypeOfShadingModel_Phong)
    except Exception:
        pass
    try:
        from OCP.Graphic3d import Graphic3d_CLight, Graphic3d_TypeOfLightSource_Directional
        from OCP.gp import gp_Dir

        viewer = display.Viewer
        viewer.SetDefaultLights()
        light = Graphic3d_CLight(Graphic3d_TypeOfLightSource_Directional)
        light.SetDirection(gp_Dir(-1.0, -1.0, -1.6))
        light.SetIntensity(1.0)
        viewer.AddLight(light)
        viewer.SetLightOn()
    except Exception:
        pass
    try:
        ctx = getattr(display, "Context", None)
        if ctx is not None and hasattr(ctx, "DefaultDrawer"):
            drawer = ctx.DefaultDrawer()
            if hasattr(drawer, "SetDeviationCoefficient"):
                drawer.SetDeviationCoefficient(0.0008)
            if hasattr(drawer, "SetDeviationAngle"):
                drawer.SetDeviationAngle(0.12)
            if hasattr(drawer, "SetFaceBoundaryDraw"):
                drawer.SetFaceBoundaryDraw(True)
            if hasattr(drawer, "FaceBoundaryAspect"):
                from OCP.Aspect import Aspect_TOL_SOLID
                aspect = drawer.FaceBoundaryAspect()
                aspect.SetColor(_make_occ_color(
                    PREVIEW_NATIVE_EDGE_RGB[0] / 255.0,
                    PREVIEW_NATIVE_EDGE_RGB[1] / 255.0,
                    PREVIEW_NATIVE_EDGE_RGB[2] / 255.0,
                ))
                aspect.SetWidth(PREVIEW_NATIVE_EDGE_WIDTH)
                aspect.SetTypeOfLine(Aspect_TOL_SOLID)
    except Exception:
        pass


def open_offscreen_display(style: str = "pyocc_shaded", prefer_native: bool = False):
    """创建高清离屏 3D 视口：默认走纯 CPU 软件光栅器以保批量发布稳定；
    当 prefer_native=True 或环境变量 P3DPYPAD_NATIVE_OFFSCREEN=1 时优先走原生 OCP OpenGL 视口，失败自动回退。"""
    use_native = bool(prefer_native) or (
        os.environ.get("P3DPYPAD_NATIVE_OFFSCREEN", "").strip().lower() in ("1", "true", "yes")
    )
    if use_native:
        try:
            from ..gui.ocp_viewer import open_native_offscreen_display

            display = open_native_offscreen_display(
                PREVIEW_RENDER_SIZE, PREVIEW_RENDER_SIZE, show_triedron=False
            )
            _configure_native_occt_display(display, size=PREVIEW_RENDER_SIZE)
            return display
        except Exception:
            pass

    from ..core.backend import Viewer3d, wait_for_rasterizer

    display = Viewer3d()
    display.Create()
    display.SetSize(PREVIEW_RENDER_SIZE, PREVIEW_RENDER_SIZE)
    display.SetModeShaded()
    display._is_native_occt = False
    # 发布/预览通常渲染一两帧就退出：等后台 JIT 预热完成，比整帧走 NumPy 回退快得多。
    try:
        wait_for_rasterizer(5.0)
    except Exception:
        pass
    try:
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])
    except Exception:
        pass
    try:
        from OCP.Graphic3d import Graphic3d_TypeOfShadingModel_Phong
        display.View.SetShadingModel(Graphic3d_TypeOfShadingModel_Phong)
    except Exception:
        pass
    try:
        ctx = getattr(display, "Context", None)
        if ctx is not None and hasattr(ctx, "DefaultDrawer"):
            drawer = ctx.DefaultDrawer()
            if hasattr(drawer, "SetDeviationCoefficient"):
                drawer.SetDeviationCoefficient(0.0008)
            if hasattr(drawer, "SetDeviationAngle"):
                drawer.SetDeviationAngle(0.12)
            if hasattr(drawer, "SetFaceBoundaryDraw"):
                drawer.SetFaceBoundaryDraw(True)
            if hasattr(drawer, "FaceBoundaryAspect"):
                from OCP.Aspect import Aspect_TOL_SOLID
                aspect = drawer.FaceBoundaryAspect()
                aspect.SetColor(_make_occ_color(
                    PREVIEW_EDGE_RGB[0] / 255.0,
                    PREVIEW_EDGE_RGB[1] / 255.0,
                    PREVIEW_EDGE_RGB[2] / 255.0,
                ))
                aspect.SetWidth(PREVIEW_EDGE_WIDTH)
                aspect.SetTypeOfLine(Aspect_TOL_SOLID)
    except Exception:
        pass
    return display


def close_display(display):
    try:
        display.EraseAll()
    except Exception:
        pass
    if hasattr(display, "close"):
        try:
            display.close()
        except Exception:
            pass


def _dump_view(display, path: str) -> None:
    if not display.View.Dump(path):
        raise RuntimeError("视口抓图失败")
    if not os.path.isfile(path) or os.path.getsize(path) < 100:
        raise RuntimeError("预览图为空")


def _set_face_boundaries(display, enabled: bool) -> None:
    try:
        ctx = getattr(display, "Context", None)
        if ctx is not None and hasattr(ctx, "DefaultDrawer"):
            ctx.DefaultDrawer().SetFaceBoundaryDraw(bool(enabled))
    except Exception:
        pass


def _square_around_part(image: Image.Image, pad: int = 26) -> Image.Image:
    """Crops the rendered image into a centered square around non-white pixels."""
    gray = image.convert("L")
    mask = gray.point(lambda pixel: 255 if pixel < 245 else 0)
    box = mask.getbbox()
    if not box:
        side = min(image.size)
        left = (image.width - side) // 2
        top = (image.height - side) // 2
        return image.crop((left, top, left + side, top + side))
    left, top, right, bottom = box
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(image.width, right + pad)
    bottom = min(image.height, bottom + pad)
    side = max(right - left, bottom - top)
    center_x = (left + right) // 2
    center_y = (top + bottom) // 2
    half = side // 2
    left = max(0, center_x - half)
    top = max(0, center_y - half)
    right = min(image.width, left + side)
    bottom = min(image.height, top + side)
    left = max(0, right - side)
    top = max(0, bottom - side)
    return image.crop((left, top, right, bottom))


def _shapes_bounds(shapes) -> Tuple[np.ndarray, np.ndarray]:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    for item in shapes:
        sh = item.shape if hasattr(item, "shape") else item
        if sh is not None and not sh.IsNull():
            BRepBndLib.Add_s(sh, box)
    if box.IsVoid():
        return np.zeros(3), np.ones(3)
    xmin, ymin, zmin = box.GetXMin(), box.GetYMin(), box.GetZMin()
    xmax, ymax, zmax = box.GetXMax(), box.GetYMax(), box.GetZMax()
    return np.array([xmin, ymin, zmin], dtype=np.float64), np.array([xmax, ymax, zmax], dtype=np.float64)


def _all_shape_verts(shapes) -> np.ndarray:
    v_list = []
    for item in shapes:
        sh = item.shape if hasattr(item, "shape") else item
        if sh is None or sh.IsNull():
            continue
        if hasattr(sh, "verts") and len(sh.verts) > 0:
            v_list.append(sh.verts)
        else:
            # Native C++ OCCT (OCP) TopoDS_Shape vertex extraction
            try:
                from OCP.TopExp import TopExp_Explorer
                from OCP.TopAbs import TopAbs_VERTEX
                from OCP.BRep import BRep_Tool
                from OCP.TopoDS import TopoDS
                exp = TopExp_Explorer(sh, TopAbs_VERTEX)
                pts = []
                while exp.More():
                    vtx = TopoDS.Vertex(exp.Current())
                    pnt = BRep_Tool.Pnt_s(vtx)
                    pts.append([pnt.X(), pnt.Y(), pnt.Z()])
                    exp.Next()
                if pts:
                    v_list.append(np.array(pts, dtype=np.float64))
            except Exception:
                pass
    bmin, bmax = _shapes_bounds(shapes)
    corners = np.array([
        [bmin[0], bmin[1], bmin[2]],
        [bmax[0], bmin[1], bmin[2]],
        [bmin[0], bmax[1], bmin[2]],
        [bmax[0], bmax[1], bmin[2]],
        [bmin[0], bmin[1], bmax[2]],
        [bmax[0], bmin[1], bmax[2]],
        [bmin[0], bmax[1], bmax[2]],
        [bmax[0], bmax[1], bmax[2]],
    ], dtype=np.float64)
    v_list.append(corners)
    return np.vstack(v_list)


def _project_3d_points(
    display,
    pts_arr: np.ndarray,
    width: int,
    height: int,
    margin: float = 0.12,
) -> np.ndarray:
    """Projects an `(N, 3)` array of 3D world points into `(N, 2)` 2D viewport pixel coordinates.
    Works seamlessly on both `backend.Viewer3d` and native C++ `OCC.Display.OCCViewer.Viewer3d`.
    """
    if hasattr(display, "project_points"):
        proj_2d, _ = display.project_points(pts_arr, width=width, height=height, margin=margin)
        return proj_2d
    view = getattr(display, "View", None)
    if view is not None and hasattr(view, "Convert"):
        out = np.zeros((len(pts_arr), 2), dtype=np.float64)
        for i, pt in enumerate(pts_arr):
            try:
                res = view.Convert(float(pt[0]), float(pt[1]), float(pt[2]))
                if isinstance(res, (tuple, list)) and len(res) >= 2:
                    out[i, 0] = float(res[0])
                    out[i, 1] = float(res[1])
            except Exception:
                pass
        return out
    return np.zeros((len(pts_arr), 2), dtype=np.float64)


def build_3d_dimension_specs(
    shapes,
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    max_dims: int = 40,
) -> List[dict]:
    """生成轴测尺寸 `{label, p1, p2, ext_dir, style}`。

    只使用脚本真实注册的线性尺寸和真实参数（如 D），不再合成
    “总长/总高/总宽”包围盒尺寸；标签只显示参数名，不附带具体数值。
    """
    bmin, bmax = _shapes_bounds(shapes)
    span = np.maximum(bmax - bmin, 1e-3)
    dims: List[dict] = []
    used_labels = set()

    # 1. Explicit grips from s.setLinearDimension(name, pt1, pt2, ext_dir=..., style=...)
    if session is not None and getattr(session, "grips", None):
        for g in session.grips:
            name = _clean_dimension_label(g.get("name"))
            if not name or name in used_labels:
                continue
            p1 = np.array(g["pt1"], dtype=np.float64)
            p2 = np.array(g["pt2"], dtype=np.float64)
            if np.linalg.norm(p2 - p1) < 0.5:
                continue
            item = {
                "label": name,
                "p1": p1,
                "p2": p2,
                "kind": "linear",
            }
            if g.get("ext_dir") is not None:
                item["ext_dir"] = np.array(g["ext_dir"], dtype=np.float64)
            if g.get("style") is not None:
                item["style"] = str(g["style"])
            dims.append(item)
            used_labels.add(name)

    param_names = []
    if params_meta:
        for pm in params_meta:
            if isinstance(pm, dict) and pm.get("name"):
                param_names.append(str(pm["name"]))
            elif isinstance(pm, (list, tuple)) and len(pm) > 0:
                param_names.append(str(pm[0]))
            elif isinstance(pm, str) and pm.strip():
                param_names.append(pm.strip())
    if call_values:
        for k in call_values.keys():
            if k not in param_names:
                param_names.append(str(k))
    param_names = [p for p in param_names if p not in ("ID", "s", "kw")]

    # 2. If the script didn't explicitly register D, add pipe diameter D at port 0
    for d_name in ("D", "D_VESSEL", "D_CASE"):
        if d_name in param_names and d_name not in used_labels and len(dims) < max_dims:
            d_val = None
            if call_values and d_name in call_values:
                try:
                    d_val = float(call_values[d_name])
                except Exception:
                    d_val = None
            if d_val is None or d_val <= 1.0:
                d_val = float(min(span[0], span[1]) * 0.45)
            r_val = d_val * 0.5
            p0 = np.zeros(3, dtype=np.float64)
            if session is not None and getattr(session, "ports", None):
                p0 = np.array(session.ports[0]["point"], dtype=np.float64)
            # Measure D vertically across Z at port 0 (matching Plant 3D clamp/support diagrams)
            if span[2] >= d_val * 0.9 and bmin[2] <= p0[2] - r_val * 0.5 and bmax[2] >= p0[2] + r_val * 0.5:
                dims.append({
                    "label": d_name,
                    "p1": p0 + np.array([0.0, 0.0, -r_val]),
                    "p2": p0 + np.array([0.0, 0.0, +r_val]),
                    "kind": "diameter_z",
                })
            else:
                d0 = np.array(session.ports[0]["dir"], dtype=np.float64) if (session and getattr(session, "ports", None)) else np.array([0.0, 1.0, 0.0])
                axis = np.array([1.0, 0.0, 0.0]) if abs(d0[1]) > 0.6 else np.array([0.0, 1.0, 0.0])
                dims.append({
                    "label": d_name,
                    "p1": p0 - axis * r_val,
                    "p2": p0 + axis * r_val,
                    "kind": "diameter_xy",
                })
            used_labels.add(d_name)
            break

    return dims[:max_dims]


def _clean_dimension_label(value) -> str:
    """只保留参数名：移除“=数值”/“:数值”后缀和概括性包络标签。"""
    text = str(value or "").strip()
    if not text or text.startswith("#"):
        return ""
    for separator in ("=", ":", "："):
        if separator in text:
            text = text.split(separator, 1)[0].strip()
    text = re.sub(
        r"\s*[（(]\s*[-+]?\d+(?:\.\d+)?\s*(?:mm)?\s*[）)]\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    if text.startswith(("总长", "总高", "总宽")):
        return ""
    return text


def _choose_default_ext_dir(
    p1: np.ndarray,
    p2: np.ndarray,
    bmin: np.ndarray,
    bmax: np.ndarray,
) -> np.ndarray:
    """Chooses an authentic 3D isometric extension direction perpendicular to (p2 - p1)."""
    vec = p2 - p1
    vlen = float(np.linalg.norm(vec))
    if vlen < 1e-6:
        return np.array([0.0, -1.0, 0.0])
    m_dir = vec / vlen
    span = np.maximum(bmax - bmin, 1.0)
    center = 0.5 * (bmin + bmax)
    mid = 0.5 * (p1 + p2)

    # Case 1: Vertical measurement (along Z)
    if abs(m_dir[2]) > 0.75:
        if span[0] > 1.45 * span[1]:
            if mid[0] <= center[0] + 0.15 * span[0]:
                return np.array([-1.0, 0.0, 0.0])
            return np.array([1.0, 0.0, 0.0])
        if mid[1] <= center[1] + 0.15 * span[1]:
            return np.array([0.0, -1.0, 0.0])
        return np.array([0.0, 1.0, 0.0])

    # Case 2: Measurement along X
    if abs(m_dir[0]) > 0.75:
        if mid[2] >= center[2] + 0.1 * span[2]:
            return np.array([0.0, 0.0, 1.0])
        if mid[2] <= bmin[2] + 0.25 * span[2]:
            return np.array([0.0, -1.0, 0.0]) if span[2] > span[0] * 0.4 else np.array([0.0, 0.0, -1.0])
        return np.array([0.0, -1.0, 0.0])

    # Case 3: Measurement along Y
    if abs(m_dir[1]) > 0.75:
        if mid[2] >= center[2] + 0.15 * span[2]:
            return np.array([0.0, 0.0, 1.0])
        if mid[0] >= center[0]:
            return np.array([1.0, 0.0, 0.0])
        return np.array([-1.0, 0.0, 0.0])

    cand = np.cross(m_dir, np.array([0.0, 1.0, 0.0]))
    if np.linalg.norm(cand) < 1e-3:
        cand = np.cross(m_dir, np.array([0.0, 0.0, 1.0]))
    return cand / max(np.linalg.norm(cand), 1e-6)


def resolve_3d_dimension_geometry(
    shapes,
    dims: Sequence[dict],
) -> Tuple[List[dict], np.ndarray]:
    """Computes exact 3D witness lines `(p1 -> d1, p2 -> d2)` with automatic collinear chain
    grouping (e.g. `H` + `SH` + `OH`, or `b1` + `b2`) and baseline tier stacking (`D` -> `K` -> `H`).

    Returns `(resolved_dims, extra_framing_pts_3d)`.
    """
    if not dims:
        return [], np.zeros((0, 3), dtype=np.float64)

    verts = _all_shape_verts(shapes)
    bmin, bmax = _shapes_bounds(shapes)
    span = np.maximum(bmax - bmin, 10.0)
    char_size = float(np.max(span))

    work = []
    for idx, d in enumerate(dims):
        p1 = np.array(d["p1"], dtype=np.float64)
        p2 = np.array(d["p2"], dtype=np.float64)
        vec = p2 - p1
        seg_len = float(np.linalg.norm(vec))
        if seg_len < 0.5:
            continue
        m_dir = vec / seg_len
        if m_dir[2] < -0.5 or (abs(m_dir[2]) <= 0.5 and m_dir[0] < -0.5) or (abs(m_dir[2]) <= 0.5 and abs(m_dir[0]) <= 0.5 and m_dir[1] < -0.5):
            p1, p2 = p2, p1
            m_dir = -m_dir

        if "ext_dir" in d and d["ext_dir"] is not None:
            ext_dir = np.array(d["ext_dir"], dtype=np.float64)
            ext_dir = ext_dir - np.dot(ext_dir, m_dir) * m_dir
            n_ext = np.linalg.norm(ext_dir)
            ext_dir = ext_dir / n_ext if n_ext > 1e-6 else _choose_default_ext_dir(p1, p2, bmin, bmax)
        else:
            ext_dir = _choose_default_ext_dir(p1, p2, bmin, bmax)

        t1 = float(np.dot(p1, m_dir))
        t2 = float(np.dot(p2, m_dir))
        t_min, t_max = min(t1, t2), max(t1, t2)

        g_key = (
            int(round(m_dir[0] * 4)), int(round(m_dir[1] * 4)), int(round(m_dir[2] * 4)),
            int(round(ext_dir[0] * 4)), int(round(ext_dir[1] * 4)), int(round(ext_dir[2] * 4)),
        )
        work.append({
            "orig_idx": idx,
            "label": str(d["label"]),
            "p1": p1,
            "p2": p2,
            "m_dir": m_dir,
            "ext_dir": ext_dir,
            "t_min": t_min,
            "t_max": t_max,
            "span": t_max - t_min,
            "g_key": g_key,
            "style": d.get("style", "linear"),
        })

    groups: Dict[tuple, List[dict]] = {}
    for item in work:
        groups.setdefault(item["g_key"], []).append(item)

    resolved: List[dict] = []
    framing_pts: List[np.ndarray] = []

    for g_items in groups.values():
        g_sorted = sorted(g_items, key=lambda x: (x["span"], x["t_min"]))
        tiers: List[List[dict]] = []

        for item in g_sorted:
            placed_in_tier = False
            for tier_list in tiers:
                overlaps = False
                for existing in tier_list:
                    overlap_len = min(item["t_max"], existing["t_max"]) - max(item["t_min"], existing["t_min"])
                    if overlap_len > 1.5:
                        overlaps = True
                        break
                if not overlaps:
                    tier_list.append(item)
                    placed_in_tier = True
                    break
            if not placed_in_tier:
                tiers.append([item])

        if len(tiers) >= 2:
            outer_tier = tiers[-1]
            changed = True
            while changed:
                changed = False
                for prev_tier in tiers[:-1]:
                    for cand in sorted(list(prev_tier), key=lambda c: c["t_min"]):
                        if all(min(cand["t_max"], x["t_max"]) - max(cand["t_min"], x["t_min"]) <= 1.5 for x in outer_tier):
                            adj_tol = max(25.0, 0.04 * char_size)
                            if any(abs(cand["t_min"] - x["t_max"]) <= adj_tol or abs(cand["t_max"] - x["t_min"]) <= adj_tol for x in outer_tier):
                                prev_tier.remove(cand)
                                outer_tier.append(cand)
                                changed = True
            tiers = [t for t in tiers if len(t) > 0]

        m_dir = g_sorted[0]["m_dir"]
        ext_dir = g_sorted[0]["ext_dir"]
        v_m = verts @ m_dir
        v_ext = verts @ ext_dir

        # 按当前延伸方向的局部跨度计算紧致基准，避免细长设备（如塔器/立式容器）
        # 用最大边长 char_size 把侧向标注线推到离筒体很远的位置。
        ext_span = float(np.dot(span, np.abs(ext_dir)))
        compact_ref = min(char_size, max(ext_span * 1.35, 0.40 * char_size))
        base_clear = max(12.0, 0.085 * compact_ref)
        tier_step = max(16.0, 0.095 * compact_ref)

        # 标准等轴测视图 (+1, -1, +1) 的 2D 屏幕基向量，用于防止尺寸线在屏幕投影中穿过圆柱/凸耳轮廓
        _right_iso = np.array([1.0, 1.0, 0.0], dtype=np.float64) / math.sqrt(2.0)
        _up_iso = np.array([-1.0, 1.0, 2.0], dtype=np.float64) / math.sqrt(6.0)
        _m2d = np.array([float(np.dot(m_dir, _right_iso)), float(np.dot(m_dir, _up_iso))], dtype=np.float64)
        _e2d = np.array([float(np.dot(ext_dir, _right_iso)), float(np.dot(ext_dir, _up_iso))], dtype=np.float64)
        _m2d_norm = float(np.linalg.norm(_m2d))
        _m3d_iso = None
        _n3d_iso = None
        _ext_on_n3d = 0.0
        if _m2d_norm > 0.15:
            _m2d_u = _m2d / _m2d_norm
            _m3d_iso = _m2d_u[0] * _right_iso + _m2d_u[1] * _up_iso
            _n2d = _e2d - float(np.dot(_e2d, _m2d_u)) * _m2d_u
            _n2d_norm = float(np.linalg.norm(_n2d))
            if _n2d_norm > 0.2:
                _n2d_u = _n2d / _n2d_norm
                _n3d_iso = _n2d_u[0] * _right_iso + _n2d_u[1] * _up_iso
                _ext_on_n3d = float(np.dot(ext_dir, _n3d_iso))

        prev_target_proj = -1e18

        for tier_idx, tier_list in enumerate(tiers):
            t_low = min(x["t_min"] for x in tier_list) - 5.0
            t_high = max(x["t_max"] for x in tier_list) + 5.0
            mask = (v_m >= t_low) & (v_m <= t_high)
            part_ext_max = float(np.max(v_ext[mask])) if np.any(mask) else float(np.max(v_ext))
            anchor_ext_max = max(max(float(np.dot(x["p1"], ext_dir)), float(np.dot(x["p2"], ext_dir))) for x in tier_list)

            if all(x["style"] == "leader_ext" for x in tier_list):
                target_proj = max(anchor_ext_max, part_ext_max) + max(14.0, 0.095 * compact_ref)
            else:
                # 始终将尺寸线推到实体 3D 与等轴测 2D 投影外轮廓之外，同时限制最大外推距离防止标注飞远
                base_ref = max(anchor_ext_max, part_ext_max)
                target_proj = max(base_ref + base_clear + tier_idx * tier_step, prev_target_proj + tier_step)
                max_target_proj = target_proj + max(40.0, 0.75 * compact_ref)
                if _n3d_iso is not None and _m3d_iso is not None and _ext_on_n3d > 0.45:
                    v_n = verts @ _n3d_iso
                    v_m2 = verts @ _m3d_iso
                    tier_m2 = [float(np.dot(pt, _m3d_iso)) for x_item in tier_list for pt in (x_item["p1"], x_item["p2"])]
                    m2_pad = max(8.0, 0.03 * compact_ref)
                    mask_2d = (v_m2 >= min(tier_m2) - m2_pad) & (v_m2 <= max(tier_m2) + m2_pad)
                    if np.any(mask_2d):
                        part_2d_max = float(np.max(v_n[mask_2d]))
                    elif np.any(mask):
                        part_2d_max = float(np.max(v_n[mask]))
                    else:
                        part_2d_max = float(np.max(v_n))
                    clear_2d = max(10.0, 0.045 * compact_ref) + tier_idx * (0.055 * compact_ref)
                    for x_item in tier_list:
                        for pt in (x_item["p1"], x_item["p2"]):
                            need_proj = float(np.dot(pt, ext_dir)) + (
                                part_2d_max + clear_2d - float(np.dot(pt, _n3d_iso))
                            ) / _ext_on_n3d
                            if need_proj > target_proj:
                                target_proj = min(need_proj, max_target_proj)
                prev_target_proj = target_proj

            tier_sorted = sorted(tier_list, key=lambda item: item["t_min"])
            for s_idx, x in enumerate(tier_sorted):
                p1, p2 = x["p1"], x["p2"]
                eff_proj = target_proj
                if s_idx > 0 and x["span"] < 0.14 * char_size:
                    prev_x = tier_sorted[s_idx - 1]
                    if prev_x["span"] < 0.14 * char_size and abs(x["t_min"] - prev_x["t_max"]) < 5.0:
                        eff_proj = anchor_ext_max + 0.56 * (target_proj - anchor_ext_max)
                d1 = p1 + ext_dir * (eff_proj - float(np.dot(p1, ext_dir)))
                d2 = p2 + ext_dir * (eff_proj - float(np.dot(p2, ext_dir)))
                w1_end = p1 + ext_dir * (target_proj - float(np.dot(p1, ext_dir)))
                w2_end = p2 + ext_dir * (target_proj - float(np.dot(p2, ext_dir)))
                x_res = dict(x)
                x_res["d1"] = d1
                x_res["d2"] = d2
                x_res["w1_end"] = w1_end
                x_res["w2_end"] = w2_end
                x_res["tier_idx"] = tier_idx
                resolved.append(x_res)
                pad_ext = d1 + ext_dir * (0.055 * compact_ref)
                pad_ext2 = d2 + ext_dir * (0.055 * compact_ref)
                framing_pts.extend([p1, p2, d1, d2, pad_ext, pad_ext2])
                if x["style"] == "leader_ext":
                    framing_pts.append(d2 + ext_dir * (0.11 * compact_ref))

    resolved.sort(key=lambda x: x["orig_idx"])
    framing_arr = np.array(framing_pts, dtype=np.float64) if framing_pts else np.zeros((0, 3), dtype=np.float64)
    return resolved, framing_arr


def _draw_architectural_tick(
    draw: ImageDraw.ImageDraw,
    pt: Tuple[float, float],
    tick_len: float = 16.0,
    line_width: int = 2,
    color=(30, 41, 59),
) -> None:
    """绘制标准 CAD 工程 45° 尺寸界线斜短划线 (Architectural Tick)，彻底消除箭头反向歧义。"""
    x, y = pt
    half = tick_len * 0.5 * 0.7071
    p_start = (x - half, y + half)
    p_end = (x + half, y - half)
    draw.line([p_start, p_end], fill=color, width=line_width)


def _draw_hollow_cad_arrow(
    draw: ImageDraw.ImageDraw,
    tip: Tuple[float, float],
    direction: Tuple[float, float],
    length: float = 12.5,
    half_width: float = 3.2,
    line_width: int = 2,
) -> None:
    """兼容包装：直接绘制 45° 工程斜短划线。"""
    _draw_architectural_tick(draw, tip, tick_len=max(14.0, length), line_width=line_width)


def _draw_rotated_cad_text(
    base_img: Image.Image,
    text: str,
    center_xy: Tuple[float, float],
    angle_deg: float,
    font_size: int = 22,
) -> None:
    """Draws crisp anti-aliased bold black CAD text rotated to align with `angle_deg`."""
    while angle_deg <= -89.0:
        angle_deg += 180.0
    while angle_deg > 90.0:
        angle_deg -= 180.0

    # Render at 2x supersampling for crisp rotated glyph edges
    ss = 2
    font = _load_font(font_size * ss, bold=True)
    dummy = ImageDraw.Draw(base_img)
    bbox = dummy.textbbox((0, 0), text, font=font)
    tw = max(4, bbox[2] - bbox[0])
    th = max(4, bbox[3] - bbox[1])
    pad = 14 * ss
    cw, ch = tw + 2 * pad, th + 2 * pad

    txt_layer = Image.new("RGBA", (cw, ch), (255, 255, 255, 0))
    tdraw = ImageDraw.Draw(txt_layer)
    tx = pad - bbox[0]
    ty = pad - bbox[1]

    # Draw bold stroke (with slight 1px reinforcement at 2x supersampling for extra clarity)
    tdraw.text((tx, ty), text, font=font, fill=(0, 0, 0, 255))
    tdraw.text((tx + 1, ty), text, font=font, fill=(0, 0, 0, 255))

    rot_layer = txt_layer.rotate(-angle_deg, resample=Image.BICUBIC, expand=True)
    rw, rh = max(2, rot_layer.width // ss), max(2, rot_layer.height // ss)
    rot_small = rot_layer.resize((rw, rh), resample=Image.LANCZOS)

    px = int(round(center_xy[0] - rw * 0.5))
    py = int(round(center_xy[1] - rh * 0.5))
    base_img.paste(rot_small, (px, py), rot_small)


def _rotated_text_extent(text: str, font_size: int, angle_deg: float) -> Tuple[float, float]:
    """Returns the final rotated label AABB size used by `_draw_rotated_cad_text`."""
    font = _load_font(font_size, bold=True)
    probe = Image.new("L", (1, 1))
    bbox = ImageDraw.Draw(probe).textbbox((0, 0), text, font=font)
    tw = max(4.0, float(bbox[2] - bbox[0]))
    th = max(4.0, float(bbox[3] - bbox[1]))
    w = tw + 28.0
    h = th + 28.0
    rad = math.radians(angle_deg)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    return w * c + h * s, w * s + h * c


def _label_rect(center, width: float, height: float, pad: float = 4.0):
    return (
        float(center[0] - width * 0.5 - pad),
        float(center[1] - height * 0.5 - pad),
        float(center[0] + width * 0.5 + pad),
        float(center[1] + height * 0.5 + pad),
    )


def _rect_overlap(a, b) -> float:
    dx = min(a[2], b[2]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[1], b[1])
    if dx <= 0.0 or dy <= 0.0:
        return 0.0
    return dx * dy


def _place_label(item: dict, placed_rects: Sequence[tuple], width: int, height: int):
    """Greedy 2D label placement: keep the preferred spot unless it overlaps another label."""
    base = item["base_center"]
    off = item["offset_dir"]
    along = item["line_dir"]
    label_w = item["label_w"]
    label_h = item["label_h"]
    line_avail = item["line_avail"]

    candidates = [base]
    for frac in (0.22, -0.22, 0.42, -0.42, 0.62, -0.62):
        if line_avail > 8.0:
            candidates.append(base + along * (frac * line_avail))
    for step in (1.15, -1.15, 2.25, -2.25, 3.35, -3.35, 4.45, -4.45):
        shifted = base + off * (step * label_h)
        candidates.append(shifted)
        for frac in (0.28, -0.28, 0.52, -0.52):
            if line_avail > 8.0:
                candidates.append(shifted + along * (frac * line_avail))

    margin = 3.0
    best_center = None
    best_rect = None
    best_overlap = None
    for center in candidates:
        rect = _label_rect(center, label_w, label_h)
        if rect[0] < margin or rect[1] < margin or rect[2] > width - margin or rect[3] > height - margin:
            continue
        overlap = sum(_rect_overlap(rect, other) for other in placed_rects)
        if overlap <= 0.0:
            return center, rect
        if best_overlap is None or overlap < best_overlap:
            best_center, best_rect, best_overlap = center, rect, overlap
    if best_center is not None:
        return best_center, best_rect
    return base, _label_rect(base, label_w, label_h)


def annotate_isometric_dimensions(
    image: Image.Image,
    display,
    resolved_dims: Sequence[dict],
    session=None,
    margin: float = 0.12,
    font_scale: float = 1.0,
) -> Image.Image:
    """Overlays plain dimension lines (no slanted witness/leader lines or ticks),
    origin marker and rotated parameter labels. Labels are placed greedily in 2D
    so parallel or crossing dimensions never cover each other.
    """
    out = image.copy().convert("RGB")
    W, H = out.size
    draw = ImageDraw.Draw(out)

    scale_ui = max(0.75, min(1.8, min(W, H) / 560.0))
    font_size = max(17, int(round(20.5 * scale_ui * font_scale)))
    line_w = max(1, int(round(1.5 * scale_ui)))
    arrow_len = max(9.0, 12.8 * scale_ui)
    arrow_hw = max(2.4, 3.2 * scale_ui)
    gap_px = 2.8 * scale_ui
    overshoot_px = 7.5 * scale_ui

    # Origin / pipe-center marker.
    origin_pt = np.array([[0.0, 0.0, 0.0]], dtype=np.float64)
    if session is not None and getattr(session, "ports", None):
        origin_pt = np.array([session.ports[0]["point"]], dtype=np.float64)
    orig_2d = _project_3d_points(display, origin_pt, width=W, height=H, margin=margin)
    ox, oy = float(orig_2d[0, 0]), float(orig_2d[0, 1])
    sq = max(2.8, 3.6 * scale_ui)
    if 0 <= ox < W and 0 <= oy < H:
        draw.rectangle([ox - sq, oy - sq, ox + sq, oy + sq], fill=(255, 255, 255), outline=(0, 0, 0), width=line_w)

    if not resolved_dims:
        return out

    pts_3d = []
    for d in resolved_dims:
        pts_3d.extend([d["p1"], d["p2"], d["d1"], d["d2"]])
    proj_2d = _project_3d_points(display, np.array(pts_3d, dtype=np.float64), width=W, height=H, margin=margin)

    label_items: List[dict] = []
    wide_threshold = 42.0 * scale_ui

    for idx, d in enumerate(resolved_dims):
        p1 = proj_2d[4 * idx + 0]
        p2 = proj_2d[4 * idx + 1]
        d1 = proj_2d[4 * idx + 2]
        d2 = proj_2d[4 * idx + 3]

        dim_vec = d2 - d1
        seg_len = float(np.linalg.norm(dim_vec))
        u_dir = dim_vec / seg_len if seg_len > 1e-6 else np.array([1.0, 0.0])
        dim_angle_deg = math.degrees(math.atan2(float(u_dir[1]), float(u_dir[0])))

        ew1 = d1 - p1
        ew2 = d2 - p2
        el1 = float(np.linalg.norm(ew1))
        el2 = float(np.linalg.norm(ew2))
        ext_u = (ew1 / el1) if el1 > 1e-3 else ((ew2 / el2) if el2 > 1e-3 else np.array([-u_dir[1], u_dir[0]]))
        ext_angle_deg = math.degrees(math.atan2(float(ext_u[1]), float(ext_u[0])))

        label = str(d["label"])
        style = d.get("style", "linear")
        lbl_font_size = font_size
        if len(label) > 4:
            lbl_font_size = max(13, int(round(font_size * (4.0 / len(label)) ** 0.45)))

        # Very short dimensions get a readable label beside the midpoint.
        if seg_len < 2.5:
            mid = 0.5 * (p1 + p2)
            n_perp = np.array([-u_dir[1], u_dir[0]])
            if np.dot(n_perp, -ext_u) < 0:
                n_perp = -n_perp
            label_w, label_h = _rotated_text_extent(label, lbl_font_size, dim_angle_deg)
            base_center = mid + n_perp * (16.0 * scale_ui)
            label_items.append({
                "label": label, "font_size": lbl_font_size, "text_angle": dim_angle_deg,
                "base_center": base_center, "offset_dir": n_perp, "line_dir": u_dir,
                "line_avail": 0.0, "label_w": label_w, "label_h": label_h,
            })
            continue

        mid = 0.5 * (d1 + d2)

        # Plain dimension line (no arrowheads/ticks) plus the label position.
        if seg_len >= wide_threshold and style != "leader_ext":
            draw.line([(float(d1[0]), float(d1[1])), (float(d2[0]), float(d2[1]))],
                      fill=(0, 0, 0), width=line_w)
            n_perp = np.array([-u_dir[1], u_dir[0]])
            if np.dot(n_perp, -ext_u) < 0:
                n_perp = -n_perp
            base_center = mid + n_perp * (11.0 * scale_ui)
            text_angle = dim_angle_deg
            offset_dir = n_perp
            line_dir = u_dir
        else:
            draw.line([(float(d1[0]), float(d1[1])), (float(d2[0]), float(d2[1]))],
                      fill=(0, 0, 0), width=line_w)

            if style == "leader_ext":
                w_perp = np.array([-ext_u[1], ext_u[0]])
                if w_perp[1] > 0:
                    w_perp = -w_perp
                base_center = (d2 + ext_u * ((len(label) * 6.5 * font_scale + 12.0) * scale_ui)
                               + w_perp * (12.5 * scale_ui * font_scale))
                text_angle = ext_angle_deg
                offset_dir = w_perp
                line_dir = ext_u
            elif style == "tail_text":
                n_perp = np.array([-u_dir[1], u_dir[0]])
                if n_perp[1] > 0:
                    n_perp = -n_perp
                base_center = (d2 + u_dir * (arrow_len + (len(label) * 6.5 * font_scale + 8.0) * scale_ui)
                               + n_perp * (12.5 * scale_ui * font_scale))
                text_angle = dim_angle_deg
                offset_dir = n_perp
                line_dir = u_dir
            else:
                base_center = mid - ext_u * (15.5 * scale_ui * font_scale)
                text_angle = dim_angle_deg
                offset_dir = -ext_u
                line_dir = u_dir

        label_w, label_h = _rotated_text_extent(label, lbl_font_size, text_angle)
        label_items.append({
            "label": label, "font_size": lbl_font_size, "text_angle": text_angle,
            "base_center": base_center, "offset_dir": offset_dir, "line_dir": line_dir,
            "line_avail": max(0.0, seg_len - label_w - 2.0 * arrow_len),
            "label_w": label_w, "label_h": label_h,
        })

    # Resolve label positions before drawing text, so labels never cover each other.
    placed_rects: List[tuple] = []
    for item in label_items:
        center, rect = _place_label(item, placed_rects, W, H)
        item["center"] = center
        placed_rects.append(rect)

    for item in label_items:
        center = item["center"]
        _draw_rotated_cad_text(out, item["label"], (float(center[0]), float(center[1])),
                               item["text_angle"], font_size=item["font_size"])

    return out


def render_exact_hlr_family_pngs(
    shapes,
    size_paths: Dict[int, str],
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    render_size: int = 1200,
    clean_path: Optional[str] = None,
) -> bool:
    """使用 OpenCASCADE 高阶精确分析模式 HLRBRep_Algo 生成大图超清消隐线工程图：
    - 精确模式：提取全部可见边 (棱线、相切边界) 与外轮廓素线 (OutLineVCompound)（需要所有的线）
    - 严格消除隐藏不可见线段（看不到的不要）
    - 纯白 CAD 背景 + 高对比度深色专业工程线条
    - 正轴测标注真实尺寸，空心尖锐三角箭头与粗体带保护晕轮标注文字
    - 1200x1200 大分辨率输出，呈现极致清晰度
    """
    valid_shapes = []
    for s in shapes:
        sh = s.shape if hasattr(s, "shape") else s
        if sh is not None and not (hasattr(sh, "IsNull") and sh.IsNull()):
            valid_shapes.append(sh)
    if not valid_shapes:
        return False

    try:
        from OCP.HLRAlgo import HLRAlgo_Projector
        from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
        from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Pnt2d
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopoDS import TopoDS
        from OCP.BRepAdaptor import BRepAdaptor_Curve
    except Exception:
        return False

    try:
        # 标准东南等轴测视角：视线沿 (1, -1, 1) 射向原点
        view_dir = gp_Dir(1.0, -1.0, 1.0)
        x_dir = gp_Dir(1.0, 1.0, 0.0)
        ax2 = gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), view_dir, x_dir)
        proj = HLRAlgo_Projector(ax2)

        from ..core.backend import _unify_shape_for_render
        hlr = HLRBRep_Algo()
        for sh in valid_shapes:
            hlr.Add(_unify_shape_for_render(sh))
        hlr.Projector(proj)
        hlr.Update()
        hlr.Hide()

        to_shape = HLRBRep_HLRToShape(hlr)
        visible_compounds = [
            to_shape.VCompound(),
            to_shape.OutLineVCompound(),
            to_shape.Rg1LineVCompound()
        ]

        model_curves = []
        for comp in visible_compounds:
            if comp and not comp.IsNull():
                exp = TopExp_Explorer(comp, TopAbs_EDGE)
                while exp.More():
                    e = TopoDS.Edge(exp.Current())
                    adaptor = BRepAdaptor_Curve(e)
                    t0, t1 = adaptor.FirstParameter(), adaptor.LastParameter()
                    steps = 32
                    pts = []
                    for i in range(steps + 1):
                        t = t0 + (t1 - t0) * (i / float(steps))
                        p = adaptor.Value(t)
                        pts.append((p.X(), p.Y()))
                    if len(pts) >= 2:
                        model_curves.append(pts)
                    exp.Next()

        if not model_curves:
            return False

        # 提取 3D 尺寸标注并投影到二维平面
        raw_dims = build_3d_dimension_specs(
            valid_shapes,
            session=session,
            params_meta=params_meta,
            call_values=call_values,
            max_dims=40,
        )
        resolved_dims, _ = resolve_3d_dimension_geometry(valid_shapes, raw_dims)

        proj_dims = []
        for d in resolved_dims:
            p2d1, p2d2, d2d1, d2d2 = gp_Pnt2d(), gp_Pnt2d(), gp_Pnt2d(), gp_Pnt2d()
            proj.Project(gp_Pnt(float(d['p1'][0]), float(d['p1'][1]), float(d['p1'][2])), p2d1)
            proj.Project(gp_Pnt(float(d['p2'][0]), float(d['p2'][1]), float(d['p2'][2])), p2d2)
            proj.Project(gp_Pnt(float(d['d1'][0]), float(d['d1'][1]), float(d['d1'][2])), d2d1)
            proj.Project(gp_Pnt(float(d['d2'][0]), float(d['d2'][1]), float(d['d2'][2])), d2d2)
            proj_dims.append({
                'label': str(d['label']),
                'p1': (p2d1.X(), p2d1.Y()),
                'p2': (p2d2.X(), p2d2.Y()),
                'd1': (d2d1.X(), d2d1.Y()),
                'd2': (d2d2.X(), d2d2.Y()),
                'style': d.get('style', 'linear'),
            })

        # 计算纯外形图模型包络
        m_xs = [p[0] for l in model_curves for p in l]
        m_ys = [p[1] for l in model_curves for p in l]
        m_min_x, m_max_x = min(m_xs), max(m_xs)
        m_min_y, m_max_y = min(m_ys), max(m_ys)

        pad_clean = 90
        m_dx = max(1e-4, m_max_x - m_min_x)
        m_dy = max(1e-4, m_max_y - m_min_y)
        scale_clean = min((render_size - pad_clean * 2) / m_dx, (render_size - pad_clean * 2) / m_dy)
        cx_clean = (m_min_x + m_max_x) * 0.5
        cy_clean = (m_min_y + m_max_y) * 0.5

        def to_px_clean(x, y):
            return (render_size * 0.5 + (x - cx_clean) * scale_clean, render_size * 0.5 - (y - cy_clean) * scale_clean)

        # 1. 绘制高清 3D 外形精确 HLR 消隐线图 (无标注)
        clean_img = Image.new("RGB", (render_size, render_size), (255, 255, 255))
        draw_clean = ImageDraw.Draw(clean_img)
        for l in model_curves:
            px_pts = [to_px_clean(x, y) for x, y in l]
            for i in range(len(px_pts) - 1):
                draw_clean.line([px_pts[i], px_pts[i+1]], fill=(15, 23, 42), width=3)

        # 计算带标注图总包络
        all_xs = list(m_xs)
        all_ys = list(m_ys)
        for pd in proj_dims:
            for pt in [pd['p1'], pd['p2'], pd['d1'], pd['d2']]:
                all_xs.append(pt[0])
                all_ys.append(pt[1])

        a_min_x, a_max_x = min(all_xs), max(all_xs)
        a_min_y, a_max_y = min(all_ys), max(all_ys)
        pad_annot = 110
        a_dx = max(1e-4, a_max_x - a_min_x)
        a_dy = max(1e-4, a_max_y - a_min_y)
        scale_annot = min((render_size - pad_annot * 2) / a_dx, (render_size - pad_annot * 2) / a_dy)
        cx_annot = (a_min_x + a_max_x) * 0.5
        cy_annot = (a_min_y + a_max_y) * 0.5

        def to_px_annot(x, y):
            return (render_size * 0.5 + (x - cx_annot) * scale_annot, render_size * 0.5 - (y - cy_annot) * scale_annot)

        # 2. 绘制高清外形 + 轴测尺寸标注图
        annotated_img = Image.new("RGB", (render_size, render_size), (255, 255, 255))
        draw_annot = ImageDraw.Draw(annotated_img)

        # 绘制实体全部可见线条
        for l in model_curves:
            px_pts = [to_px_annot(x, y) for x, y in l]
            for i in range(len(px_pts) - 1):
                draw_annot.line([px_pts[i], px_pts[i+1]], fill=(15, 23, 42), width=3)

        # 绘制原点标记 □
        p2d_orig = gp_Pnt2d()
        orig_3d = (0.0, 0.0, 0.0)
        if session is not None and getattr(session, "ports", None):
            orig_3d = tuple(session.ports[0]["point"])
        proj.Project(gp_Pnt(float(orig_3d[0]), float(orig_3d[1]), float(orig_3d[2])), p2d_orig)
        ox, oy = to_px_annot(p2d_orig.X(), p2d_orig.Y())
        sq = 7.0
        if 0 <= ox < render_size and 0 <= oy < render_size:
            draw_annot.rectangle([ox - sq, oy - sq, ox + sq, oy + sq], fill=(255, 255, 255), outline=(15, 23, 42), width=2)

        # 绘制标注引线、尺寸线、箭头与文字
        line_w = 2
        arrow_len = 22.0
        arrow_hw = 6.0
        gap_px = 6.0
        overshoot_px = 16.0

        for pd in proj_dims:
            p1 = to_px_annot(*pd['p1'])
            p2 = to_px_annot(*pd['p2'])
            d1 = to_px_annot(*pd['d1'])
            d2 = to_px_annot(*pd['d2'])

            v_dim = np.array(d2) - np.array(d1)
            seg_len = float(np.linalg.norm(v_dim))
            if seg_len < 5.0:
                continue
            u_dir = v_dim / seg_len
            dim_angle = math.degrees(math.atan2(float(u_dir[1]), float(u_dir[0])))

            # 延伸引线 (带起点空隙与端部伸出)
            for p_src, d_dst in [(p1, d1), (p2, d2)]:
                v_ext = np.array(d_dst) - np.array(p_src)
                e_len = float(np.linalg.norm(v_ext))
                if e_len > gap_px + 2.0:
                    u_ext = v_ext / e_len
                    w_start = tuple(np.array(p_src) + u_ext * gap_px)
                    w_end = tuple(np.array(d_dst) + u_ext * overshoot_px)
                    draw_annot.line([w_start, w_end], fill=(30, 41, 59), width=line_w)

            draw_annot.line([d1, d2], fill=(30, 41, 59), width=line_w)
            _draw_architectural_tick(draw_annot, d1, tick_len=18.0, line_width=line_w)
            _draw_architectural_tick(draw_annot, d2, tick_len=18.0, line_width=line_w)

            label = str(pd['label'])
            mid_pt = tuple((np.array(d1) + np.array(d2)) * 0.5)
            font_size = 32 if len(label) <= 3 else (26 if len(label) <= 6 else 22)
            _draw_rotated_cad_text(annotated_img, label, mid_pt, dim_angle, font_size=font_size)

        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        for size, path in size_paths.items():
            folder = os.path.dirname(path)
            if folder and not os.path.isdir(folder):
                os.makedirs(folder, exist_ok=True)
            sz = int(size)
            if sz >= 600:
                # 标注大图直接保存 1200x1200 极致清晰度
                annotated_img.save(path, "PNG")
            elif sz >= 200:
                annotated_img.resize((sz, sz), resample).save(path, "PNG")
            # 32/64 由 grab_family_pngs 用视口着色带边渲染图填充，这里跳过
        if clean_path:
            folder = os.path.dirname(clean_path)
            if folder and not os.path.isdir(folder):
                os.makedirs(folder, exist_ok=True)
            clean_img.save(clean_path, "PNG")
        return True
    except Exception as exc:
        print("[HLR] 精确消隐线生成异常，回退至视口渲染:", exc)
        return False


def _fmt_dim_value(value) -> str:
    """数值格式化：最多两位小数并去掉多余的 0；非数值原样返回。"""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = ("%.2f" % num).rstrip("0").rstrip(".")
    return text or "0"


def _collect_param_rows(params_meta, call_values) -> List[dict]:
    """把脚本 @param 元数据与当前取值合并成参数明细行 {name, desc, value, type}。"""
    rows: List[dict] = []
    seen = set()
    skip = ("ID", "s", "kw")
    for pm in params_meta or []:
        name, desc, default, ptype = "", "", None, ""
        if isinstance(pm, dict):
            name = str(pm.get("name") or "")
            desc = str(pm.get("tooltip_short") or pm.get("tooltip_long") or "")
            default = pm.get("default")
            ptype = str(pm.get("type") or "")
        elif isinstance(pm, (list, tuple)) and pm:
            name = str(pm[0])
            ptype = str(pm[1]) if len(pm) > 1 else ""
        elif isinstance(pm, str):
            name = pm.strip()
        if not name or name in skip or name in seen:
            continue
        value = (call_values or {}).get(name, default)
        rows.append({"name": name, "desc": desc, "value": value, "type": ptype})
        seen.add(name)
    for key, value in (call_values or {}).items():
        key = str(key)
        if key in seen or key in skip:
            continue
        rows.append({"name": key, "desc": "", "value": value, "type": ""})
        seen.add(key)
    return rows


def _auto_param_dimensions(shapes, rows: Sequence[dict], existing: Sequence[dict], max_extra: int = 10) -> List[dict]:
    """为脚本没有注册 setLinearDimension 的长度参数补充标注。

    只在参数值与实体包围盒某个轴向跨度精确吻合时才生成（该参数确实决定了这一向尺寸），
    绝不合成与参数无关的“总长/总高”假尺寸。
    """
    bmin, bmax = _shapes_bounds(shapes)
    span = bmax - bmin
    used = {str(d.get("label")) for d in existing}
    covered = []
    for d in existing:
        vec = np.array(d["p2"], dtype=np.float64) - np.array(d["p1"], dtype=np.float64)
        length = float(np.linalg.norm(vec))
        if length > 1e-6:
            covered.append((int(np.argmax(np.abs(vec))), length))

    extra: List[dict] = []
    taken_axes = set()
    for row in rows:
        if len(extra) >= max_extra:
            break
        name = row["name"]
        if name in used or str(row.get("type") or "").upper() not in ("", "LENGTH"):
            continue
        try:
            val = float(row["value"])
        except (TypeError, ValueError):
            continue
        if val < 1.0:
            continue
        tol = max(0.3, 0.004 * val)
        hit = None
        for axis in (2, 0, 1):
            if axis not in taken_axes and abs(float(span[axis]) - val) <= tol:
                hit = axis
                break
        if hit is None:
            continue
        if any(ax == hit and abs(ln - val) <= tol for ax, ln in covered):
            continue
        p1 = np.array(bmin, dtype=np.float64)
        p2 = np.array(bmin, dtype=np.float64)
        p2[hit] += float(span[hit])
        extra.append({"label": name, "p1": p1, "p2": p2, "kind": "linear"})
        taken_axes.add(hit)
        used.add(name)
    return extra


def _fit_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: float) -> str:
    """按像素宽度截断文本并补省略号。"""
    if draw.textlength(text, font=font) <= max_w:
        return text
    while text and draw.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text + "…"


def _draw_param_table(
    width: int,
    rows: Sequence[dict],
    annotated: set,
    title: str,
    unit: str = "mm",
) -> Image.Image:
    """绘制参数明细表（名称 / 说明 / 数值 / 是否已在图中标注），超过 8 行自动分两栏。"""
    row_h = 46
    head_h = 56
    col_head_h = 40
    ncols = 1 if len(rows) <= 8 else 2
    per_col = int(math.ceil(len(rows) / float(ncols))) if rows else 0
    height = head_h + col_head_h + per_col * row_h + 24
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width, head_h], fill=(30, 41, 59))
    draw.text((24, head_h // 2), title, font=_load_font(26, bold=True), fill=(255, 255, 255), anchor="lm")

    f_head = _load_font(22, bold=True)
    f_name = _load_font(24, bold=True)
    f_desc = _load_font(22, bold=False)
    col_w = width // ncols
    name_w = int(col_w * (0.27 if ncols == 2 else 0.20))
    val_w = int(col_w * (0.20 if ncols == 2 else 0.18))
    mark_w = int(col_w * (0.15 if ncols == 2 else 0.12))
    desc_w = col_w - name_w - val_w - mark_w - 16

    for ci in range(ncols):
        x0 = ci * col_w
        y0 = head_h
        draw.rectangle([x0, y0, x0 + col_w, y0 + col_head_h], fill=(226, 232, 240))
        draw.text((x0 + 18, y0 + col_head_h // 2), "参数", font=f_head, fill=(15, 23, 42), anchor="lm")
        draw.text((x0 + name_w + 18, y0 + col_head_h // 2), "说明", font=f_head, fill=(15, 23, 42), anchor="lm")
        draw.text((x0 + name_w + desc_w + 18, y0 + col_head_h // 2), "数值", font=f_head, fill=(15, 23, 42), anchor="lm")
        draw.text((x0 + col_w - mark_w + 8, y0 + col_head_h // 2), "图中标注", font=f_head, fill=(15, 23, 42), anchor="lm")
        if ci > 0:
            draw.line([(x0, head_h), (x0, height - 12)], fill=(203, 213, 225), width=2)

    for idx, row in enumerate(rows):
        ci, ri = divmod(idx, per_col) if per_col else (0, 0)
        x0 = ci * col_w
        y0 = head_h + col_head_h + ri * row_h
        if ri % 2 == 1:
            draw.rectangle([x0 + 2, y0, x0 + col_w - 2, y0 + row_h], fill=(241, 245, 249))
        cy = y0 + row_h // 2
        ptype = str(row.get("type") or "").upper()
        try:
            float(row["value"])
            numeric = True
        except (TypeError, ValueError):
            numeric = False
        val_text = _fmt_dim_value(row["value"])
        if numeric and ptype in ("", "LENGTH"):
            val_text += " " + unit
        elif numeric and ptype == "ANGLE":
            val_text += " °"
        name = row["name"]
        draw.text((x0 + 18, cy), _fit_text(draw, name, f_name, name_w - 24), font=f_name, fill=(15, 23, 42), anchor="lm")
        draw.text((x0 + name_w + 18, cy), _fit_text(draw, row.get("desc") or "—", f_desc, desc_w - 24),
                  font=f_desc, fill=(71, 85, 105), anchor="lm")
        draw.text((x0 + name_w + desc_w + 18, cy), _fit_text(draw, val_text, f_name, val_w - 20),
                  font=f_name, fill=(3, 105, 161), anchor="lm")
        marked = name in annotated
        draw.text((x0 + col_w - mark_w + 8, cy), "已标注" if marked else "—", font=f_desc,
                  fill=(21, 128, 61) if marked else (148, 163, 184), anchor="lm")
    return img


def _draw_cad_arrowhead(
    draw: ImageDraw.ImageDraw,
    tip: Tuple[float, float],
    along_from_tip: np.ndarray,
    length: float = 18.0,
    half_width: float = 4.2,
    color=(15, 23, 42),
) -> None:
    """绘制 AutoCAD / Plant 3D 原厂风格的实心尖锐三角尺寸箭头。"""
    tx, ty = float(tip[0]), float(tip[1])
    ux, uy = float(along_from_tip[0]), float(along_from_tip[1])
    nx, ny = -uy, ux
    bx, by = tx + ux * length, ty + uy * length
    poly = [
        (tx, ty),
        (bx + nx * half_width, by + ny * half_width),
        (bx - nx * half_width, by - ny * half_width),
    ]
    draw.polygon(poly, fill=color)


def render_plant3d_hlr_image(
    shapes,
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    output_size: int = 640,
) -> Optional[Image.Image]:
    """生成完全遵循 AutoCAD Plant 3D 原厂风格的 640×640 轴测 HLR 消隐线 + 参数名标注图。

    规范对齐 Plant 3D Spec Editor 原厂 640 预览图：
    - 纯白正方形画布（无标题栏、无底部参数表），适配 Spec Editor 弹窗直接展示；
    - OpenCASCADE `HLRBRep_Algo` 精确消隐线：仅保留可见棱线、相切边与外轮廓，2x 超采样抗锯齿；
    - 尺寸标注仅显示纯参数名（如 `D`、`L`、`W`、`H_CYL`，不带具体数值，适用于同族全部规格）；
    - 标准 CAD 实心尖锐三角箭头 + 外推至模型轮廓之外的延伸界线 + 自动防重叠文字排布。
    """
    valid_shapes = []
    for s in shapes:
        sh = s.shape if hasattr(s, "shape") else s
        if sh is not None and not (hasattr(sh, "IsNull") and sh.IsNull()):
            valid_shapes.append(sh)
    if not valid_shapes:
        return None
    try:
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GeomAbs import GeomAbs_Line
        from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Pnt2d
        from OCP.HLRAlgo import HLRAlgo_Projector
        from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
    except Exception:
        return None

    try:
        proj = HLRAlgo_Projector(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(1.0, -1.0, 1.0), gp_Dir(1.0, 1.0, 0.0)))
        from ..core.backend import _unify_shape_for_render
        hlr = HLRBRep_Algo()
        for sh in valid_shapes:
            hlr.Add(_unify_shape_for_render(sh))
        hlr.Projector(proj)
        hlr.Update()
        hlr.Hide()
        to_shape = HLRBRep_HLRToShape(hlr)

        curves: List[List[Tuple[float, float]]] = []
        # HLRBRep_HLRToShape 仅提取可见线（不混入 HCompound 背面隐藏线，确保真正消隐）：
        #   VCompound        可见锐边（平面/柱面的交线）
        #   OutLineVCompound 可见外轮廓线（球面/椭球/锥面等纯曲面轮廓）
        #   Rg1LineVCompound 可见光顺边（G1 连续相切过渡）
        visible_comps = (
            to_shape.VCompound(),
            to_shape.OutLineVCompound(),
            to_shape.Rg1LineVCompound(),
        )
        for comp in visible_comps:
            if comp is None or comp.IsNull():
                continue
            exp = TopExp_Explorer(comp, TopAbs_EDGE)
            while exp.More():
                adaptor = BRepAdaptor_Curve(TopoDS.Edge(exp.Current()))
                t0, t1 = adaptor.FirstParameter(), adaptor.LastParameter()
                steps = 1 if adaptor.GetType() == GeomAbs_Line else 48
                pts = []
                for i in range(steps + 1):
                    p = adaptor.Value(t0 + (t1 - t0) * (i / float(steps)))
                    pts.append((p.X(), p.Y()))
                curves.append(pts)
                exp.Next()
        if not curves:
            # 极端退化几何无可见线时，才兜底提取 HCompound 防止空白
            h_comp = to_shape.HCompound()
            if h_comp is not None and not h_comp.IsNull():
                exp = TopExp_Explorer(h_comp, TopAbs_EDGE)
                while exp.More():
                    adaptor = BRepAdaptor_Curve(TopoDS.Edge(exp.Current()))
                    t0, t1 = adaptor.FirstParameter(), adaptor.LastParameter()
                    steps = 1 if adaptor.GetType() == GeomAbs_Line else 48
                    pts = []
                    for i in range(steps + 1):
                        p = adaptor.Value(t0 + (t1 - t0) * (i / float(steps)))
                        pts.append((p.X(), p.Y()))
                    curves.append(pts)
                    exp.Next()
        if not curves:
            return None

        # 提取脚本已注册线性尺寸 + 与包围盒吻合的参数，仅保留纯参数名（不拼数值）
        rows = _collect_param_rows(params_meta, call_values)
        dims = build_3d_dimension_specs(
            valid_shapes, session=session, params_meta=params_meta, call_values=call_values, max_dims=40)
        dims = list(dims) + _auto_param_dimensions(valid_shapes, rows, dims)
        for d in dims:
            d["label"] = _clean_dimension_label(d.get("label")) or str(d.get("label") or "")
        dims = [d for d in dims if d.get("label")]
        resolved, _ = resolve_3d_dimension_geometry(valid_shapes, dims)

        def _p2d(pt3):
            out = gp_Pnt2d()
            proj.Project(gp_Pnt(float(pt3[0]), float(pt3[1]), float(pt3[2])), out)
            return (out.X(), out.Y())

        proj_dims = [{
            "label": str(d["label"]),
            "p1": _p2d(d["p1"]), "p2": _p2d(d["p2"]),
            "d1": _p2d(d["d1"]), "d2": _p2d(d["d2"]),
        } for d in resolved]

        # 2x 超采样渲染（1280×1280 -> LANCZOS 缩放到 640×640，线条与字体锐利无锯齿）
        SS = 2
        S = int(output_size) * SS
        xs = [p[0] for c in curves for p in c]
        ys = [p[1] for c in curves for p in c]
        for pd in proj_dims:
            for k in ("p1", "p2", "d1", "d2"):
                xs.append(pd[k][0])
                ys.append(pd[k][1])
        min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
        pad = int(S * 0.095)
        avail = S - 2 * pad
        scale = min(avail / max(1e-4, max_x - min_x), avail / max(1e-4, max_y - min_y))
        cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5

        def px(x, y):
            return (S * 0.5 + (x - cx) * scale, S * 0.5 - (y - cy) * scale)

        canvas = Image.new("RGB", (S, S), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        ink = (0, 0, 0)
        dim_ink = (25, 25, 25)

        # 1. 绘制模型精确消隐线
        model_w = max(2, int(round(S / 560.0)))
        for pts in curves:
            xy = [px(x, y) for x, y in pts]
            draw.line(xy, fill=ink, width=model_w, joint="curve")

        # 2. 绘制尺寸延伸线、尺寸线与实心尖锐三角箭头，同时收集标签做防重叠排布
        dim_w = max(1, int(round(S / 960.0)))
        arrow_len = S * 0.017
        arrow_hw = S * 0.0042
        gap_px = S * 0.005
        overshoot_px = S * 0.012

        label_items = []
        for pd in proj_dims:
            p1, p2 = px(*pd["p1"]), px(*pd["p2"])
            d1, d2 = px(*pd["d1"]), px(*pd["d2"])
            vec = np.array(d2, dtype=np.float64) - np.array(d1, dtype=np.float64)
            seg = float(np.linalg.norm(vec))
            if seg < S * 0.008:
                continue
            u = vec / seg

            # 延伸界线（带起点空隙与端部伸出）
            for src, dst in ((p1, d1), (p2, d2)):
                ext = np.array(dst, dtype=np.float64) - np.array(src, dtype=np.float64)
                e_len = float(np.linalg.norm(ext))
                if e_len > gap_px + 2.0:
                    ue = ext / e_len
                    draw.line(
                        [tuple(np.array(src) + ue * gap_px), tuple(np.array(dst) + ue * overshoot_px)],
                        fill=dim_ink, width=dim_w,
                    )

            angle = math.degrees(math.atan2(float(u[1]), float(u[0])))
            while angle <= -89.0:
                angle += 180.0
            while angle > 90.0:
                angle -= 180.0

            label = pd["label"]
            base_font = int(round(S * (0.036 if len(label) <= 3 else (0.030 if len(label) <= 7 else 0.024))))
            tw, th = _rotated_text_extent(label, base_font, 0.0)
            mid = (np.array(d1) + np.array(d2)) * 0.5
            normal = np.array([-u[1], u[0]], dtype=np.float64)
            if normal[1] > 0:
                normal = -normal

            if seg > tw + arrow_len * 2.6:
                # 足够宽：尺寸线在文字处断开，箭头朝外指（Plant 3D 标准样式）
                half = tw * 0.5 + S * 0.004
                draw.line([d1, tuple(mid - u * half)], fill=dim_ink, width=dim_w)
                draw.line([tuple(mid + u * half), d2], fill=dim_ink, width=dim_w)
                _draw_cad_arrowhead(draw, d1, u, length=arrow_len, half_width=arrow_hw, color=ink)
                _draw_cad_arrowhead(draw, d2, -u, length=arrow_len, half_width=arrow_hw, color=ink)
                base_center = mid
            elif seg > arrow_len * 2.4:
                # 中等宽度：连贯尺寸线 + 内侧箭头，文字放在尺寸线上方外侧
                draw.line([d1, d2], fill=dim_ink, width=dim_w)
                _draw_cad_arrowhead(draw, d1, u, length=arrow_len, half_width=arrow_hw, color=ink)
                _draw_cad_arrowhead(draw, d2, -u, length=arrow_len, half_width=arrow_hw, color=ink)
                base_center = mid + normal * (th * 0.55 + S * 0.006)
            else:
                # 极窄尺寸（如薄板厚度 W / T）：外侧箭头指向界线，文字放外侧
                ext_tail = arrow_len * 1.6
                draw.line([tuple(np.array(d1) - u * ext_tail), tuple(np.array(d2) + u * ext_tail)], fill=dim_ink, width=dim_w)
                _draw_cad_arrowhead(draw, d1, -u, length=arrow_len, half_width=arrow_hw, color=ink)
                _draw_cad_arrowhead(draw, d2, u, length=arrow_len, half_width=arrow_hw, color=ink)
                base_center = mid + normal * (th * 0.65 + S * 0.008)

            rw, rh = _rotated_text_extent(label, base_font, angle)
            label_items.append({
                "label": label,
                "font_size": base_font,
                "text_angle": angle,
                "base_center": base_center,
                "offset_dir": normal,
                "line_dir": u,
                "label_w": rw,
                "label_h": rh,
                "line_avail": max(0.0, seg - tw - arrow_len * 2.4),
            })

        placed_rects: List[tuple] = []
        for item in label_items:
            center, rect = _place_label(item, placed_rects, S, S)
            item["center"] = center
            placed_rects.append(rect)
        for item in label_items:
            c = item["center"]
            _draw_rotated_cad_text(canvas, item["label"], (float(c[0]), float(c[1])), item["text_angle"], font_size=item["font_size"])

        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        return canvas.resize((int(output_size), int(output_size)), resample)
    except Exception as exc:
        print("[HLR] Plant 3D 640 标注图生成失败:", exc)
        return None


def render_hlr_detail_png(
    shapes,
    out_path: str,
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    title: str = "",
    render_size: int = 640,
    show_param_table: bool = False,
    length_unit: str = "mm",
) -> bool:
    """兼容封装：保存 Plant 3D 原厂风格的 640×640 HLR 消隐线 + 纯参数名标注 PNG。"""
    img = render_plant3d_hlr_image(
        shapes,
        session=session,
        params_meta=params_meta,
        call_values=call_values,
        output_size=int(render_size),
    )
    if img is None:
        return False
    folder = os.path.dirname(out_path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    img.save(out_path, "PNG")
    return True


def _is_blank_preview_image(image: Optional[Image.Image]) -> bool:
    """检测离屏抓图是否为空白/纯白图像（裁剪外圈 6px 边框，防止 1px 窗口黑边逃逸检测）。"""
    if image is None:
        return True
    try:
        arr = np.asarray(image.convert("RGB"), dtype=np.uint8)
        if arr.size == 0:
            return True
        h, w = arr.shape[:2]
        if h >= 24 and w >= 24:
            margin = min(6, h // 8, w // 8)
            arr = arr[margin:h - margin, margin:w - margin]
        non_white = np.any(arr < 245, axis=2)
        ratio = float(np.mean(non_white))
        if ratio < 0.002:
            return True
        return float(arr.std()) < 1.5
    except Exception:
        return False


def _open_software_offscreen_display():
    """强制创建纯 CPU 软件光栅器离屏视口，脱离 OpenGL 驱动与窗口句柄，确保永不输出空白图。"""
    from ..core.backend import Viewer3d, wait_for_rasterizer

    display = Viewer3d()
    display.Create()
    display.SetSize(PREVIEW_RENDER_SIZE, PREVIEW_RENDER_SIZE)
    display.SetModeShaded()
    display._is_native_occt = False
    try:
        wait_for_rasterizer(5.0)
    except Exception:
        pass
    try:
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])
    except Exception:
        pass
    return display



AXIS_GIZMO_COLORS: Dict[str, Tuple[int, int, int]] = {
    "X": (214, 69, 69),   # #d64545
    "Y": (58, 157, 58),   # #3a9d3a
    "Z": (58, 111, 214),  # #3a6fd6
}


def _default_iso_projection_basis() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Default Plant 3D isometric projection basis matching Viewer3d.get_projection_basis()."""
    v = np.array([1.0, -1.15, 0.82], dtype=np.float64)
    v = v / np.linalg.norm(v)
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    r = np.cross(world_up, v)
    r = r / np.linalg.norm(r)
    u = np.cross(v, r)
    u = u / np.linalg.norm(u)
    return r, u, v


def _get_display_projection_basis(display) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extracts (right, up, view) projection basis from a display instance."""
    if display is not None and hasattr(display, "get_projection_basis"):
        try:
            r, u, v = display.get_projection_basis()
            return (
                np.asarray(r, dtype=np.float64),
                np.asarray(u, dtype=np.float64),
                np.asarray(v, dtype=np.float64),
            )
        except Exception:
            pass
    view = getattr(display, "View", None) if display is not None else None
    if view is not None and hasattr(view, "Proj") and hasattr(view, "Up"):
        try:
            vx, vy, vz = view.Proj()
            ux, uy, uz = view.Up()
            v = np.array([float(vx), float(vy), float(vz)], dtype=np.float64)
            v_norm = float(np.linalg.norm(v))
            if v_norm > 1e-8:
                v /= v_norm
                up_raw = np.array([float(ux), float(uy), float(uz)], dtype=np.float64)
                r = np.cross(up_raw, v)
                r_norm = float(np.linalg.norm(r))
                if r_norm > 1e-8:
                    r /= r_norm
                    u = np.cross(v, r)
                    u_norm = float(np.linalg.norm(u))
                    if u_norm > 1e-8:
                        u /= u_norm
                        return r, u, v
        except Exception:
            pass
    return _default_iso_projection_basis()


def draw_axis_gizmo(
    img: Image.Image,
    basis,
    size_px: Optional[int] = None,
    margin_frac: float = 0.10,
    len_frac: float = 0.16,
) -> Image.Image:
    """在图像左下角叠加固定比例的三维 XYZ 坐标轴指示器（带白色描边、实心三角箭头与轴字母）。

    Args:
        img: 输入 PIL.Image（不会就地修改原图）。
        basis: `(r, u, v)` 视角投影正交基（来自 `display.get_projection_basis()`）。
        size_px: 参考尺寸像素（默认取 `min(img.size)`）。
        margin_frac: 左下角原点距边距比例（默认 0.10）。
        len_frac: 指示器占左下角边长比例（默认 0.16）。
    """
    if img is None:
        return img
    w, h = img.size
    if w < 16 or h < 16:
        return img.copy()

    r, u, v = basis
    r = np.asarray(r, dtype=np.float64)
    u = np.asarray(u, dtype=np.float64)
    v = np.asarray(v, dtype=np.float64)

    S = int(size_px) if size_px is not None else min(w, h)
    show_labels = S >= 120

    if show_labels:
        arm_len = max(12.0, S * float(len_frac) * 0.44)
        head_len = max(4.2, arm_len * 0.28)
        head_hw = max(2.0, head_len * 0.42)
        shaft_w = max(1.4, arm_len * 0.072)
        halo_w = max(1.2, shaft_w * 0.90)
        font_size = max(10, int(round(arm_len * 0.30)))
        label_gap = max(5.0, font_size * 0.62)
    else:
        arm_len = max(5.5, S * float(len_frac) * 0.62)
        head_len = max(2.6, arm_len * 0.44)
        head_hw = max(1.4, head_len * 0.46)
        shaft_w = max(1.0, S * 0.025)
        halo_w = 1.0
        font_size = 0
        label_gap = 0.0

    world_axes = (
        ("X", np.array([1.0, 0.0, 0.0], dtype=np.float64), AXIS_GIZMO_COLORS["X"]),
        ("Y", np.array([0.0, 1.0, 0.0], dtype=np.float64), AXIS_GIZMO_COLORS["Y"]),
        ("Z", np.array([0.0, 0.0, 1.0], dtype=np.float64), AXIS_GIZMO_COLORS["Z"]),
    )

    items = []
    min_x_off = 0.0
    max_x_off = 0.0
    min_y_off = 0.0
    max_y_off = 0.0
    pad_tip = (label_gap + font_size * 0.58) if show_labels else (head_hw + halo_w + 0.8)

    for label, axis_vec, color in world_axes:
        sx = float(np.dot(axis_vec, r))
        sy = float(np.dot(axis_vec, u))
        depth = float(np.dot(axis_vec, v))
        dx = sx * arm_len
        dy = -sy * arm_len  # 屏幕坐标 y 向下
        seg_len = math.hypot(dx, dy)
        ux = dx / seg_len if seg_len > 1e-6 else 0.0
        uy = dy / seg_len if seg_len > 1e-6 else 0.0
        items.append({
            "label": label,
            "color": color,
            "dx": dx,
            "dy": dy,
            "ux": ux,
            "uy": uy,
            "seg_len": seg_len,
            "depth": depth,
        })
        if seg_len > 1e-6:
            ex = dx + ux * pad_tip
            ey = dy + uy * pad_tip
            min_x_off = min(min_x_off, dx, ex)
            max_x_off = max(max_x_off, dx, ex)
            min_y_off = min(min_y_off, dy, ey)
            max_y_off = max(max_y_off, dy, ey)

    ox = S * float(margin_frac)
    oy = h - S * float(margin_frac)
    edge_pad = max(2.0, S * 0.018)
    if ox + min_x_off < edge_pad:
        ox = edge_pad - min_x_off
    if oy + max_y_off > h - edge_pad:
        oy = (h - edge_pad) - max_y_off
    if oy + min_y_off < edge_pad:
        oy = edge_pad - min_y_off
    if ox + max_x_off > w - edge_pad:
        ox = (w - edge_pad) - max_x_off

    # 按深度从远到近排序绘制，避免遮挡关系错误
    items.sort(key=lambda it: it["depth"])

    ss = 2 if S >= 100 else 1
    roi_pad = int(math.ceil(halo_w + head_hw + font_size + 6))
    x0 = max(0, int(math.floor(ox + min_x_off)) - roi_pad)
    y0 = max(0, int(math.floor(oy + min_y_off)) - roi_pad)
    x1 = min(w, int(math.ceil(ox + max_x_off)) + roi_pad)
    y1 = min(h, int(math.ceil(oy + max_y_off)) + roi_pad)
    roi_w = max(1, x1 - x0)
    roi_h = max(1, y1 - y0)

    overlay = Image.new("RGBA", (roi_w * ss, roi_h * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    lox = (ox - x0) * ss
    loy = (oy - y0) * ss
    halo_rgba = (255, 255, 255, 238)

    def _arrow_poly(tx: float, ty: float, ux: float, uy: float, hl: float, hw: float, inflate: float = 0.0):
        px, py = -uy, ux
        tip = (tx + ux * inflate, ty + uy * inflate)
        bx = tx - ux * (hl + inflate * 0.5)
        by = ty - uy * (hl + inflate * 0.5)
        left = (bx + px * (hw + inflate), by + py * (hw + inflate))
        right = (bx - px * (hw + inflate), by - py * (hw + inflate))
        return [tip, left, right]

    # 1. 白色描边（halo）底层，保证白底/灰面都清晰可见
    halo_shaft_w = max(2, int(round((shaft_w + 2.0 * halo_w) * ss)))
    hub_halo_r = (shaft_w * 0.75 + halo_w) * ss
    draw.ellipse(
        [lox - hub_halo_r, loy - hub_halo_r, lox + hub_halo_r, loy + hub_halo_r],
        fill=halo_rgba,
    )
    for it in items:
        seg_s = it["seg_len"] * ss
        if seg_s < 1.5 * ss:
            continue
        ux, uy = it["ux"], it["uy"]
        tx = lox + it["dx"] * ss
        ty = loy + it["dy"] * ss
        hl = min(head_len * ss, seg_s * 0.65)
        hw = head_hw * ss
        sx_end = tx - ux * (hl * 0.60)
        sy_end = ty - uy * (hl * 0.60)
        draw.line([(lox, loy), (sx_end, sy_end)], fill=halo_rgba, width=halo_shaft_w)
        draw.polygon(_arrow_poly(tx, ty, ux, uy, hl, hw, inflate=halo_w * ss), fill=halo_rgba)

    # 2. 彩色轴线与实心三角箭头（按深度排序）
    line_w = max(1, int(round(shaft_w * ss)))
    for it in items:
        col_rgba = (*it["color"], 255)
        seg_s = it["seg_len"] * ss
        if seg_s < 1.5 * ss:
            dot_r = max(1.5, shaft_w * 0.9) * ss
            draw.ellipse([lox - dot_r, loy - dot_r, lox + dot_r, loy + dot_r], fill=col_rgba)
            continue
        ux, uy = it["ux"], it["uy"]
        tx = lox + it["dx"] * ss
        ty = loy + it["dy"] * ss
        hl = min(head_len * ss, seg_s * 0.65)
        hw = head_hw * ss
        sx_end = tx - ux * (hl * 0.65)
        sy_end = ty - uy * (hl * 0.65)
        draw.line([(lox, loy), (sx_end, sy_end)], fill=col_rgba, width=line_w)
        draw.polygon(_arrow_poly(tx, ty, ux, uy, hl, hw, inflate=0.0), fill=col_rgba)

    hub_r = max(1.0, shaft_w * 0.62) * ss
    draw.ellipse([lox - hub_r, loy - hub_r, lox + hub_r, loy + hub_r], fill=(55, 65, 81, 255))

    # 3. 末端 X / Y / Z 字母标注（带白色描边）
    if show_labels:
        font = _load_font(font_size * ss, bold=True)
        stroke_w = max(1, int(round(halo_w * ss)))
        for it in items:
            if it["seg_len"] < 1.5:
                continue
            ux, uy = it["ux"], it["uy"]
            lx = lox + (it["dx"] + ux * label_gap) * ss
            ly = loy + (it["dy"] + uy * label_gap) * ss
            col_rgba = (*it["color"], 255)
            try:
                draw.text(
                    (lx, ly),
                    it["label"],
                    font=font,
                    fill=col_rgba,
                    anchor="mm",
                    stroke_width=stroke_w,
                    stroke_fill=halo_rgba,
                )
            except Exception:
                draw.text((lx - font_size * ss * 0.3, ly - font_size * ss * 0.5), it["label"], font=font, fill=col_rgba)

    if ss > 1:
        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        overlay = overlay.resize((roi_w, roi_h), resample)

    orig_mode = img.mode
    out = img.convert("RGBA")
    out.alpha_composite(overlay, dest=(x0, y0))
    return out.convert(orig_mode) if orig_mode != "RGBA" else out

def _occ_hlr_projection_basis() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Projection basis matching HLRAlgo_Projector(gp_Ax2(O, (1,-1,1), (1,1,0)))."""
    v = np.array([1.0, -1.0, 1.0], dtype=np.float64)
    v /= np.linalg.norm(v)
    r = np.array([1.0, 1.0, 0.0], dtype=np.float64)
    r /= np.linalg.norm(r)
    u = np.cross(v, r)
    u /= np.linalg.norm(u)
    return r, u, v


def grab_family_pngs(
    display,
    shapes,
    size_paths: Dict[int, str],
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    annotate: bool = True,
    style: str = "pyocc_shaded",
    clean_path: Optional[str] = None,
    draw_edges: bool = True,
    draw_gizmo: bool = True,
) -> None:
    """按 Plant 3D 原厂四档规范输出预览图：
    - 640（Spec Editor 大图预览）：HLR 精确消隐线 + 纯参数名标注图（640×640 白底正方形）；
    - 200 / 64 / 32（Spec Editor 缩略图与工具选项板图标）：OCCT 高清着色+边线轴测图。
    """
    if display is None:
        raise RuntimeError("着色+边线预览需要离屏视口 display")

    active_display = display
    shaded_img = _render_shaded_edges_viewport(display, shapes, draw_edges=draw_edges)
    # 若原生 OpenGL 离屏视口在无窗口子进程下抓出纯白图，自动回退纯 CPU 软件光栅器重绘
    if _is_blank_preview_image(shaded_img) and bool(getattr(display, "_is_native_occt", False)):
        try:
            sw_display = _open_software_offscreen_display()
            sw_img = _render_shaded_edges_viewport(sw_display, shapes, draw_edges=draw_edges)
            if not _is_blank_preview_image(sw_img):
                shaded_img = sw_img
                active_display = sw_display
        except Exception:
            pass
    if shaded_img is None:
        raise RuntimeError("预览渲染失败")

    shaded_basis = _get_display_projection_basis(active_display)
    hlr_basis = _occ_hlr_projection_basis()

    hlr_img = None
    if annotate and any(int(sz) >= 600 for sz in size_paths.keys()):
        hlr_img = render_plant3d_hlr_image(
            shapes,
            session=session,
            params_meta=params_meta,
            call_values=call_values,
            output_size=640,
        )

    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")

    for size, path in size_paths.items():
        folder = os.path.dirname(path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder, exist_ok=True)
        sz = int(size)
        if sz >= 600 and hlr_img is not None:
            out_img = hlr_img if hlr_img.size == (sz, sz) else hlr_img.resize((sz, sz), resample)
            img_basis = hlr_basis
        else:
            out_img = shaded_img.resize((sz, sz), resample)
            img_basis = shaded_basis
        if draw_gizmo:
            out_img = draw_axis_gizmo(out_img, img_basis, sz)
        out_img.save(path, "PNG")

    if clean_path:
        folder = os.path.dirname(clean_path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder, exist_ok=True)
        clean_out = draw_axis_gizmo(shaded_img, shaded_basis, min(shaded_img.size)) if draw_gizmo else shaded_img
        clean_out.save(clean_path, "PNG")


def _render_shaded_edges_viewport(display, shapes, draw_edges: bool = True) -> Optional[Image.Image]:
    """高清视口渲染着色带边图：白底 + 灰色着色面 + 精准面边界线，返回方形高清 PIL Image。"""
    if display is None:
        return None
    is_native = bool(getattr(display, "_is_native_occt", False))
    try:
        ctx = getattr(display, "Context", None)
        if is_native and ctx is not None:
            ctx.RemoveAll(False)
        else:
            display.EraseAll()
    except Exception:
        display.EraseAll()

    display.SetModeShaded()
    _set_face_boundaries(display, draw_edges)
    try:
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])
    except Exception:
        pass
    try:
        from OCP.Graphic3d import Graphic3d_TypeOfShadingModel_Phong
        display.View.SetShadingModel(Graphic3d_TypeOfShadingModel_Phong)
    except Exception:
        pass

    mat = None
    try:
        from OCP.Aspect import Aspect_TOL_SOLID
        from ..core.backend import MODEL_FACE_RGB, VIEWPORT_FACE_RGB
        face_rgb = VIEWPORT_FACE_RGB if is_native else MODEL_FACE_RGB
        edge_rgb = PREVIEW_NATIVE_EDGE_RGB if is_native else PREVIEW_EDGE_RGB
        edge_w = PREVIEW_NATIVE_EDGE_WIDTH if is_native else PREVIEW_EDGE_WIDTH
        color = _make_occ_color(*face_rgb)
        edge_color = _make_occ_color(
            edge_rgb[0] / 255.0,
            edge_rgb[1] / 255.0,
            edge_rgb[2] / 255.0,
        )
        if is_native:
            try:
                from OCP.Graphic3d import Graphic3d_NOM_PLASTIC
                mat = Graphic3d_NOM_PLASTIC
            except Exception:
                mat = None
    except Exception:
        color = _make_occ_color(0.64, 0.67, 0.71)
        edge_color = None
        edge_w = PREVIEW_EDGE_WIDTH
        Aspect_TOL_SOLID = None

    ctx = getattr(display, "Context", None)
    drawn = 0
    from ..core.backend import _unify_shape_for_render
    for item in shapes:
        shape = item.shape if hasattr(item, "shape") else item
        if shape is None or shape.IsNull():
            continue
        shape = _unify_shape_for_render(shape)
        item_rgb = getattr(item, "color", None)
        item_color = _make_occ_color(*item_rgb) if item_rgb is not None else color
        if mat is not None:
            ais_list = display.DisplayShape(shape, material=mat, update=False, color=item_color, transparency=0.0)
        else:
            ais_list = display.DisplayShape(shape, update=False, color=item_color, transparency=0.0)
        if draw_edges and ais_list and edge_color is not None:
            for ais in ais_list:
                try:
                    drw = ais.Attributes()
                    drw.SetFaceBoundaryDraw(True)
                    asp = drw.FaceBoundaryAspect()
                    asp.SetColor(edge_color)
                    asp.SetWidth(edge_w)
                    if Aspect_TOL_SOLID is not None:
                        asp.SetTypeOfLine(Aspect_TOL_SOLID)
                    ais.SetAttributes(drw)
                    if is_native and ctx is not None:
                        ctx.Redisplay(ais, False)
                except Exception:
                    pass
        drawn += 1
    if drawn == 0:
        raise RuntimeError("脚本没有生成实体")

    if hasattr(display, "SetExtraFramingPoints"):
        display.SetExtraFramingPoints(None, margin=0.14)
    display.SetSize(PREVIEW_RENDER_SIZE, PREVIEW_RENDER_SIZE)
    display.View_Iso()
    display.FitAll()
    if hasattr(display, "Repaint"):
        display.Repaint()

    handle, tmp = tempfile.mkstemp(suffix=".png")
    os.close(handle)
    try:
        _dump_view(display, tmp)
        img = Image.open(tmp).convert("RGB")
        img.load()
        if img.size[0] < 8 or img.size[1] < 8:
            raise RuntimeError("预览抓图失败")
        return _square_around_part(img, pad=40)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _fallback_viewport_family(
    display,
    shapes,
    size_paths: Dict[int, str],
    session=None,
    params_meta=None,
    call_values=None,
    annotate: bool = True,
    draw_edges: bool = True,
) -> None:
    """HLR 不可用时的完整视口回退：按 annotate 渲染标注或纯着色图。"""
    resolved_dims: List[dict] = []
    margin = 0.12
    if annotate:
        raw_dims = build_3d_dimension_specs(
            shapes,
            session=session,
            params_meta=params_meta,
            call_values=call_values,
            max_dims=40,
        )
        resolved_dims, framing_pts = resolve_3d_dimension_geometry(shapes, raw_dims)
        if hasattr(display, "SetExtraFramingPoints"):
            display.SetExtraFramingPoints(framing_pts, margin=margin)
    else:
        if hasattr(display, "SetExtraFramingPoints"):
            display.SetExtraFramingPoints(None, margin=0.14)

    display.SetSize(640, 640)
    _set_face_boundaries(display, draw_edges)
    display.View_Iso()
    display.FitAll()
    # On native OpenGL viewers without SetExtraFramingPoints, zoom out slightly when annotating so dimension lines have room
    if annotate and not hasattr(display, "SetExtraFramingPoints"):
        try:
            if hasattr(display.View, "SetScale") and hasattr(display.View, "Scale"):
                display.View.SetScale(display.View.Scale() * 0.74)
        except Exception:
            pass
    if hasattr(display, "Repaint"):
        display.Repaint()

    handle, tmp = tempfile.mkstemp(suffix=".png")
    os.close(handle)
    try:
        _dump_view(display, tmp)
        raw_img = Image.open(tmp).convert("RGB")
        raw_img.load()
        width, height = raw_img.size
        if width < 8 or height < 8:
            raise RuntimeError("预览抓图失败")

        if annotate:
            annotated_img_640 = annotate_isometric_dimensions(
                raw_img,
                display,
                resolved_dims,
                session=session,
                margin=margin,
                font_scale=1.0,
            )
            annotated_img_200 = annotate_isometric_dimensions(
                raw_img,
                display,
                resolved_dims,
                session=session,
                margin=margin,
                font_scale=1.22,
            )
        else:
            annotated_img_640 = raw_img
            annotated_img_200 = raw_img
    finally:
        if hasattr(display, "SetExtraFramingPoints"):
            display.SetExtraFramingPoints(None, margin=0.14)
        try:
            os.remove(tmp)
        except OSError:
            pass

    square_annot = _square_around_part(annotated_img_640, pad=26)
    square_plain = _square_around_part(raw_img, pad=20)
    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")

    for size, path in size_paths.items():
        folder = os.path.dirname(path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        if int(size) in (32, 64):
            src = square_plain
        elif annotate:
            src = square_annot
        else:
            src = square_plain
        sz = int(size)
        picture = src.resize((sz, sz), resample)
        picture = draw_axis_gizmo(picture, _get_display_projection_basis(display), sz)
        picture.save(path, "PNG")


def render_custom_script_previews(
    display,
    shapes,
    custom_scripts_dir: str,
    stem: str,
    session=None,
    params_meta: Optional[Sequence[dict]] = None,
    call_values: Optional[dict] = None,
    style: str = "pyocc_shaded",
    clean_path: Optional[str] = None,
    annotate: bool = True,
    draw_edges: bool = True,
) -> Dict[int, str]:
    """生成 `<stem>_640.png`、`<stem>_200.png`、`<stem>_64.png` 与
    `<stem>_32.png` 到 `CustomScripts/` 目录。四档都来自同一张轴测着色带边图，
    不再生成轴测尺寸标注图。
    """
    os.makedirs(custom_scripts_dir, exist_ok=True)
    paths = {
        640: os.path.join(custom_scripts_dir, f"{stem}_640.png"),
        200: os.path.join(custom_scripts_dir, f"{stem}_200.png"),
        64: os.path.join(custom_scripts_dir, f"{stem}_64.png"),
        32: os.path.join(custom_scripts_dir, f"{stem}_32.png"),
    }
    grab_family_pngs(
        display,
        shapes,
        paths,
        session=session,
        params_meta=params_meta,
        call_values=call_values,
        annotate=annotate,
        style=style,
        clean_path=clean_path,
        draw_edges=draw_edges,
    )
    return paths
