# legacy/ — OpenCASCADE (cadquery-ocp / OCP) 离线几何内核与旧版 Skill

本目录保留基于 OpenCASCADE B-Rep 的离线几何内核与旧版 skill（已从原 `pythonocc-core` 迁移至
`cadquery-ocp` / `OCP` API，可在标准 Python 3.12 环境通过 `pip install cadquery-ocp` 直接运行），
用于 B-Rep 精度对照、回归取证与 OCC-vs-Manifold 复核，**不参与活跃构建**：

- `plant3d_occ/`：基于 `cadquery-ocp (OCP)` 的离线 B-Rep 建模内核、原生 OCP OpenGL 桌面视口
  （`gui/ocp_viewer.py`，普通 `QWidget` + `Aspect_NeutralWindow` + `OpenGl_GraphicDriver` +
  左下角 `TriedronDisplay` + `QTimer(0)` 合帧防卡顿）、带左下角坐标轴的 CPU 软件回退视口
  （`gui/fallback_viewer.py`）与元件库/等级库工具。
- `skills/`：对应 `plant3d_occ` 的 `plant3d-python-cad-generator` skill（含 `07_occ_offline_verification.md`、
  `10_catalog_and_spec_generation.md`、`11_modeling_rules.md`、`12_deployment_checks.md` 与对齐 Plant 3D 真机语义的 `standalone_occ_preview.py`）。

## 环境安装与运行方式
```bash
pip install cadquery-ocp numpy Pillow numba PySide6
```

- 原生 OCP OpenGL 视口自检（验证 `OcpQtViewer3d`、左下角坐标轴与 `View.Dump` 出图）：
  ```bash
  PYTHONPATH=legacy python -m plant3d_occ --check-native-viewer --output-dir out/
  ```
- 运行发布前几何校验：
  ```bash
  PYTHONPATH=legacy python -m plant3d_occ.catalog.validate <脚本.py> --json
  ```
- 渲染四档预览图（32/64/200/640 PNG + HLR 标注；默认软件光栅保批量稳定，设 `P3DPYPAD_NATIVE_OFFSCREEN=1` 走原生 OpenGL）：
  ```bash
  PYTHONPATH=legacy python -m plant3d_occ --render-preview <脚本.py> --output-dir out/
  ```
- 单独运行离线预览脚本（支持脱离仓库纯 OCP 运行，原语语义与 Plant 3D 对齐，遇未支持原语直接报错）：
  ```bash
  python legacy/skills/plant3d-python-cad-generator/scripts/standalone_occ_preview.py <脚本.py> --out-dir out/
  ```

## 原生 OpenGL 视口与软件回退
- 桌面 GUI（`SafeQtViewer3d`）默认优先启用原生 OCP OpenGL 视口（`OcpQtViewer3d`），支持 HiDPI 物理像素同步、
  正交投影、MSAA、左下角 XYZ 坐标轴（`V3d_ZBUFFER`，不显示 ViewCube）、左/中键旋转、Shift+中键/右键平移、
  光标锚定缩放与 `QTimer(0)` 合帧刷新。
- 若无可用 OpenGL 上下文（或设置 `P3DPYPAD_FORCE_SOFTWARE_VIEWER=1`），自动切回 `FallbackQtViewer3d` 软件光栅器，
  并在左下角绘制同步视角投影的 XYZ 坐标轴指示器。

## 与活跃代码的关系
- 活跃桌面/CLI/web 内核是仓库根的 `plant3d_manifold/` 与 `web/`。
- 本目录的 `plant3d_occ` 是**独立可运行副本**（安装 `cadquery-ocp` 后可单独通过 `PYTHONPATH=legacy` 导入运行），
  与 `plant3d_manifold` 互不引用。

## 注意
- 本目录代码为历史快照，**不要**在这里继续开发新特性；新特性一律进 `plant3d_manifold/` / `web/`。
- 预览出图规范（含左下角 XYZ 坐标轴指示器）以活跃内核与本文档对应的新 skill 为准。
