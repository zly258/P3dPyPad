# legacy/ — 历史 OCC 内核留档

本目录保留**改造前**基于 `pythonocc-core / OpenCASCADE` 的离线几何内核与旧版 skill，
仅供历史对照、回归取证与个别构件的 OCC-vs-Manifold 复核使用，**不参与活跃构建**：

- `plant3d_occ/`：改造前的 OCC 内核包（`P3D_KERNEL=occ` 时代，基线 commit `6b43cf4`）。
- `skills/`：改造前的 plant3d-python-cad-generator skill（含 `07_occ_offline_verification.md`、
  `standalone_occ_preview.py` 等 OCC 兜底实现）。

## 与活跃代码的关系
- 活跃桌面/CLI/web 内核是仓库根的 `plant3d_manifold/` 与 `web/`，已彻底去 OCC（零 `import OCC`）。
- 本目录的 `plant3d_occ` 是**独立可运行副本**（occ env 装有 pythonocc-core 时可单独 import 跑），
  与 `plant3d_manifold` 互不引用。

## 单独运行归档 OCC 预览（需 occ env 的 pythonocc-core）
```bash
python legacy/skills/plant3d-python-cad-generator/scripts/standalone_occ_preview.py <脚本.py> --out-dir out/
```

## 注意
- 本目录代码为历史快照，**不要**在这里继续开发新特性；新特性一律进 `plant3d_manifold/` / `web/`。
- 预览出图规范（含左下角 XYZ 坐标轴指示器）以活跃内核与本文档对应的新 skill 为准。
