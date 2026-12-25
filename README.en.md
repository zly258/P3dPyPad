<p align="center">
  <img src="./docs/images/app_icon.png" width="88" alt="P3dPyPad application icon">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">Parametric component authoring, hot-reload debugging, Manifold-3D offline modeling and a WebAssembly 3D workbench for AutoCAD Plant 3D 2019-2027.</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/github/v/release/zly258/P3dPyPad?style=flat-square&color=F59E0B&label=Release" alt="Latest Release"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-22C55E?style=flat-square" alt="License: GPL-3.0"></a>
  <img src="https://img.shields.io/badge/AutoCAD%20Plant%203D-2019--2027-4B5563?style=flat-square" alt="AutoCAD Plant 3D 2019-2027">
  <img src="https://img.shields.io/badge/.NET-4.7.2%20%7C%208.0-3776AB?style=flat-square" alt=".NET 4.7.2 / 8.0">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0891B2?style=flat-square" alt="Live Demo"></a>
</p>

P3dPyPad is an engineering toolkit for AutoCAD Plant 3D parametric Python components: **594 parametric scripts**, an **in-process C#/WPF plugin**, a **PySide6 offline 3D workbench** and a **WebAssembly browser workbench**, all sharing the same `pyscripts/` asset library.

## Highlights

| Feature | What it solves |
|---|---|
| Hot reload without restart (`PYPAD`) | Rebuild and replace 3D solids in the current CAD viewport with `F5` via `DEV_PROXY.py` + `PnP3dACPAdapter.arx`. |
| Batch verification (`PYBATCH` / `PYBATCH_RUN`) | Recursively scan folders, generate isometric previews and print full Python tracebacks; CLI and LISP unattended support. |
| Manifold offline workbench (`plant3d_manifold/`) | PySide6 + Manifold-3D modeling without AutoCAD, 45° isometric annotation and `.acat` / `.pcat` / `.peqx` / SQLite publishing. |
| WebAssembly 3D workbench (`web/`) | Three.js + Manifold-3D WASM, zero-dependency Node static server, bilingual UI and clean/annotated PNG export. |
| 594 parametric scripts (`pyscripts/`) | Pipe fittings, flanges, valves, instruments, equipment and support standards (CD/ZD 2010, HG/T 21629) with co-located `.csv` specs. |
| Dual-framework compatibility | Builds for `net472` (Plant 3D 2019-2024) and `net8.0-windows` (2025-2027) as a standard `P3dPyPad.bundle`. |

## Screenshots

| AutoCAD Plant 3D hot-reload editor (`PYPAD`) | Manifold desktop workbench |
|---|---|
| ![PYPAD window](./docs/images/01_csharp_script_pad.png) | ![Manifold workbench](./docs/images/04_python_workbench.png) |

![Manifold shaded isometric preview](./docs/images/05_exact_hlr_preview.png)

## Architecture

```mermaid
flowchart TB
    subgraph Shared["Shared assets (pyscripts/ · skills/)"]
        A["594 parametric scripts + 434 CSV spec tables"]
        B["plant3d-python-cad-generator skill pack"]
    end
    subgraph Frontends["Three frontends"]
        C["AutoCAD Plant 3D plugin<br/>C# / WPF (net472 · net8)"]
        D["Manifold offline workbench<br/>PySide6 + manifold3d"]
        E["WebAssembly 3D workbench<br/>Three.js + manifold-3d"]
    end
    A --> C
    A --> D
    A --> E
    B --> C
    C --> F["Catalogs / specs / equipment<br/>.acat · .pcat · .pspc · .peqx"]
    D --> F
    E --> G["Isometric PNG / static site"]
```

## Quick Start

| Entry | Use case | How to install |
|---|---|---|
| **Plant 3D plugin (recommended)** | Authoring, deploying and batch testing inside AutoCAD Plant 3D | Download `P3dPyPad-Plugin-Setup-v*.exe`, close Plant 3D and install |
| **Manifold workbench** | Offline modeling, preview and publishing without AutoCAD | Extract `P3dPyPad-v*-Portable-x64.7z` and run |
| **WebAssembly workbench** | Browser preview | Open the [GitHub Pages live demo](https://zly258.github.io/P3dPyPad/) |
| **From source** | Development / debugging | `python -m plant3d_manifold.main` or `dotnet build src/P3dPyPad/P3dPyPad.csproj` |

**Downloads**: [GitHub Releases](https://github.com/zly258/P3dPyPad/releases/latest) (primary) | [Baidu Netdisk (code `dnwm`)](https://pan.baidu.com/s/1iJSH0z4QNAA484NPdoNZqA?pwd=dnwm) | [Gitee mirror](https://gitee.com/zhangly1403/P3dPyPad)

**Three steps**: ① close Plant 3D / Spec Editor and run the installer; ② open a project → Ribbon **Parametric Components** → **Deploy** (`PYDEPLOY`); ③ restart Plant 3D / Spec Editor.

## Common Commands

| Command | Purpose |
|---|---|
| `PYPAD` | Single-script test pad with `F5` hot reload |
| `PYBATCH` / `PYBATCH_RUN` | Interactive / unattended batch test of scripts |
| `PYDEPLOY` / `PYCHECK` / `PYROLLBACK` | One-click deploy / repair check / rollback |
| `PYLANG` / `PYABOUT` | Language switch / About window |
| `PYTRAYCONV` / `PYDUCTCONV` | Cable tray / duct conversion tools |

Full command reference and script rules: [docs/COMMANDS.en.md](./docs/COMMANDS.en.md), [docs/SCRIPT-GUIDE.en.md](./docs/SCRIPT-GUIDE.en.md).

## Documentation

| Topic | Content | Link |
|---|---|---|
| Engineer manual (Chinese) | Zero-to-first-model install, deploy and troubleshooting | [docs/工程师使用手册.md](./docs/工程师使用手册.md) |
| Script catalog (English) | All 594 scripts, galleries and CSV specs | [docs/SCRIPTS.md](./docs/SCRIPTS.md) |
| Command reference | AutoCAD commands, CLI, Web and test commands | [docs/COMMANDS.en.md](./docs/COMMANDS.en.md) |
| Configuration & script guide | Env vars, vendor zip loading, dual-Python rules | [docs/SCRIPT-GUIDE.en.md](./docs/SCRIPT-GUIDE.en.md) |
| User feedback & fixes (Chinese) | Real engineering feedback and fixes by version | [docs/FEEDBACK.md](./docs/FEEDBACK.md) |
| Release notes | Per-version release notes | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| Regression testing (Chinese) | Manifold → Plant 3D three-level regression pipeline | [docs/自动回归测试.md](./docs/自动回归测试.md) |
| Authoring skill pack | Dual Python 2.7/3.x rules and API reference | [skills/.../SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |

## Sponsor

If this tool is useful, consider sponsoring the author to support ongoing maintenance. **Completely voluntary; no features are locked.**

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="Scan with Alipay to sponsor">
</p>
<p align="center"><b>Scan with Alipay to sponsor</b> | <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">Sponsor via Afdian</a></p>

- **Feedback**: [zhangly1403@qq.com](mailto:zhangly1403@qq.com) | [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **Startup notice rules**: The sponsor prompt appears on first launch and at most once every 7 days. The "Don't show sponsor prompt again" checkbox only hides sponsor prompts; update notices still appear. Re-enable prompts or check manually in the About window. Only the GitHub Release API is requested; no telemetry.

## License

Licensed under [GNU General Public License v3.0 (GPL-3.0)](./LICENSE).

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)
