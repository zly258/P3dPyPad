# legacy/ — OpenCASCADE (cadquery-ocp / OCP) 离线几何内核与旧版 Skill

本目录保留基于 OpenCASCADE B-Rep 的离线几何内核与旧版 skill（已从原 `pythonocc-core` 迁移至
`cadquery-ocp` / `OCP` API，可在标准 Python 3.12 环境通过 `pip install cadquery-ocp` 直接运行），
用于 B-Rep 精度对照、回归取证与 OCC-vs-Manifold 复核，**不参与活跃构建**：

- `plant3d_occ/`：基于 `cadquery-ocp (OCP)` 的离线 B-Rep 建模内核、软件光栅器与元件库/等级库工具。
- `skills/`：对应 `plant3d_occ` 的 `plant3d-python-cad-generator` skill（含 `07_occ_offline_verification.md`、
  `10_catalog_and_spec_generation.md`、`11_modeling_rules.md`、`12_deployment_checks.md` 与 `standalone_occ_preview.py`）。

## 环境安装与运行方式
```bash
pip install cadquery-ocp numpy Pillow numba PySide6
```

- 运行发布前几何校验：
  ```bash
  PYTHONPATH=legacy python -m plant3d_occ.catalog.validate <脚本.py> --json
  ```
- 渲染四档预览图（32/64/200/640 PNG + HLR 标注）：
  ```bash
  PYTHONPATH=legacy python -m plant3d_occ --render-preview <脚本.py> --output-dir out/
  ```
- 单独运行离线预览脚本（支持脱离仓库纯 OCP 运行）：
  ```bash
  python legacy/skills/plant3d-python-cad-generator/scripts/standalone_occ_preview.py <脚本.py> --out-dir out/
  ```

## 与活跃代码的关系
- 活跃桌面/CLI/web 内核是仓库根的 `plant3d_manifold/` 与 `web/`。
- 本目录的 `plant3d_occ` 是**独立可运行副本**（安装 `cadquery-ocp` 后可单独通过 `PYTHONPATH=legacy` 导入运行），
  与 `plant3d_manifold` 互不引用。

## 注意
- 本目录代码为历史快照，**不要**在这里继续开发新特性；新特性一律进 `plant3d_manifold/` / `web/`。
- 预览出图规范（含左下角 XYZ 坐标轴指示器）以活跃内核与本文档对应的新 skill 为准。
