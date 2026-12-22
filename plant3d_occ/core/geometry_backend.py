# -*- coding: utf-8 -*-
"""Pluggable geometry backend abstraction for P3dPyPad.

Supports two kernels selected via `P3D_KERNEL` environment variable or
`install_backend(kernel=...)`:
- ``"occ"`` (default): native C++ ``pythonocc-core`` (OpenCASCADE B-Rep).
- ``"manifold"``: lightweight ``manifold3d`` triangle-mesh solid kernel.

Keeping the kernel boundary here allows ``OccBody``, ``OccSession``,
primitives, and ``mesher`` to dispatch cleanly while preserving byte-for-byte
identical behavior under the default ``"occ"`` backend.
"""

from __future__ import annotations

import contextlib
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Callable, Iterator, List, Optional, Sequence, Tuple

_LOGGER = logging.getLogger(__name__)

import numpy as np

_ACTIVE_KERNEL: str = "manifold"
_MANIFOLD_BACKEND_INSTANCE: Optional["GeometryBackend"] = None
_OCC_BACKEND_INSTANCE: Optional["GeometryBackend"] = None


def normalize_kernel_name(kernel: Optional[str] = None) -> str:
    """Resolve kernel name from explicit argument or ``P3D_KERNEL`` env var (default: ``'manifold'``)."""
    raw = kernel if kernel is not None else os.environ.get("P3D_KERNEL", "manifold")
    name = str(raw or "manifold").strip().lower()
    if name in ("", "manifold", "manifold3d", "mesh"):
        return "manifold"
    if name in ("occ", "occt", "opencascade", "pythonocc"):
        return "occ"
    raise ValueError(
        f"不支持的建模内核 P3D_KERNEL={raw!r}，可选值: 'manifold'（默认）或 'occ'"
    )


def get_active_kernel() -> str:
    """Return the currently active kernel identifier (``'occ'`` or ``'manifold'``)."""
    return _ACTIVE_KERNEL


def set_active_kernel(kernel: str) -> str:
    """Set the active kernel identifier (called by ``install_backend``)."""
    global _ACTIVE_KERNEL
    _ACTIVE_KERNEL = normalize_kernel_name(kernel)
    return _ACTIVE_KERNEL


def is_manifold_kernel() -> bool:
    """True when the active modelling kernel is ``manifold3d``."""
    return _ACTIVE_KERNEL == "manifold"


def is_manifold_shape(shape: Any) -> bool:
    """True when *shape* is a ``ManifoldShape`` wrapper."""
    return isinstance(shape, ManifoldShape)


