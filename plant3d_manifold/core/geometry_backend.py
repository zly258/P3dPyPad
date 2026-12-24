# -*- coding: utf-8 -*-
"""Geometry backend abstraction for P3dPyPad.

Manifold (``manifold3d``) is the sole solid modelling kernel.
All OpenCASCADE (``pythonocc-core``) dependencies and fallbacks have been removed.
"""

from __future__ import annotations

import contextlib
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Callable, Iterator, List, Optional, Sequence, Tuple

import numpy as np

_LOGGER = logging.getLogger(__name__)

_ACTIVE_KERNEL: str = "manifold"
_MANIFOLD_BACKEND_INSTANCE: Optional["GeometryBackend"] = None


def normalize_kernel_name(kernel: Optional[str] = None) -> str:
    """Resolve kernel name from explicit argument or ``P3D_KERNEL`` env var.

    Only ``'manifold'`` is supported; requesting ``'occ'`` raises ``ValueError``.
    """
    raw = kernel if kernel is not None else os.environ.get("P3D_KERNEL", "manifold")
    name = str(raw or "manifold").strip().lower()
    if name in ("", "manifold", "manifold3d", "mesh"):
        return "manifold"
    if name in ("occ", "occt", "opencascade", "pythonocc"):
        raise ValueError(
            "OCC 内核已彻底移除，当前仅支持唯一内核 'manifold'（请移除 P3D_KERNEL=occ 设置）"
        )
    raise ValueError(
        f"不支持的建模内核 P3D_KERNEL={raw!r}，当前仅支持唯一内核 'manifold'"
    )


def get_active_kernel() -> str:
    """Return the currently active kernel identifier (always ``'manifold'``)."""
    return _ACTIVE_KERNEL


def set_active_kernel(kernel: str) -> str:
    """Set the active kernel identifier (called by ``install_backend``)."""
    global _ACTIVE_KERNEL
    _ACTIVE_KERNEL = normalize_kernel_name(kernel)
    return _ACTIVE_KERNEL


def is_manifold_kernel() -> bool:
    """Always ``True`` — ``manifold3d`` is the sole modelling kernel."""
    return True


def is_manifold_shape(shape: Any) -> bool:
    """True when *shape* is a ``ManifoldShape`` wrapper."""
    return isinstance(shape, ManifoldShape)


class ManifoldShape:
    """Lightweight shape handle wrapping a ``manifold3d.Manifold`` solid.

    Exposes ``IsNull()``, ``decompose()``, ``bounding_box()``, ``volume()``,
    and mesh/feature-edge extraction helpers for ``ManifoldBody``, ``ManifoldSession``,
    ``renderer/mesher.py``, ``catalog/validate.py``, and ``Viewer3d``.
    """

    __slots__ = ("_manifold", "_cached_bbox", "_recipe", "_p3d_color", "_cached_mesh")

    def __init__(self, manifold_obj: Any, recipe: Any = None, color: Any = None):
        self._manifold = manifold_obj
        self._cached_bbox: Optional[Tuple[float, float, float, float, float, float]] = None
        self._recipe: Any = recipe
        self._p3d_color: Any = color
        self._cached_mesh: Any = None

    @property
    def color(self):
        """脚本 ``setColor`` 指定的归一化 RGB（0..1 浮点元组），未设置时为 None。"""
        return self._p3d_color

    @color.setter
    def color(self, value) -> None:
        self._p3d_color = value

    @property
    def manifold(self) -> Any:
        return self._manifold

    @property
    def recipe(self) -> Any:
        return self._recipe

    def set_recipe(self, recipe: Any) -> "ManifoldShape":
        self._recipe = recipe
        return self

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

    def decompose(self) -> List["ManifoldShape"]:
        """Decompose into connected solid components wrapped as ``ManifoldShape``."""
        if self.IsNull():
            return []
        try:
            parts = self._manifold.decompose()
            return [ManifoldShape(p) for p in parts if not p.is_empty()]
        except Exception:
            return [self]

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


def get_geometry_backend(kernel: Optional[str] = None) -> Any:
    """Return the singleton ``ManifoldShapeBackend`` instance."""
    global _MANIFOLD_BACKEND_INSTANCE
    if kernel is not None:
        normalize_kernel_name(kernel)
    if _MANIFOLD_BACKEND_INSTANCE is None:
        from .manifold_backend import ManifoldShapeBackend

        _MANIFOLD_BACKEND_INSTANCE = ManifoldShapeBackend()
    return _MANIFOLD_BACKEND_INSTANCE


@contextlib.contextmanager
def use_kernel(kernel: str) -> Iterator[str]:
    """Validate and yield the active kernel (``'manifold'`` only)."""
    target = normalize_kernel_name(kernel)
    yield target


