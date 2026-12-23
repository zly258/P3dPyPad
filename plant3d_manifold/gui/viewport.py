"""安全封装的 3D 视口组件：纯软件光栅化后端（FallbackQtViewer3d）。"""

from .fallback_viewer import FallbackQtViewer3d as _BaseViewer


class SafeQtViewer3d(_BaseViewer):
    """基于内置纯 CPU 软件光栅器（Manifold + Numba/NumPy）的 Qt 3D 视口。"""

    def __init__(self, parent=None):
        super().__init__(parent)

    def InitDriver(self):
        return super().InitDriver()