class ManifoldShape:
    """Lightweight shape handle wrapping a ``manifold3d.Manifold`` solid.

    Exposes ``IsNull()`` and mesh/measurement helpers so ``OccBody``,
    ``OccSession``, ``_mesh_from_shape``, and ``renderer/mesher.py`` can
    consume it without touching OpenCASCADE.

    If an OCC-only downstream consumer (such as ``catalog/preview.py`` HLR or
    ``catalog/validate.py`` BRepExtrema) explicitly needs a ``TopoDS_Shape``,
    ``to_occ_shape()`` can lazily construct a sewn B-Rep shell when
    ``pythonocc-core`` is installed.
    """

    __slots__ = ("_manifold", "_cached_bbox", "_cached_occ", "_recipe")

    def __init__(self, manifold_obj: Any, recipe: Any = None):
        self._manifold = manifold_obj
        self._cached_bbox: Optional[Tuple[float, float, float, float, float, float]] = None
        self._cached_occ: Any = None
        self._recipe: Any = recipe

    @property
    def manifold(self) -> Any:
        return self._manifold

    @property
    def recipe(self) -> Any:
        return self._recipe

    def set_recipe(self, recipe: Any) -> "ManifoldShape":
        self._recipe = recipe
        self._cached_occ = None
        return self

    def to_occ_brep_shape(self) -> Any:
        """Return an analytical OCCT ``TopoDS_Shape`` by lazily replaying ``_recipe``.

        Unlike ``to_occ_shape()`` (which sews triangles and degrades ``HLRBRep_Algo``
        into a faceted mesh), replaying the recorded primitive/boolean/transform
        recipe inside ``use_kernel('occ')`` produces the exact analytical B-Rep
        solid expected by ``catalog/preview.py`` 640 HLR engineering drawings.
        """
        if self._cached_occ is not None:
            return self._cached_occ
        if self._recipe is not None:
            occ_shape = _replay_recipe_to_occ(self._recipe)
            if occ_shape is not None:
                self._cached_occ = occ_shape
                return self._cached_occ
        return self.to_occ_shape()

    def IsNull(self) -> bool:
        if self._manifold is None:
            return True
        try:
            return bool(self._manifold.is_empty())
        except Exception:
            return True

    def bounding_box(self) -> Optional[Tuple[float, float, float, float, float, float]]:
        if self._cached_bbox is not None:
            return self._cached_bbox
        if self.IsNull():
            return None
        bb = self._manifold.bounding_box()
        self._cached_bbox = (
            float(bb[0]),
            float(bb[1]),
            float(bb[2]),
            float(bb[3]),
            float(bb[4]),
            float(bb[5]),
        )
        return self._cached_bbox

    def volume(self) -> float:
        if self.IsNull():
            return 0.0
        return float(self._manifold.volume())

    def surface_area(self) -> float:
        if self.IsNull():
            return 0.0
        return float(self._manifold.surface_area())

    def shell_count(self) -> int:
        if self.IsNull():
            return 0
        try:
            return len(self._manifold.decompose())
        except Exception:
            return 1

    def num_vert(self) -> int:
        return 0 if self.IsNull() else int(self._manifold.num_vert())

    def num_tri(self) -> int:
        return 0 if self.IsNull() else int(self._manifold.num_tri())

    def is_valid(self) -> bool:
        if self.IsNull():
            return False
        try:
            import manifold3d as m

            return (
                self._manifold.status() == m.Error.NoError
                and not self._manifold.is_empty()
                and self._manifold.num_tri() > 0
                and self._manifold.volume() > 0.0
            )
        except Exception:
            return False

    def to_mesh_arrays(self) -> Tuple[np.ndarray, np.ndarray]:
        """Return ``(verts_f64 (N, 3), tris_i32 (M, 3))`` using double precision."""
        if self.IsNull():
            return (
                np.zeros((0, 3), dtype=np.float64),
                np.zeros((0, 3), dtype=np.int32),
            )
        if hasattr(self._manifold, "to_mesh64"):
            mesh = self._manifold.to_mesh64()
        else:
            mesh = self._manifold.to_mesh()
        verts = np.asarray(mesh.vert_properties, dtype=np.float64)
        if verts.ndim == 2 and verts.shape[1] > 3:
            verts = verts[:, :3]
        verts = np.ascontiguousarray(verts.reshape(-1, 3), dtype=np.float64)
        tris = np.ascontiguousarray(
            np.asarray(mesh.tri_verts, dtype=np.int32).reshape(-1, 3),
            dtype=np.int32,
        )
        return verts, tris

    def to_mesh_arrays_with_edges(
        self, crease_angle_deg: float = 30.0
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return ``(verts_f64, tris_i32, feature_edges_f64 (K, 2, 3))``."""
        from .manifold_backend import extract_feature_edges

        verts, tris = self.to_mesh_arrays()
        edges = extract_feature_edges(verts, tris, crease_angle_deg=crease_angle_deg)
        return verts, tris, edges

    def to_occ_shape(self) -> Any:
        """Lazily convert this triangle mesh into a sewn OCCT ``TopoDS_Shape``.

        WARNING: Do NOT feed sewn triangle meshes into ``HLRBRep_Algo`` for 640
        engineering drawings — ``HLRBRep_Algo`` requires analytical B-Rep faces.
        For 640 HLR output under ``P3D_KERNEL=manifold``, use
        ``rebuild_occ_shapes_for_hlr()`` or ``use_kernel('occ')`` to lazily
        rebuild native OCCT B-Rep solids.
        """
        if self._cached_occ is not None:
            return self._cached_occ
        try:
            from OCC.Core.BRepBuilderAPI import (
                BRepBuilderAPI_MakeFace,
                BRepBuilderAPI_MakePolygon,
                BRepBuilderAPI_Sewing,
            )
            from OCC.Core.gp import gp_Pnt
        except ImportError as exc:
            raise ImportError(
                "ManifoldShape.to_occ_shape() 需要安装 pythonocc-core 才能转为 TopoDS_Shape"
            ) from exc

        verts, tris = self.to_mesh_arrays()
        sewing = BRepBuilderAPI_Sewing(1e-5)
        for i0, i1, i2 in tris:
            p0 = gp_Pnt(float(verts[i0, 0]), float(verts[i0, 1]), float(verts[i0, 2]))
            p1 = gp_Pnt(float(verts[i1, 0]), float(verts[i1, 1]), float(verts[i1, 2]))
            p2 = gp_Pnt(float(verts[i2, 0]), float(verts[i2, 1]), float(verts[i2, 2]))
            poly = BRepBuilderAPI_MakePolygon(p0, p1, p2, True)
            if poly.IsDone():
                face = BRepBuilderAPI_MakeFace(poly.Wire(), True)
                if face.IsDone():
                    sewing.Add(face.Face())
        sewing.Perform()
        self._cached_occ = sewing.SewedShape()
        return self._cached_occ

    def __repr__(self) -> str:
        if self.IsNull():
            return "ManifoldShape(empty)"
        return (
            f"ManifoldShape(verts={self.num_vert()}, tris={self.num_tri()}, "
            f"vol={self.volume():.3f})"
        )


class GeometryBackend(ABC):
    """Abstract interface for a P3dPyPad 3D solid modelling backend."""

    name: str = "abstract"

    @abstractmethod
    def make_box(self, L: float, W: float, H: float) -> Any:
        ...

    @abstractmethod
    def make_cylinder(
        self, R: float, H: float, O: float = 0.0, R1: float = 0.0, R2: float = 0.0
    ) -> Any:
        ...

    @abstractmethod
    def make_cone(self, R1: float, R2: float, H: float, E: float = 0.0) -> Any:
        ...

    @abstractmethod
    def make_torus(self, R1: float, R2: float) -> Any:
        ...

    @abstractmethod
    def make_sphere(self, R: float) -> Any:
        ...

    @abstractmethod
    def make_halfsphere(self, R: float) -> Any:
        ...

    @abstractmethod
    def make_sphere_segment(
        self,
        center: Sequence[float],
        R: float,
        theta_min: float,
        theta_max: float,
        phi_sweep: float,
        ref_radius: Optional[float] = None,
    ) -> Any:
        ...

    @abstractmethod
    def make_ellipsoid_head(self, R: float, H: float) -> Any:
        ...

    @abstractmethod
    def make_elbow(
        self,
        cx: float,
        cy: float,
        r_major: float,
        r_start: float,
        r_end: float,
        start_ang: float,
        angle_sweep_rad: float,
        n_seg: int = 0,
    ) -> Any:
        ...

    @abstractmethod
    def make_pyramid(self, L: float, W: float, H: float, HT: float = 0.0) -> Any:
        ...

    @abstractmethod
    def make_roundrect(
        self, L: float, W: float, H: float, R2: float, E: float = 0.0
    ) -> Any:
        ...

    @abstractmethod
    def extrude_polygon_z(
        self,
        outer_pts_xy: Sequence[Sequence[float]],
        length_z: float,
        inner_pts_xy: Optional[Sequence[Sequence[float]]] = None,
    ) -> Any:
        ...

    @abstractmethod
    def make_hex_prism_x(
        self, across_flats: float, length_x: float, bore_r: float = 0.0
    ) -> Any:
        ...

    @abstractmethod
    def make_cylinder_x(self, start_x: float, radius: float, length_x: float) -> Any:
        ...

    @abstractmethod
    def fuse(self, a: Any, b: Any) -> Any:
        ...

    @abstractmethod
    def fuse_many(self, base: Any, tools: Sequence[Any]) -> Any:
        ...

    @abstractmethod
    def cut(self, a: Any, b: Any) -> Any:
        ...

    @abstractmethod
    def common(self, a: Any, b: Any) -> Any:
        ...

    @abstractmethod
    def transform_matrix(self, shape: Any, mat3x4: np.ndarray) -> Any:
        ...

    @abstractmethod
    def scale_xyz(self, shape: Any, sx: float, sy: float, sz: float) -> Any:
        ...

    @abstractmethod
    def copy(self, shape: Any) -> Any:
        ...

    @abstractmethod
    def finalize_shape(self, shape: Any) -> Any:
        ...


class OccShapeBackend:
    """Lightweight descriptor for the default native OpenCASCADE backend.

    When ``P3D_KERNEL=occ`` (default), ``OccBody``, ``OccSession``, and
    ``primitives/*`` continue executing their direct OCCT paths without extra
    indirection overhead.
    """

    name: str = "occ"


def get_geometry_backend(kernel: Optional[str] = None) -> Any:
    """Return the singleton backend instance for *kernel* (or active kernel)."""
    global _MANIFOLD_BACKEND_INSTANCE, _OCC_BACKEND_INSTANCE
    name = _ACTIVE_KERNEL if kernel is None else normalize_kernel_name(kernel)
    if name == "manifold":
        if _MANIFOLD_BACKEND_INSTANCE is None:
            from .manifold_backend import ManifoldShapeBackend

            _MANIFOLD_BACKEND_INSTANCE = ManifoldShapeBackend()
        return _MANIFOLD_BACKEND_INSTANCE
    if _OCC_BACKEND_INSTANCE is None:
        _OCC_BACKEND_INSTANCE = OccShapeBackend()
    return _OCC_BACKEND_INSTANCE


@contextlib.contextmanager
def use_kernel(kernel: str) -> Iterator[str]:
    """Temporarily switch the active modelling kernel and restore on exit.

    Allows OCC-only consumers (e.g. ``catalog/preview.py`` 640 HLR) to
    lazily execute a component script under ``'occ'`` even when the process
    default is ``P3D_KERNEL=manifold``.
    """
    from . import backend as _backend

    prev_kernel = get_active_kernel()
    prev_native = _backend.USING_NATIVE_OCC
    prev_manifold = _backend.USING_MANIFOLD_BACKEND
    prev_active = _backend.ACTIVE_KERNEL
    target = normalize_kernel_name(kernel)
    try:
        if target != prev_kernel:
            _backend.install_backend(target)
        yield target
    finally:
        set_active_kernel(prev_kernel)
        _backend.USING_NATIVE_OCC = prev_native
        _backend.USING_MANIFOLD_BACKEND = prev_manifold
        _backend.ACTIVE_KERNEL = prev_active


def rebuild_occ_shapes_for_hlr(
    build_fn: Callable[..., Any], *args: Any, **kwargs: Any
) -> Optional[Any]:
    """Lazily rebuild native OCCT B-Rep shapes for 640 HLR engineering drawings.

    When ``pythonocc-core`` is installed, executes ``build_fn(*args, **kwargs)``
    inside ``use_kernel('occ')`` so ``HLRBRep_Algo`` receives true analytical
    B-Rep solids (never sewn triangle meshes). When ``pythonocc-core`` is
    unavailable, logs a clear degradation notice and returns ``None`` so the
    caller can fall back to mesh hidden-line rendering (``SetModeHLR()``).
    """
    from . import backend as _backend

    if not _backend.native_occ_available():
        _LOGGER.warning(
            "[HLR] pythonocc-core 不可用，640 工程消隐线图降级为网格消隐近似（SetModeHLR）"
        )
        return None
    with use_kernel("occ"):
        return build_fn(*args, **kwargs)


# ============================================================================
# Lazy analytical OCCT B-Rep recipe replay & HLR interop hooks (D1)
# ============================================================================

_OCC_INTEROP_HOOKS_INSTALLED: bool = False


def _replay_recipe_node(recipe: Any) -> Any:
    """Replay one CSG recipe node under the active ``occ`` kernel."""
    if not isinstance(recipe, tuple) or len(recipe) < 3:
        return None
    kind = recipe[0]
    name = recipe[1]
    args = recipe[2]

    if kind == "prim":
        if name == "box":
            from ..primitives.native import BOX

            L, W, H = args
            return BOX(None, L=L, W=W, H=H).shape
        if name == "cylinder":
            from ..primitives.native import CYLINDER

            R, H, O, R1, R2 = args
            return CYLINDER(None, R=R, H=H, O=O, R1=R1, R2=R2).shape
        if name == "cone":
            from ..primitives.native import CONE

            R1, R2, H, E = args
            return CONE(None, R1=R1, R2=R2, H=H, E=E).shape
        if name == "torus":
            from ..primitives.native import TORUS

            R1, R2 = args
            return TORUS(None, R1=R1, R2=R2).shape
        if name == "halfsphere":
            from ..primitives.native import HALFSPHERE

            (R,) = args
            return HALFSPHERE(None, R=R).shape
        if name == "sphere":
            from ..primitives.extended import SPHERE

            (R,) = args
            return SPHERE(None, R=R).shape
        if name == "sphere_segment":
            from OCC.Core.gp import gp_Pnt
            from ..primitives.extended import _make_b_rep_sphere_segment

            center, R, theta_min, theta_max, phi_sweep = args
            return _make_b_rep_sphere_segment(
                gp_Pnt(float(center[0]), float(center[1]), float(center[2])),
                float(R),
                float(theta_min),
                float(theta_max),
                phi_sweep=float(phi_sweep),
            )
        if name == "ellipsoid_head":
            from ..primitives.extended import ELLIPSOIDHEAD

            R, H = args
            return ELLIPSOIDHEAD(None, R=R, H=H).shape
        if name == "elbow":
            import math
            from OCC.Core.gp import gp_Ax2, gp_Dir, gp_Pnt
            from ..primitives.extended import _make_b_rep_elbow

            cx, cy, r_major, r_start, r_end, start_ang, angle_sweep_rad, n_seg = args
            ax = gp_Ax2(
                gp_Pnt(float(cx), float(cy), 0.0),
                gp_Dir(0.0, 0.0, 1.0),
                gp_Dir(math.cos(float(start_ang)), math.sin(float(start_ang)), 0.0),
            )
            return _make_b_rep_elbow(
                ax,
                float(r_major),
                float(r_start),
                float(r_end),
                float(angle_sweep_rad),
                n_seg=int(n_seg),
            )
        if name == "pyramid":
            from ..primitives.extended import PYRAMID

            L, W, H, HT = args
            return PYRAMID(None, L=L, W=W, H=H, HT=HT).shape
        if name == "roundrect":
            from ..primitives.extended import ROUNDRECT

            L, W, H, R2, E = args
            return ROUNDRECT(None, L=L, W=W, H=H, R2=R2, E=E).shape
        if name == "extrude_polygon_z":
            from ..primitives.structural import _extrude_profile_z

            outer_pts_xy, length_z, inner_pts_xy = args
            return _extrude_profile_z(
                outer_pts_xy, float(length_z), inner_pts_xy=inner_pts_xy
            )
        if name == "hex_prism_x":
            from ..primitives.divsub import _make_hex_prism_x

            across_flats, length_x, bore_r = args
            return _make_hex_prism_x(
                float(across_flats), float(length_x), bore_r=float(bore_r)
            )
        if name == "cylinder_x":
            from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeCylinder
            from OCC.Core.gp import gp_Ax2, gp_Dir, gp_Pnt

            start_x, radius, length_x = args
            ax = gp_Ax2(gp_Pnt(float(start_x), 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0))
            return BRepPrimAPI_MakeCylinder(ax, float(radius), float(length_x)).Shape()
        return None

    if kind == "op":
        if name == "mat4":
            from OCC.Core.BRepBuilderAPI import (
                BRepBuilderAPI_GTransform,
                BRepBuilderAPI_Transform,
            )
            from OCC.Core.gp import gp_GTrsf, gp_Trsf

            child_r, m12 = args
            child_occ = _replay_recipe_node(child_r)
            if child_occ is None:
                return None
            try:
                trsf = gp_Trsf()
                trsf.SetValues(
                    float(m12[0]), float(m12[1]), float(m12[2]), float(m12[3]),
                    float(m12[4]), float(m12[5]), float(m12[6]), float(m12[7]),
                    float(m12[8]), float(m12[9]), float(m12[10]), float(m12[11]),
                )
                return BRepBuilderAPI_Transform(child_occ, trsf, True).Shape()
            except Exception:
                gtrsf = gp_GTrsf()
                for row in range(3):
                    for col in range(4):
                        gtrsf.SetValue(row + 1, col + 1, float(m12[row * 4 + col]))
                return BRepBuilderAPI_GTransform(child_occ, gtrsf, True).Shape()

        if name == "scaleXYZ":
            from .body import OccBody

            child_r, (sx, sy, sz) = args
            child_occ = _replay_recipe_node(child_r)
            if child_occ is None:
                return None
            return OccBody(None, child_occ).scaleXYZ(sx, sy, sz).shape

        if name == "fuse":
            from .body import OccBody

            a_r, b_r = args
            a_occ = _replay_recipe_node(a_r)
            b_occ = _replay_recipe_node(b_r)
            if a_occ is None:
                return b_occ
            if b_occ is None:
                return a_occ
            body = OccBody(None, a_occ)
            body.uniteWith(OccBody(None, b_occ))
            return body.shape

        if name == "fuse_many":
            from .body import OccBody

            base_r, tool_rs = args
            base_occ = _replay_recipe_node(base_r)
            tool_occs = [
                occ for occ in (_replay_recipe_node(tr) for tr in tool_rs) if occ is not None
            ]
            if base_occ is None:
                if not tool_occs:
                    return None
                base_occ = tool_occs.pop(0)
            body = OccBody(None, base_occ)
            for t_occ in tool_occs:
                body.uniteWith(OccBody(None, t_occ))
            return body.shape

        if name == "cut":
            from .body import OccBody

            a_r, b_r = args
            a_occ = _replay_recipe_node(a_r)
            b_occ = _replay_recipe_node(b_r)
            if a_occ is None:
                return None
            if b_occ is None:
                return a_occ
            body = OccBody(None, a_occ)
            body.subtractFrom(OccBody(None, b_occ))
            return body.shape

        if name == "common":
            from .body import OccBody

            a_r, b_r = args
            a_occ = _replay_recipe_node(a_r)
            b_occ = _replay_recipe_node(b_r)
            if a_occ is None or b_occ is None:
                return None
            body = OccBody(None, a_occ)
            body.intersectWith(OccBody(None, b_occ))
            return body.shape

        if name == "finalize":
            from .session import OccSession

            (child_r,) = args
            child_occ = _replay_recipe_node(child_r)
            if child_occ is None:
                return None
            try:
                return OccSession._unify_if_valid(OccSession._merge_solids(child_occ))
            except Exception:
                return child_occ

    return None


def _replay_recipe_to_occ(recipe: Any) -> Any:
    """Replay *recipe* into a native analytical OCCT ``TopoDS_Shape``."""
    from . import backend as _backend

    if not _backend.native_occ_available():
        return None
    try:
        with use_kernel("occ"):
            return _replay_recipe_node(recipe)
    except Exception as exc:
        _LOGGER.warning("[HLR] OCC B-Rep 配方回放失败，回退至网格转换: %s", exc)
        return None


def _unwrap_manifold_arg(obj: Any) -> Any:
    if isinstance(obj, ManifoldShape):
        return obj.to_occ_brep_shape()
    return obj


def _wrap_occ_callable(fn: Callable[..., Any], arg_indices: Tuple[int, ...]) -> Callable[..., Any]:
    if getattr(fn, "_p3d_manifold_hooked", False):
        return fn

    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        converted = None
        for idx in arg_indices:
            if idx < len(args) and isinstance(args[idx], ManifoldShape):
                if converted is None:
                    converted = list(args)
                converted[idx] = args[idx].to_occ_brep_shape()
        if converted is not None:
            return fn(*converted, **kwargs)
        return fn(*args, **kwargs)

    _wrapped._p3d_manifold_hooked = True  # type: ignore[attr-defined]
    return _wrapped


def install_manifold_occ_interop_hooks() -> bool:
    """Install lightweight OCCT interop hooks so ``ManifoldShape`` works seamlessly
    with native OCC HLR / bounding-box / compound builders (e.g. ``catalog/preview.py``
    640 engineering drawings) without modifying callers.

    Only invoked when ``P3D_KERNEL=manifold`` AND ``pythonocc-core`` is installed.
    Default ``P3D_KERNEL=occ`` never calls this function and incurs zero overhead.
    """
    global _OCC_INTEROP_HOOKS_INSTALLED
    if _OCC_INTEROP_HOOKS_INSTALLED:
        return True

    hooked_any = False

    # 1. HLRBRep_Algo.Add(self, S, ...)
    try:
        from OCC.Core.HLRBRep import HLRBRep_Algo

        HLRBRep_Algo.Add = _wrap_occ_callable(HLRBRep_Algo.Add, (1,))
        hooked_any = True
    except Exception:
        pass

    # 2. BRep_Builder.Add(self, S, C)
    try:
        from OCC.Core.BRep import BRep_Builder

        BRep_Builder.Add = _wrap_occ_callable(BRep_Builder.Add, (1, 2))
        hooked_any = True
    except Exception:
        pass

    # 3. BRepBndLib (both class staticmethods and module-level aliases)
    try:
        from OCC.Core import BRepBndLib as _BRepBndLib

        bnd_cls = getattr(_BRepBndLib, "brepbndlib", None)
        if bnd_cls is not None:
            for mname in ("Add", "AddOptimal", "AddClose"):
                orig = getattr(bnd_cls, mname, None)
                if callable(orig) and not getattr(orig, "_p3d_manifold_hooked", False):
                    setattr(bnd_cls, mname, staticmethod(_wrap_occ_callable(orig, (0,))))
                    hooked_any = True
        for fname in ("brepbndlib_Add", "brepbndlib_AddOptimal", "brepbndlib_AddClose"):
            orig = getattr(_BRepBndLib, fname, None)
            if callable(orig) and not getattr(orig, "_p3d_manifold_hooked", False):
                setattr(_BRepBndLib, fname, _wrap_occ_callable(orig, (0,)))
                hooked_any = True
    except Exception:
        pass

    # 4. BRepBuilderAPI_Transform / GTransform / Copy
    try:
        from OCC.Core.BRepBuilderAPI import (
            BRepBuilderAPI_Copy,
            BRepBuilderAPI_GTransform,
            BRepBuilderAPI_Transform,
        )

        for cls in (BRepBuilderAPI_Transform, BRepBuilderAPI_GTransform, BRepBuilderAPI_Copy):
            cls.__init__ = _wrap_occ_callable(cls.__init__, (1,))
            hooked_any = True
    except Exception:
        pass

    # 5. TopExp_Explorer.__init__ / Init
    try:
        from OCC.Core.TopExp import TopExp_Explorer

        TopExp_Explorer.__init__ = _wrap_occ_callable(TopExp_Explorer.__init__, (1,))
        TopExp_Explorer.Init = _wrap_occ_callable(TopExp_Explorer.Init, (1,))
        hooked_any = True
    except Exception:
        pass

    # 6. BRepCheck_Analyzer.__init__
    try:
        from OCC.Core.BRepCheck import BRepCheck_Analyzer

        BRepCheck_Analyzer.__init__ = _wrap_occ_callable(BRepCheck_Analyzer.__init__, (1,))
        hooked_any = True
    except Exception:
        pass

    if hooked_any:
        _OCC_INTEROP_HOOKS_INSTALLED = True
    return hooked_any
