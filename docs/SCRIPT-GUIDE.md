# P3dPyPad 配置与脚本规范

[English](./SCRIPT-GUIDE.en.md) | [返回 README](../README.md)

### 构建与运行环境变量

| 变量名 | 作用域 | 说明 |
|---|---|---|
| `CAD_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2019-2024 托管库目录（`accoremgd`、`acdbmgd`、`acmgd`、`AdWindows`）。 |
| `CAD_LIB_2026` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2025-2027 (.NET 8.0) 托管库目录。 |
| `PLANT3D_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 Plant 3D 库目录（`PLNT3D`）。 |
| `PORT` | Web 工作台 (`web/server.js`) | 覆盖默认本地 HTTP 监听端口（默认 `3000`）。 |

### 双端脚本兼容规范

为保证脚本同时在 AutoCAD Plant 3D (Python 2.7/3.x) 与 Manifold 离线环境 (Python 3.x) 中稳定运行，请遵守以下约定：

1. 在每个脚本前 7 行声明 UTF-8 编码头：

```python
# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
```

2. `setLinearDimension` 严格传入 3 个位置参数 `(code, start_point, end_point)`，禁止使用关键字参数：

```python
s.setLinearDimension("L", (0.0, 0.0, -r_flange), (L, 0.0, -r_flange))
```

### GitHub Pages 自动部署

当推送到 `main` 分支并涉及 `web/**` 或 `.github/workflows/pages.yml` 变更时，[.github/workflows/pages.yml](../.github/workflows/pages.yml) 会自动将 `web/` 目录发布至 GitHub Pages。
