# P3dPyPad Configuration & Script Guide

[简体中文](./SCRIPT-GUIDE.md) | [Back to README](../README.en.md)

### Build & Runtime Environment Variables

| Variable | Scope | Description |
|---|---|---|
| `CAD_LIB_2019` | MSBuild (`Directory.Build.props`) | Override AutoCAD 2019-2024 managed DLL directory (`accoremgd`, `acdbmgd`, `acmgd`, `AdWindows`). |
| `CAD_LIB_2026` | MSBuild (`Directory.Build.props`) | Override AutoCAD 2025-2027 (.NET 8.0) managed DLL directory. |
| `PLANT3D_LIB_2019` | MSBuild (`Directory.Build.props`) | Override Plant 3D library directory (`PLNT3D`). |
| `PORT` | Web studio (`web/server.js`) | Override default local HTTP port (`3000`). |

### Dual-End Script Compatibility Rules

To keep parametric scripts compatible across both AutoCAD Plant 3D (Python 2.7) and pure Python (Python 3.x):

1. Declare UTF-8 encoding within the first 7 lines of each script:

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

2. Call `setLinearDimension` with exactly 3 positional arguments `(code, start_point, end_point)` and no keyword arguments:

```python
s.setLinearDimension("L", (0.0, 0.0, -r_flange), (L, 0.0, -r_flange))
```

### GitHub Pages CI/CD

Pushes to `main` touching `web/**` or `.github/workflows/pages.yml` automatically deploy the `web/` directory to GitHub Pages via [.github/workflows/pages.yml](../.github/workflows/pages.yml).
