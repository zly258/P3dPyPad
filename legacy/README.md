# legacy/ — OpenCASCADE (cadquery-ocp / OCP) 离线几何内核与旧版 Skill

本目录保留基于 OpenCASCADE B-Rep 的离线几何内核与旧版 skill（已从原 `pythonocc-core` 迁移至
`cadquery-ocp-novtk` / `OCP` API——**不使用 VTK**，安装 `pip install cadquery-ocp-novtk==8.0.1.1.0` 即可；完整包 `cadquery-ocp` 亦可运行），
用于 B-Rep 精度对照、回归取证与 OCC-vs-Manifold 复核，**不参与活跃构建**：

- `plant3d_occ/`：基于 `cadquery-ocp (OCP)` 的离线 B-Rep 建模内核、原生 OCP OpenGL 桌面视口
  （`gui/ocp_viewer.py`，普通 `QWidget` + `Aspect_NeutralWindow` + `OpenGl_GraphicDriver` +
  左下角 `TriedronDisplay` + `QTimer(0)` 合帧防卡顿）、带左下角坐标轴的 CPU 软件回退视口
  （`gui/fallback_viewer.py`）与元件库/等级库工具。
- `skills/`：对应 `plant3d_occ` 的 `plant3d-python-cad-generator` skill（含 `07_occ_offline_verification.md`、
  `10_catalog_and_spec_generation.md`、`11_modeling_rules.md`、`12_deployment_checks.md` 与对齐 Plant 3D 真机语义的 `standalone_occ_preview.py`）。

## 环境安装与运行方式
```bash
pip install cadquery-ocp-novtk==8.0.1.1.0 numpy Pillow numba PySide6
```

> **为什么用 `cadquery-ocp-novtk`**：legacy 只用到 OCCT 原生建模/HLR/OpenGL 视口（`OpenGl/AIS/V3d/Graphic3d/HLRBRep`），
> 完全不需要 VTK。完整包 `cadquery-ocp` 强制依赖 `vtk==9.6.2`（安装后 `vtkmodules` 48.5MB + `vtk.libs` 264.3MB），
> 且 `import OCP` 会立刻加载 **47 个 VTK DLL = 128.8MB**，`OCP.pyd` 的 PE 导入表硬链接这些 DLL，
> 打包（PyInstaller 等）时会被自动带入，既增大包体也毫无用途。
> `cadquery-ocp-novtk` 与 `cadquery-ocp` 同为 OCP 8.0.1.1.0（wheel 47.7MB，解压后 `OCP` 103.0MB + `libs` 64.0MB），
> 不含 `OCP.IVtk*`/`vtk.libs`，但**保留** `OpenGl/AIS/V3d/Graphic3d/HLRBRep/BRepMesh`；
> 已实测：`verify_primitives.py` 19/19 通过、`--check-native-viewer` 输出 `ok=true, triedron=true` 且运行期 VTK DLL 数为 0。
> 两者安装后都占用 `OCP` 包名，切换前请先 `pip uninstall -y cadquery-ocp vtk`（`cadquery-ocp-proxy` 保留）。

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

## 原生 OpenGL 视口、软件回退与 `setColor(ACI)` 全链路着色
- 桌面 GUI（`SafeQtViewer3d`）默认优先启用原生 OCP OpenGL 视口（`OcpQtViewer3d`），支持 HiDPI 物理像素同步、
  正交投影、MSAA、左下角 XYZ 坐标轴（`V3d_ZBUFFER`，不显示 ViewCube）、左/中键旋转、Shift+中键/右键平移、
  光标锚定缩放与 `QTimer(0)` 合帧刷新。
- 若无可用 OpenGL 上下文（或设置 `P3DPYPAD_FORCE_SOFTWARE_VIEWER=1`），自动切回 `FallbackQtViewer3d` 软件光栅器，
  并在左下角绘制同步视角投影的 XYZ 坐标轴指示器。
- **ACI 实体着色**：`OccBody.setColor(aci)` / `SetColor(aci)` 严格对齐 Plant 3D 真机语义——仅接受单个整数 ACI 索引（`1..255` 映射为渲染 RGB，`0`/`256` 表示 ByBlock/ByLayer 忽略，非整数/多参/无参抛 `TypeError`）。着色贯穿 GUI 原生/软件视口、四档预览（`_32/_64/_200` 着色，`_640` HLR 保持白底黑线）、离屏四视图与 `standalone_occ_preview.py`；未设色实体保持默认钢灰。多色构件应保留独立实体而不要 `uniteWith` 合并为单实体。
- **离线零布尔拉伸与渲染去共面缝**：`plant3d_occ.primitives` 提供离线专用 `HEXPRISM(s, AF, H)` 与 `EXTRUSION(s, points, H)`（零布尔、单实体 8 面 36 边、耗时 ~0.3ms，快于布尔 ~84 倍）；**绝不注入 `varmain.primitiv`/`varmain.var_basic` 沙箱**（Plant 3D 真机无 `EXTRUSION`/`ROTATIONBODY`，真机脚本不可调用）。软件光栅（`core/backend._mesh_from_shape`）与四档预览（`catalog/preview.py`）均自动对渲染副本做共面合并及二面角边线过滤，即使直接渲染未合并的 32 面 union 六棱柱也不会出现对角三角缝。

## 与活跃代码的关系
- 活跃桌面/CLI/web 内核是仓库根的 `plant3d_manifold/` 与 `web/`。
- 本目录的 `plant3d_occ` 是**独立可运行副本**（安装 `cadquery-ocp-novtk` 后可单独通过 `PYTHONPATH=legacy` 导入运行），
  与 `plant3d_manifold` 互不引用。

## 体积参考（2026-12-24 实测）
- 源码包：`legacy/plant3d_occ` 69 个文件约 **1.26MB**（zip 约 0.41MB）；加上 `vendor_libs/vendor_py311.zip`（3.50MB）后约 **4.8MB**（zip 约 3.9MB）。`legacy/skills` 约 0.42MB。
- 运行依赖（解压后）：`cadquery-ocp-novtk` = `OCP.pyd` 103.4MB + `cadquery_ocp_novtk.libs` 64.0MB ≈ **167MB**（无 VTK）。
- 若误用完整 `cadquery-ocp`：OCP 167.7MB + VTK 已加载 DLL **128.8MB**（站点总占用 312.9MB），打包会多出约 **129MB+** 的 VTK 运行库。
- 仓库现有 `installer/P3dPyPad.spec` 构建的是活跃内核 `plant3d_manifold`，不打包 `legacy/plant3d_occ`；如需单独冻结 legacy，请基于 `cadquery-ocp-novtk` 并排除 `vtk*`。

## 注意
- 本目录代码为历史快照，**不要**在这里继续开发新特性；新特性一律进 `plant3d_manifold/` / `web/`。
- 预览出图规范（含左下角 XYZ 坐标轴指示器）以活跃内核与本文档对应的新 skill 为准。
